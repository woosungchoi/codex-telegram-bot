import { textFor } from "../src/i18n.js";
import test from "node:test";
import assert from "node:assert/strict";
import { createChatOptionsController } from "../src/codex/chat_options_controller.js";

function createHarness(defaultAccountId) {
  const state = { chats: {} };
  const threadCache = new Map();
  const ensured = [];
  const replies = [];
  const controller = createChatOptionsController({
    settings: {
      workingDirectory: "/workspace",
      skipGitRepoCheck: true,
      approvalPolicy: "on-request",
      sandboxMode: "workspace-write",
      reasoningEffort: "high",
      webSearchMode: "cached",
      liveProgressEnabled: () => true,
      liveProgressSource: "agent",
      liveProgressDeletePolicy: "on_success",
      model: "gpt-test",
      networkAccessEnabled: false,
      webSearchEnabled: true,
      additionalDirectories: ["/shared"],
      uploadDir: "/uploads"
    },
    stateStore: { chats: state.chats, defaultAccountId: () => defaultAccountId, save: async () => {} },
    threadCache,
    models: { list: async () => [] },
    telegram: {
      commandName: () => "option",
      formatOptionsHtml: () => "options",
      getChatKey: () => "chat",
      getCommandArgs: () => "",
      rejectIfActive: async () => false,
      replyHtml: async (_ctx, html) => replies.push(html)
    },
    validation: {
      ensureDirectory: async (...args) => ensured.push(args),
      parseRequiredBoolean: (value, label) => {
        if (["on", "true"].includes(value)) return true;
        if (["off", "false"].includes(value)) return false;
        throw new Error(`${label} must be on or off.`);
      },
      validApprovalPolicies: new Set(["never", "on-request"]),
      validLiveProgressDeletePolicies: new Set(["always", "on_success", "never"]),
      validLiveProgressSources: new Set(["agent", "activity", "both"]),
      validSandboxModes: new Set(["read-only", "workspace-write"]),
      validServiceTiers: new Set(["fast", "flex"]),
      validWebSearchModes: new Set(["disabled", "cached", "live"])
    },
    text: (key) => textFor("en", key),
    now: () => new Date("2026-07-21T06:07:08.000Z")
  });
  return { controller, ensured, replies, state, threadCache };
}

test("new chats use the remaining account after default removal", () => {
  const { controller } = createHarness("managed-account");
  assert.equal(controller.getChatState("new-chat").accountId, "managed-account");
});

test("bound topic folders survive preference resets and cannot be changed with workdir", async () => {
  const { controller } = createHarness();
  const topic = controller.getChatState("-100123:topic:4");
  topic.forumBinding = { id: "binding", cwd: "/project" };
  topic.options = {};
  assert.equal(controller.getEffectiveOptions("-100123:topic:4").workingDirectory, "/project");
  await assert.rejects(controller.setOption("-100123:topic:4", "workingDirectory", "/different"), /binding|bound/);
  await assert.rejects(controller.setOption("-100123:topic:4", "workingDirectory", "default"), /binding|bound/);
  assert.equal(controller.getEffectiveOptions("-100123:topic:5").workingDirectory, "/workspace");
});

test("chat options merge configured defaults and initialize chat state deterministically", () => {
  const { controller, state } = createHarness();

  assert.deepEqual(controller.defaultChatOptions(), {
    workingDirectory: "/workspace",
    skipGitRepoCheck: true,
    approvalPolicy: "on-request",
    sandboxMode: "workspace-write",
    modelReasoningEffort: "high",
    webSearchMode: "cached",
    streamEvents: true,
    liveProgressEnabled: true,
    liveProgressSource: "agent",
    liveProgressDeletePolicy: "on_success",
    model: "gpt-test",
    networkAccessEnabled: false,
    webSearchEnabled: true,
    additionalDirectories: ["/shared"]
  });
  assert.deepEqual(controller.getChatState("chat"), {
    options: {},
    updatedAt: "2026-07-21T06:07:08.000Z"
  });
  state.chats.chat.outputSchema = { type: "object" };
  const signal = new AbortController().signal;
  assert.deepEqual(controller.buildTurnOptions("chat", signal), {
    signal,
    outputSchema: { type: "object" }
  });
  assert.equal(controller.effectiveModelSlug("chat"), "gpt-test");
  assert.equal(controller.getEffectiveOptions("chat").outputSchema, undefined);
});

test("chat option mutation validates values and invalidates cached threads", async () => {
  const { controller, ensured, state, threadCache } = createHarness();
  controller.getChatState("chat");
  threadCache.set("chat", { id: "cached" });

  await controller.setOption("chat", "workingDirectory", "/next");
  assert.deepEqual(ensured, [["/next", "working directory"]]);
  assert.equal(state.chats.chat.options.workingDirectory, "/next");
  assert.equal(threadCache.has("chat"), false);

  await controller.setOption("chat", "liveProgressEnabled", "false");
  assert.equal(state.chats.chat.options.liveProgressEnabled, false);
  await assert.rejects(
    () => controller.setOption("chat", "sandboxMode", "danger-full-access"),
    /sandbox must be one of/
  );
  assert.equal(state.chats.chat.options.sandboxMode, undefined);
});

test("chat option commands report usage without mutating state", async () => {
  const { controller, replies, state } = createHarness();

  await controller.updateOptionCommand({}, "sandboxMode", "mode");

  assert.deepEqual(state.chats, {});
  assert.match(replies[0], /Usage: <code>\/option &lt;mode&gt;<\/code>/);
});

test("attachment capabilities stay specific to each turn and are removed on the next turn", () => {
  const { controller } = createHarness();
  assert.deepEqual(controller.getEffectiveOptions("a", ["/uploads/a"]).additionalDirectories, ["/shared", "/uploads/a"]);
  assert.deepEqual(controller.getEffectiveOptions("b", ["/uploads/b"]).additionalDirectories, ["/shared", "/uploads/b"]);
  assert.deepEqual(controller.getEffectiveOptions("a", []).additionalDirectories, ["/shared"]);
  assert.deepEqual(controller.getEffectiveOptions("b", []).additionalDirectories, ["/shared"]);
});

test("Astra 6.3 maps legacy ultrafast without changing stored preferences or ultra reasoning", () => {
  const { controller } = createHarness();
  const chat = controller.getChatState("legacy");
  chat.options = { model: "gpt-6.3-astra", serviceTier: "ultrafast", modelReasoningEffort: "ultra" };
  const effective = controller.getEffectiveOptions("legacy");
  assert.equal(effective.serviceTier, "fast");
  assert.equal(effective.modelReasoningEffort, "ultra");
  assert.equal(chat.options.serviceTier, "ultrafast");
  chat.options.model = "custom-model";
  assert.equal(controller.getEffectiveOptions("legacy").serviceTier, "ultrafast");
  chat.options = { model: "gpt-6.3-astra" };
  assert.equal(controller.getEffectiveOptions("legacy").modelReasoningEffort, "high");
  assert.equal(controller.getEffectiveOptions("legacy").serviceTier, undefined);
});
