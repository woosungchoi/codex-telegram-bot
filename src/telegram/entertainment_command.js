import { createMessageFormatter, textFor } from "../i18n.js";
import { isBlogOperator, naverDraftWorker } from "./blog_draft_command.js";

const skill = "$entertainment-trend-research";

const naverResearch = [
  "네이버 데이터랩 검색어 트렌드에서 같은 기간의 상대 관심도와 변화 시점을 비교하세요.",
  "네이버 통합검색의 관련 검색어를 실제로 확인하고 독자 질문별로 묶으세요.",
  "크리에이터 어드바이저 트렌드 탭의 표시 범위·기간·키워드를 분석하세요.",
  "접근 제한과 미표시를 구분하고 관찰하지 않은 키워드·순위·검색량은 추정하지 마세요."
].join(" ");

const blogCommands = {
  entertainment: { topic: "한국 연예", defaultCount: "10" },
  food: { topic: "국내 맛집·외식", defaultCount: "1" },
  fashion: { topic: "패션·스타일", defaultCount: "1" }
};

function commandPrompt(command, text, blogId) {
  const { topic, defaultCount } = blogCommands[command];
  const arg = text.trim().split(/\s+/).slice(1).join(" ").toLowerCase();
  const entertainment = command === "entertainment";
  const instructions = [entertainment ? skill : [
    "네이버 블로그 작업입니다. ~/.codex/guides/blog-writing.md를 먼저 읽어 주세요.",
    `최근 ${topic} 동향은 네이버 크리에이터 어드바이저·통합검색과 확인 가능한 원문으로 조사해 주세요.`,
    "접근하지 못한 화면이나 순위는 추정하지 말고, 직접 방문하거나 착용하지 않은 경험은 만들지 마세요."
  ].join(" "), naverResearch].join(" ");
  if (arg === "status" || arg === "상태") {
    const statusInstructions = entertainment ? skill : "네이버 블로그 임시저장 목록 조회 작업입니다. ~/.codex/guides/blog-writing.md를 읽고 기존 로그인 세션을 사용해 주세요.";
    return `${statusInstructions} 네이버 \`${blogId}\`의 현재 임시저장 목록을 조회하고 확인된 ${topic} 글의 제목과 건수를 알려주세요. 조회만 해 주세요.`;
  }
  if (arg === "preview" || arg === "미리보기") {
    return `${instructions} 최근 ${topic} 트렌드와 네이버 메이트를 조사하고 새 글 1건의 원고를 텔레그램에 미리보기로 보여주세요. 이 요청의 범위는 조사와 집필입니다. 네이버 편집기에 입력하거나 저장하지 마세요.`;
  }
  let count = /^(?:(?:save|저장|임시저장) )?([1-9]|[12]\d|30)(?: ?[건개])?$/.exec(arg)?.[1];
  if (!arg) count = defaultCount;
  if (/^(?:save|저장|임시저장)$/.test(arg)) count = "1";
  if (!count) return null;
  return [
    instructions,
    `새 ${topic} 글 ${count}건을 조사하고 공통 작업 흐름으로 집필해 네이버 ${blogId} 블로그에 임시저장한 뒤 실제 임시저장 목록과 대조해 주세요.`,
    "검수한 완성 원고는 공통 Python 저장기 (" + naverDraftWorker + ")에 JSON으로 넘기세요.",
    "같은 주제의 발행 글과 기존 임시저장을 확인해 중복을 피하세요. 임시저장 작업 지침에 따라 전용 저장 기능을 쓰고, 저장 응답과 원격 목록에서 글별로 제목과 번호를 확인하세요.",
    "큰 사진은 같은 원본의 적당한 해상도를 우선 사용하세요. 업로드가 멈추면 편집기의 첨부 상태부터 확인한 뒤 중복 없이 복구하고, 사진이나 저장 검증이 누락되면 확인한 범위를 알려주세요.",
    "저장 상태가 불명확하면 새 초안을 만들어 재시도하지 마세요. 발행은 사용자가 직접 합니다."
  ].join(" ");
}

export function registerBlogCommands(bot, config, handleCodexMessage) {
  const msg = createMessageFormatter((key) => textFor(config.telegramLanguage ?? "ko", key));
  for (const command of Object.keys(blogCommands)) {
    bot.command(command, async (ctx) => {
      if (!isBlogOperator(ctx, config)) {
        await ctx.reply(msg("ui.blogOperatorOnly"));
        return;
      }
      const prompt = commandPrompt(command, ctx.message?.text ?? "", config.naverBlogId);
      if (!prompt) {
        await ctx.reply([
          msg("ui.blogInvalidCount", { command }),
          msg("ui.blogHelpSave", { command }),
          msg("ui.blogHelpPreview", { command }),
          msg("ui.blogHelpStatus", { command }),
        ].join("\n"));
        return;
      }
      await handleCodexMessage(ctx, prompt, async () => []);
    });
  }
}
