import test from "node:test";
import assert from "node:assert/strict";
import { runtimeRoutesFixture } from "./helpers/runtime_routes_fixture.mjs";
import { prepareBlogDraft, registerBlogDraftCommand } from "../src/telegram/blog_draft_command.js";

async function press(f, data) {
  assert.ok(f.buttons().some((b) => b.callback_data === data), `Missing visible action ${data}`);
  await f.click(data);
  assert.doesNotMatch(f.messages.at(-1)?.html || "", /Telegram bot error/);
}

test("the entertainment command routes authorized requests to the Codex skill", async (t) => {
  const f = await runtimeRoutesFixture(t, { naverBlogId: "test-blog" });
  f.r.config.operatorUserIds = new Set(["1"]);

  await f.send("/entertainment");
  await f.send("/entertainment 임시저장 3건");
  await f.send("/entertainment preview");
  await f.send("/entertainment status");
  await f.send("/entertainment 31");
  await f.send("/entertainment", { userId: 2, chatId: 2 });

  assert.equal(f.forwarded.length, 4);
  for (const prompt of f.forwarded) {
    assert.ok(prompt.startsWith("$entertainment-trend-research "));
  }
  assert.match(f.forwarded[0], /10건.*임시저장/);
  assert.match(f.forwarded[1], /3건.*임시저장/);
  assert.match(f.forwarded[2], /1건.*미리보기/);
  assert.match(f.forwarded[3], /임시저장 목록을 조회/);
  for (const prompt of f.forwarded.slice(0, 3)) {
    assert.match(prompt, /네이버 데이터랩 검색어 트렌드/);
    assert.match(prompt, /관련 검색어/);
    assert.match(prompt, /크리에이터 어드바이저 트렌드 탭/);
  }
  assert.doesNotMatch(f.forwarded[3], /네이버 데이터랩/);
  assert.ok(f.apiCalls.some(({ payload }) => payload.text?.includes("저장 개수를 읽지 못해")));
  assert.ok(f.apiCalls.some(({ payload }) => payload.text?.includes("운영자의 개인 대화")));
});

test("food and fashion commands separate drafting, previews, and read-only status", async (t) => {
  const f = await runtimeRoutesFixture(t, { naverBlogId: "test-blog" });
  f.r.config.operatorUserIds = new Set(["1"]);

  await f.send("/food");
  await f.send("/fashion 임시저장 2건");
  await f.send("/food preview");
  await f.send("/fashion status");
  await f.send("/food 31");
  await f.send("/fashion 1", { userId: 2, chatId: 2 });

  assert.equal(f.forwarded.length, 4);
  assert.match(f.forwarded[0], /국내 맛집·외식 글 1건.*임시저장.*저장 응답과 원격 목록/);
  assert.match(f.forwarded[1], /패션·스타일 글 2건.*임시저장.*중복/);
  assert.match(f.forwarded[2], /미리보기.*입력하거나 저장하지 마세요/);
  assert.match(f.forwarded[3], /패션·스타일 글의 제목과 건수.*조회만/);
  assert.ok(f.apiCalls.some(({ payload }) => payload.text?.includes("/food preview")));
  assert.ok(f.apiCalls.some(({ payload }) => payload.text?.includes("운영자의 개인 대화")));
});

test("the Naver commands do not activate without a configured blog", async (t) => {
  const f = await runtimeRoutesFixture(t);
  await f.send("/entertainment");
  await f.send("임시저장해");
  assert.deepEqual(f.forwarded, ["임시저장해"]);
});

test("blogdraft forwards finished manuscripts to a local worker and keeps preview read-only", async () => {
  let route;
  const bot = { use(handler) { route = handler; } };
  const calls = [];
  const replies = [];
  registerBlogDraftCommand(bot, { allowedUserIds: new Set(["1"]) }, async () => {
    assert.fail("text-only draft should not fetch attachments");
  }, async (job) => {
    calls.push(job);
    return { status: "saved", id: "12345" };
  });
  const makeCtx = (text, id = 1, reply = {}) => ({
    message: { text, reply_to_message: reply }, from: { id }, chat: { id, type: "private" },
    reply(value) { replies.push(value); }
  });
  const source = "# 준비한 제목\n\n문서의 첫 문단입니다.\n\n[원문](https://example.com/news)";
  await route(makeCtx("/blogdraft preview", 1, { text: source }), () => assert.fail());
  assert.equal(calls.length, 0);
  await route(makeCtx("/blogdraft\n" + source, 2), () => assert.fail());
  assert.equal(calls.length, 0);
  await route(makeCtx("/blogdraft\n" + source), () => assert.fail());
  assert.equal(calls.length, 1);
  assert.equal(calls[0].title, "준비한 제목");
  assert.match(calls[0].markup, /href="https:\/\/example\.com\/news"/);
  assert.match(replies.at(-1), /12345/);
  assert.equal(prepareBlogDraft(source + "\n\n![착장 사진](photo)", true).caption, "착장 사진");
  assert.throws(() => prepareBlogDraft(source + "\n\n![외부 사진](https://example.com/a.jpg)", false));
});

function previous(f, expected) {
  const buttons = f.buttons().filter((b) => b.text.startsWith("⬅️ "));
  assert.equal(buttons.length, 1);
  assert.equal(buttons[0].callback_data, expected);
}

test("composed Telegram routes navigate settings, mutate an option, return and close", async (t) => {
  const f = await runtimeRoutesFixture(t);
  await f.send("/menu");
  await press(f, "p:settings");
  previous(f, "p:main");
  await press(f, "p:settings_runtime");
  await press(f, "p:settings_runtime_output");
  previous(f, "p:settings_runtime");
  const setting = f.buttons().find((b) => b.callback_data.startsWith("set:runtime_reactions:"));
  assert.ok(setting);
  await press(f, setting.callback_data);
  assert.ok(Object.hasOwn(f.state.runtime, "telegramReactionsEnabled"));
  previous(f, "p:settings");
  await press(f, "p:settings");
  await press(f, "p:main");
  const panel = f.messages.at(-1), count = f.messages.length;
  await press(f, "ui:close:menu");
  assert.ok(f.apiCalls.some((call) => call.method === "deleteMessage" && call.payload.message_id === panel.message_id));
  assert.equal(f.messages.length, count);
  assert.doesNotMatch(panel.text || "", /메뉴를 닫았습니다/);
});

test("composed tools and workspace menus preserve their entry route", async (t) => {
  const f = await runtimeRoutesFixture(t);
  await f.send("/menu");
  await press(f, "p:tools");
  for (const action of ["health", "doctor", "logs", "logs_error", "whoami", "config"]) {
    await press(f, `tool:${action}`);
    previous(f, "p:tools");
    await press(f, "p:tools");
  }
  await press(f, "w:mcp:tools");
  await f.press("이전");
  assert.ok(f.buttons().some((b) => b.callback_data === "tool:health"));
});

test("account usage routing preserves account selection and the accounts parent", async (t) => {
  const f = await runtimeRoutesFixture(t);
  const account = await f.store.create("Second");
  await f.store.update(account.id, { status: "ready" });
  await f.send("/menu");
  await press(f, "acct:list");
  await press(f, "acct:usage:default:accounts");
  await press(f, `acct:usage:${account.id}:accounts`);
  previous(f, "acct:list");
  assert.equal(f.r.getChatState("1").accountId, "default");
  assert.deepEqual(f.usageReads, ["default", account.id]);
  await press(f, "acct:list");
  await press(f, "p:main");
  await f.send("/usage");
  previous(f, "p:main");
});

test("full middleware rejects a foreign user, isolates topics, and consumes stale input safely", async (t) => {
  const f = await runtimeRoutesFixture(t);
  await f.send("/projects", { threadId: 7 });
  const old = globalThis.structuredClone(f.messages.at(-1));
  const button = f.buttons().find((b) => b.text.includes("현재"));
  assert.ok(button);
  await f.click(button.callback_data, old, { userId: 999 });
  assert.equal(f.messages.length, 1);
  await f.click(button.callback_data, old, { threadId: 8 });
  assert.match(f.apiCalls.findLast((call) => call.method === "answerCallbackQuery").payload.text, /만료/);
  assert.equal(f.messages.length, 1);
  assert.equal(f.messages.at(-1).html, old.html);
  await f.click(button.callback_data, old);
  await f.send("/accounts", { threadId: 7 });
  await f.send("do work", { threadId: 7 });
  assert.deepEqual(f.forwarded, ["do work"]);
  await f.send("/projects", { threadId: 7 });
  const expired = globalThis.structuredClone(f.messages.at(-1));
  const callback = f.buttons()[0].callback_data;
  f.clock.now += 16 * 60_000;
  await f.click(callback, expired);
  assert.match(f.apiCalls.findLast((call) => call.method === "answerCallbackQuery").payload.text, /만료/);
  assert.equal(f.messages.at(-1).html, expired.html);
});
