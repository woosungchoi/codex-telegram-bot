import { spawn } from "node:child_process";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder } from "node:util";
import MarkdownIt from "markdown-it";
import { createMessageFormatter, textFor } from "../i18n.js";
import { operatorAuthorized } from "../operator_authorization.js";

const markdown = new MarkdownIt({ html: false, linkify: false });
const command = /^\/blogdraft(?:@([a-z0-9_]+))?(?=\s|$)/i;
const saveRequest = /^임시\s*저장\s*(?:해\s*(?:줘(?:요)?|주세요|주라|줄래(?:요)?)?|부탁(?:해(?:요)?|합니다)?)?[.!?\s]*$/u;
const manuscriptHeader = /^\uFEFF?#\s+[^\r\n]+\r?\n서식: v1(?:\r?\n|$)/u;

export function isBlogSaveRequest(text) {
  return saveRequest.test(text.trim());
}

const photoPlaceholder = /^!\[([^\]\r\n]+)\]\(photo(?::([1-9]\d*))?\)$/m;
const maxManuscript = 200_000;
const maxPhoto = 10_000_000;
const maxDraftPhotos = 20;
const maxAlbumBytes = 28_000_000;
const albumLifetime = 30 * 60_000;
const renderText = markdown.renderer.rules.text;
markdown.renderer.rules.text = (tokens, index, options, env, self) => {
  const token = tokens[index];
  if (!env.template || !token.content.includes("==")) return renderText(tokens, index, options, env, self);
  return markdown.utils.escapeHtml(token.content).replace(/==([^=\n]+)==/g,
    '<span style="background-color:#fff2a8">$1</span>');
};
export const naverDraftWorker = fileURLToPath(new URL("../entertainment/save_manuscript.py", import.meta.url));

export function prepareBlogDraft(raw, hasPhoto, mode) {
  const source = raw.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").trim();
  if (Buffer.byteLength(source) > maxManuscript) throw new Error("원고가 너무 큽니다.");
  const [header, ...lines] = source.split("\n");
  const title = /^#\s+([^\r\n]{1,100})$/.exec(header ?? "")?.[1].trim();
  if (!title || !lines.join("").trim()) throw new Error("첫 줄에 # 제목을 쓰고, 아래에 본문을 넣어 주세요.");
  const template = lines[0]?.trim() === "서식: v1";
  const metadata = {};
  let start = template ? 1 : 0;
  if (template) {
    const keys = new Set(["분량", "태그", "사진 캡션", "카테고리", "주제"]);
    for (; start < lines.length && lines[start].trim(); start++) {
      const match = /^([^:]+):\s*(.*)$/.exec(lines[start]);
      if (!match || !keys.has(match[1]) || Object.hasOwn(metadata, match[1])) {
        throw new Error("서식 설정에는 분량, 태그, 사진 캡션, 카테고리, 주제를 한 줄씩 적고 본문 앞을 한 줄 띄워 주세요.");
      }
      metadata[match[1]] = match[2].trim();
    }
  }
  const tags = metadata.태그?.split(/[\s,]+/).map((tag) => tag.replace(/^#/, "")) ?? [];
  if (tags.length > 30 || new Set(tags).size !== tags.length
      || tags.some((tag) => !/^[\p{L}\p{N}_]{1,20}$/u.test(tag))) {
    throw new Error("태그는 서로 다른 태그 30개까지 입력해 주세요.");
  }
  if (metadata.분량 && !["기본", "자세히", "짧게"].includes(metadata.분량)) throw new Error("분량은 기본, 자세히, 짧게 중 하나로 적어 주세요.");
  if (metadata["사진 캡션"] && !["있음", "없음"].includes(metadata["사진 캡션"])) throw new Error("사진 캡션은 있음 또는 없음으로 적어 주세요.");

  const photoCount = Number(hasPhoto);
  let body = lines.slice(start).join("\n").trim();
  if (!body) throw new Error("원고의 본문을 넣어 주세요.");
  const references = [...body.matchAll(new RegExp(photoPlaceholder.source, "gm"))];
  if (references.length !== photoCount && (references.length !== 0 || photoCount > 1)) {
    throw new Error("사진 표시의 수와 첨부 사진 수를 맞춰 주세요.");
  }
  if (references.some((ref, index) => Number(ref[2] ?? 1) !== index+1)) {
    throw new Error("사진 표시는 photo:1부터 사진 순서대로 적어 주세요.");
  }
  const captions = references.length ? references.map((ref) => ref[1]) : photoCount ? ["첨부 사진"] : [];
  if (references.length) body = body.replace(new RegExp(photoPlaceholder.source, "gm"),
    (_, __, number) => "\n\nBLOGDRAFTPHOTOANCHOR" + (number ? ":"+number : "") + "\n\n");
  else if (photoCount) body = "BLOGDRAFTPHOTOANCHOR\n\n" + body;
  const env = { template };
  const tokens = markdown.parse(body, env);
  const supported = new Set([
    "heading_open", "heading_close", "paragraph_open", "paragraph_close", "inline",
    "bullet_list_open", "bullet_list_close", "ordered_list_open", "ordered_list_close",
    "list_item_open", "list_item_close", "blockquote_open", "blockquote_close"
  ]);
  if (tokens.some((token) => !supported.has(token.type) || token.children?.some((child) => child.type === "image"))) {
    throw new Error("본문에는 제목, 문단, 목록, 인용, 텍스트 링크와 첨부 사진 표시를 사용할 수 있어요.");
  }
  if (tokens.some((token) => token.children?.some((child) => {
    const href = child.attrGet("href");
    return href && !/^https?:\/\//i.test(href);
  }))) throw new Error("링크는 http 또는 https 주소로 넣어 주세요.");
  if (/https?:\/\/link\.coupang\.com\//i.test(body)) {
    throw new Error("쿠팡 파트너스 글은 카드형 링크 검수가 필요한 기존 임시저장 흐름을 이용해 주세요.");
  }
  const output = { title, markup: markdown.renderer.render(tokens, markdown.options, env), caption: captions[0] ?? "" };
  if (template || mode === "short" || mode === "detailed") {
    output.detailed = mode !== "short" && metadata.분량 !== "짧게" && (mode === "detailed" || metadata.분량 !== "기본");
  }
  if (template) {
    if (!tokens.some((token, index) => token.type === "heading_open" && token.tag !== "h1"
        && /^출처(?:\s|$)/.test(tokens[index+1]?.content ?? ""))) {
      throw new Error("서식 v1 원고의 마지막에 ## 출처를 넣어 주세요.");
    }
    output.sticker = "ogq_5e3bd7cbf8b23-23";
    if (tags.length) output.tags = tags;
    if (!metadata.카테고리 || !metadata.주제) {
      throw new Error("서식 v1에는 카테고리와 네이버 글 주제를 각각 지정해 주세요.");
    }
    output.category = metadata.카테고리;
    output.topic = metadata.주제;
  }
  return { ...output, captions, hideCaption: metadata["사진 캡션"] === "없음" };

}

function localDraft(payload, blogId) {
  const python = process.env.NAVER_DRAFT_PYTHON || "python3";
  return new Promise((resolve, reject) => {
    const child = spawn(python, [naverDraftWorker], { stdio: ["pipe", "pipe", "ignore"], env: { ...process.env, NAVER_BLOG_ID: blogId } });
    let stdout = "";
    const timer = setTimeout(() => child.kill(), 150_000 + 30_000 * (payload.photos?.length ?? 0));
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    child.on("error", (error) => { clearTimeout(timer); reject(error); });
    child.on("close", () => {
      clearTimeout(timer);
      try { resolve(JSON.parse(stdout)); }
      catch { reject(new Error("로컬 프로그램 응답을 확인하지 못했습니다.")); }
    });
    child.stdin.on("error", () => {});
    child.stdin.end(JSON.stringify(payload));
  });
}

export function isBlogOperator(ctx, config) {
  const id = String(ctx.from?.id ?? "");
  return operatorAuthorized(ctx, config) || (
    config.allowedUserIds?.size === 1 && config.allowedUserIds.has(id)
    && ctx.chat?.type === "private" && String(ctx.chat.id) === id
  );
}

export function registerBlogDraftCommand(bot, config, downloadFile, save = localDraft) {
  const msg = createMessageFormatter((key) => textFor(config.telegramLanguage ?? "ko", key));
  let running = false;
  const albums = new Map();
  bot.use(async (ctx, next) => {
    const message = ctx.message;
    const text = message?.text ?? message?.caption ?? "";
    const match = command.exec(text);
    const forBot = match && (!match[1] || match[1].toLowerCase() === ctx.botInfo?.username?.toLowerCase());
    if (isBlogOperator(ctx, config) && message?.media_group_id && message.photo?.length) {
      const now = Date.now();
      for (const [id, album] of albums) if (album.expires < now) albums.delete(id);
      const key = String(ctx.chat.id) + ":" + message.media_group_id;
      const album = albums.get(key) ?? { photos: new Map(), expires: now + albumLifetime, dedicated: false };
      album.photos.set(message.message_id, message.photo.at(-1));
      albums.set(key, album);
      if (albums.size > 40) albums.delete(albums.keys().next().value);
      if (forBot && text.slice(match[0].length).trim() === "album") {
        album.dedicated = true;
        return ctx.reply(msg("ui.blogAlbumReady"));
      }
      if (album.dedicated && !forBot) return;
    }
    const replied = message?.reply_to_message;
    const repliedText = replied?.text ?? replied?.caption ?? "";
    const repliedManuscript = (manuscriptHeader.test(repliedText)
      && (!photoPlaceholder.test(repliedText) || Boolean(replied?.photo?.length)))
      || /\.md$/i.test(replied?.document?.file_name ?? "");
    const directSave = !forBot && isBlogOperator(ctx, config) && isBlogSaveRequest(text)
      && (repliedManuscript || /\.md$/i.test(message?.document?.file_name ?? ""));
    if (!forBot && !directSave) return next();
    if (!isBlogOperator(ctx, config)) return ctx.reply(msg("ui.blogOperatorOnly"));
    if (running) return ctx.reply(msg("ui.blogSaveRunning"));
    let commandBody = directSave ? "" : text.slice(match[0].length).trim();
    const mode = /^(preview|short|detailed)(?=\s|$)/.exec(commandBody)?.[1];
    if (mode) commandBody = commandBody.slice(mode.length).trim();
    const preview = mode === "preview";
    const document = message.document ?? (preview || !commandBody ? replied?.document : undefined);
    const photoMessage = message.photo?.length ? message : replied;
    const group = photoMessage?.media_group_id;
    const album = group && albums.get(String(ctx.chat.id) + ":" + group);
    const photo = photoMessage?.photo?.at(-1);
    const photos = album?.expires > Date.now() ? [...album.photos].sort(([a], [b]) => a-b).map(([, v]) => v) : photo && !group ? [photo] : [];
    const input = commandBody || replied?.text || (replied?.caption?.startsWith("/blogdraft album") ? "" : replied?.caption) || "";
    const downloaded = [];
    let clearDownloads = false;
    running = true;
    try {
      let manuscript = input;
      if (document) {
        if (!/\.md$/i.test(document.file_name ?? "") || (document.file_size ?? 0) > maxManuscript) {
          throw new Error("첨부 원고는 200KB 이하의 .md 파일이어야 해요.");
        }
        const file = await downloadFile(ctx, document.file_id, ".md");
        downloaded.push(file);
        if ((await fs.stat(file)).size > maxManuscript) throw new Error("원고가 너무 큽니다.");
        manuscript = new TextDecoder("utf-8", { fatal: true }).decode(await fs.readFile(file));
      }
      if (!manuscript) throw new Error("원고에 답장으로 /blogdraft를 보내거나, 명령 다음 줄에 # 제목과 본문을 적어 주세요.");
      if (group && !photos.length) throw new Error("사진 묶음 전송을 끝낸 뒤 묶음에 답장해 주세요.");
      if (photos.length > maxDraftPhotos) throw new Error(`사진은 최대 ${maxDraftPhotos}장까지 사용할 수 있어요.`);
      const { captions, hideCaption, ...prepared } = prepareBlogDraft(manuscript, photos.length, mode);
      if (preview) {
        clearDownloads = true;
        return await ctx.reply(msg("ui.blogDraftPreview", { title: prepared.title, count: photos.length }));
      }
      const attachments = [];
      let bytes = 0;
      for (const [index, item] of photos.entries()) {
        if ((item.file_size ?? 0) > maxPhoto) throw new Error("사진은 장당 10MB 이하로 보내 주세요.");
        const file = await downloadFile(ctx, item.file_id, ".jpg");
        downloaded.push(file);
        const size = (await fs.stat(file)).size;
        if (size > maxPhoto || bytes + size > maxAlbumBytes) throw new Error("사진은 장당 10MB, 합계 28MB 이하로 보내 주세요.");
        const buffer = await fs.readFile(file);
        bytes += buffer.length;
        if (buffer.length > maxPhoto || bytes > maxAlbumBytes) throw new Error("사진은 장당 10MB, 합계 28MB 이하로 보내 주세요.");
        attachments.push({ name: "telegram-photo-"+(index+1)+".jpg", base64: buffer.toString("base64"),
          caption: captions[index], hide_caption: hideCaption });
      }
      if (attachments.length === 1 && !group && !hideCaption) prepared.photo = attachments[0].base64;
      else if (attachments.length) prepared.photos = attachments;
      let result;
      try { result = await save(prepared, config.naverBlogId); }
      catch { return await ctx.reply(msg("ui.blogSaveUnknown")); }
      if (result?.status === "saved" && /^\d+$/.test(String(result.id))) {
        clearDownloads = true;
        return await ctx.reply(msg("ui.blogDraftSaved", { title: prepared.title, id: result.id, count: photos.length }));
      }
      return await ctx.reply(result?.message || msg("ui.blogDraftUnverified"));
    } catch (error) {
      const why = error instanceof Error && !/https?:\/\//i.test(error.message) && /[가-힣]/.test(error.message)
        ? error.message : msg("ui.blogReadFailed");
      return await ctx.reply(why);
    } finally {
      if (clearDownloads) {
        for (const file of downloaded) {
          await fs.unlink(file).catch(() => {});
          await fs.rmdir(path.dirname(file)).catch(() => {});
        }
      }
      running = false;
    }
  });
}
