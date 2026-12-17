import test from "node:test";
import assert from "node:assert/strict";
import { createTelegramRuntimeContext } from "../src/telegram/runtime_context.js";

function createFixture(options = {}) {
  const sent = [];
  const chats = new Map();
  const runtime = createTelegramRuntimeContext({
    bot: {
      telegram: {
        sendMessage: async (...args) => { sent.push(["message", ...args]); },
        sendChatAction: async (...args) => { sent.push(["action", ...args]); }
      }
    },
    settings: { personaPrompt: "", uploadMaxBytes: 0, uploadDir: "/tmp/unused" },
    chats: {
      getEffectiveOptions: () => options,
      get(chatKey) {
        if (!chats.has(chatKey)) chats.set(chatKey, {});
        return chats.get(chatKey);
      }
    },
    persistence: { save: async () => {} },
    localization: { language: () => "en", text: (key) => key },
    formatting: { bytes: String }
  });
  return { runtime, sent, chats };
}

test("synthetic Telegram context preserves topic and reply routing", async () => {
  const { runtime, sent } = createFixture();
  const ctx = runtime.createSyntheticCtx({
    chatKey: "-100:42",
    chatId: -100,
    chatType: "supergroup",
    messageThreadId: 42,
    replyToMessageId: 9
  });

  assert.equal(ctx.chat.id, -100);
  assert.equal(ctx.message.message_thread_id, 42);
  await ctx.reply("hello");
  await ctx.sendChatAction("typing");
  assert.equal(sent[0][3].message_thread_id, 42);
  assert.equal(sent[0][3].reply_parameters.message_id, 9);
  assert.equal(sent[1][3].message_thread_id, 42);
});

test("synthetic contexts decode topic keys for replies, media metadata and typing", async () => {
  const { runtime, sent } = createFixture();
  const ctx = runtime.createSyntheticCtx("-100123:topic:42");
  assert.equal(ctx.chat.id, -100123);
  assert.equal(runtime.getChatKey(ctx), "-100123:topic:42");
  await ctx.reply("topic reply"); await ctx.sendChatAction("typing");
  assert.equal(sent[0][1], -100123); assert.equal(sent[0][3].message_thread_id, 42);
  assert.equal(sent[1][3].message_thread_id, 42);
  const objectCtx = runtime.createSyntheticCtx({ chatKey: "-100123:topic:44" });
  assert.equal(objectCtx.chat.id, -100123); assert.equal(objectCtx.message.message_thread_id, 44);
  const general = runtime.createSyntheticCtx({ chatKey: "-100123", messageThreadId: 1 });
  await general.reply("general reply");
  assert.equal(sent.at(-1)[3].message_thread_id, undefined);
});

test("command helpers and Telegram metadata normalize runtime input", () => {
  const { runtime } = createFixture();
  const ctx = {
    chat: { id: 7 },
    message: { text: "  /queue next ", message_id: 11, message_thread_id: 3 },
    update: { update_id: 12 }
  };
  assert.equal(runtime.getChatKey(ctx), "7:topic:3");
  assert.equal(runtime.commandName(ctx), "queue");
  assert.equal(runtime.getCommandArgs(ctx), "next");
  assert.deepEqual(runtime.telegramMessageMeta(ctx), {
    chatType: undefined,
    messageThreadId: 3,
    replyToMessageId: undefined,
    originMessageId: 11,
    originUpdateId: 12
  });
});

test("existing turn contexts are reused without mutation", () => {
  const { runtime } = createFixture();
  const ctx = { chat: { id: 1 } };
  const turn = { ctx };
  assert.equal(runtime.ensureTurnContext(turn), ctx);
  assert.equal(turn.ctx, ctx);
});

test("only interactive streamed turns with agent updates request progress", () => {
  const options = { liveProgressEnabled: true, liveProgressSource: "both", streamEvents: true };
  const { runtime, chats } = createFixture(options);
  const render = () => runtime.applyPersonaPrompt("message", { chatKey: "chat" });
  assert.match(render(), /60 seconds/);
  assert.match(render(), /<\/style_instruction>\n\nmessage$/);
  options.liveProgressSource = "agent";
  assert.match(render(), /60 seconds/);
  for (const change of [{ liveProgressSource: "activity" }, { liveProgressEnabled: false }, { streamEvents: false }]) {
    const saved = { ...options };
    Object.assign(options, change);
    assert.doesNotMatch(render(), /60 seconds/);
    Object.assign(options, saved);
  }
  chats.set("chat", { outputSchema: { type: "object" } });
  assert.doesNotMatch(render(), /60 seconds/);
  assert.doesNotMatch(runtime.applyPersonaPrompt("new"), /60 seconds/);
});

test("unattended prompts preserve silence instructions without reading chat state", () => {
  const { runtime, chats } = createFixture();
  const job = runtime.applyPersonaPrompt("Return JSON", { background: true });
  assert.match(job, /Unattended job.*silence conditions/);
  assert.doesNotMatch(job, /60 seconds/);
  assert.ok(job.endsWith("\n\nReturn JSON"));
  assert.equal(chats.size, 0);
});
