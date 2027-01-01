import test from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, writeFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { prepareBlogDraft, registerBlogDraftCommand } from "../src/telegram/blog_draft_command.js";

const manuscript = [
  "# 주제", "서식: v1", "카테고리: 연예/이슈", "주제: 스타·연예인", "태그: #네이버 #기록", "사진 캡션: 없음", "",
  "첫 문단은 ==핵심 사실==을 다룹니다.", "", "![첫 사진](photo:1)", "", "첫 장면",
  "", "![둘째 사진](photo:2)", "", "둘째 장면", "", "## 출처", "",
  "[공식 영상](https://www.youtube.com/watch?v=example&t=110s)"
].join("\n");

test("the template produces stable markup, exact timed links and optional length override", () => {
  const regular = prepareBlogDraft(manuscript, 2);
  assert.deepEqual(prepareBlogDraft(manuscript, 2), regular);
  assert.equal(regular.detailed, true);
  assert.equal(prepareBlogDraft(manuscript, 2, "short").detailed, false);
  assert.deepEqual(regular.tags, ["네이버", "기록"]);
  assert.equal(regular.category, "연예/이슈");
  assert.equal(regular.topic, "스타·연예인");
  assert.throws(() => prepareBlogDraft(manuscript.replace("주제: 스타·연예인\n", ""), 2), /카테고리와 네이버 글 주제/);
  assert.match(regular.markup, /<span style="background-color:#fff2a8">핵심 사실<\/span>/);
  assert.match(regular.markup, /watch\?v=example&amp;t=110s/);
  assert.match(regular.markup, /BLOGDRAFTPHOTOANCHOR:1[\s\S]*BLOGDRAFTPHOTOANCHOR:2/);
  assert.equal(regular.hideCaption, true);
  assert.throws(() => prepareBlogDraft(manuscript, 1), /사진 표시의 수/);
});

test("a Telegram album reply sends ordered photos and options to Python without Codex", async () => {
  let route;
  const downloads = [], jobs = [], replies = [];
  const folders = [];
  registerBlogDraftCommand({ use(handler) { route = handler; } },
    { allowedUserIds: new Set(["1"]) },
    async (_, id) => {
      downloads.push(id);
      const folder = await mkdtemp(join(tmpdir(), "naver-draft-test-"));
      folders.push(folder);
      const file = join(folder, "test.jpg");
      await writeFile(file, Buffer.from([255,216,255,217]));
      return file;
    },
    async (payload) => {
      jobs.push(payload);
      return { status: "saved", id: "224000000001" };
    });
  function context(message) {
    return { from: { id: 1 }, chat: { id: 1, type: "private" }, message,
      reply(message) { replies.push(message); } };
  }
  const first = { message_id: 10, media_group_id: "album-1", caption: "/blogdraft album", photo: [{ file_id: "first" }] };
  const second = { message_id: 11, media_group_id: "album-1", photo: [{ file_id: "second" }] };
  try {
    await route(context(first), () => assert.fail("marked album should be consumed"));
    const draft = { text: "/blogdraft short\n"+manuscript, reply_to_message: first };
    await route(context(draft), () => assert.fail());
    assert.equal(jobs.length, 0);
    await route(context(second), () => assert.fail("marked album should be consumed"));
    await route(context(draft), () => assert.fail());
    assert.deepEqual(downloads, ["first", "second"]);
    assert.equal(jobs.length, 1);
    assert.equal(jobs[0].detailed, false);
    assert.equal(jobs[0].sticker, "ogq_5e3bd7cbf8b23-23");
    assert.deepEqual(jobs[0].tags, ["네이버", "기록"]);
    assert.equal(jobs[0].category, "연예/이슈");
    assert.equal(jobs[0].topic, "스타·연예인");
    assert.deepEqual(jobs[0].photos.map((asset) => [asset.name, asset.caption, asset.hide_caption]),
      [["telegram-photo-1.jpg", "첫 사진", true], ["telegram-photo-2.jpg", "둘째 사진", true]]);
    assert.match(replies.at(-1), /224000000001.*사진 2장/);
  } finally {
    await Promise.all(folders.map((folder) => rm(folder, { recursive: true, force: true })));
  }
});

test("one natural-language request saves a replied-to ready manuscript through the worker", async () => {
  let route;
  const jobs = [], replies = [];
  registerBlogDraftCommand({ use(handler) { route = handler; } },
    { allowedUserIds: new Set(["1"]) },
    async () => assert.fail("this manuscript has no attachments"),
    async (payload) => {
      jobs.push(payload);
      return { status: "saved", id: "224000000002" };
    });
  const ready = manuscript.split("\n").filter((line) => !line.startsWith("![")).join("\n")
    .replace("태그: #네이버 #기록", "태그: #네이버 #기록\n분량: 짧게");
  const owner = { from: { id: 1 }, chat: { id: 1, type: "private" }, reply(text) { replies.push(text); } };
  const text = "임시저장해";
  await route({ ...owner, message: { text, reply_to_message: { text: ready } } }, () => assert.fail());
  assert.equal(jobs.length, 1);
  assert.equal(jobs[0].title, "주제");
  assert.match(replies[0], /224000000002/);
  const fallback = [];
  await route({ ...owner, message: { text } }, () => fallback.push("current conversation"));
  await route({ ...owner, message: { text: "임시저장해도 될까?", reply_to_message: { text: ready } } },
    () => fallback.push("question"));
  await route({ ...owner, from: { id: 2 }, message: { text, reply_to_message: { text: ready } } },
    () => fallback.push("other user"));
  assert.equal(jobs.length, 1);
  assert.deepEqual(fallback, ["current conversation", "question", "other user"]);
});
