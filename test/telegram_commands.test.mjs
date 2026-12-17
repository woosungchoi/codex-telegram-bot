import test from "node:test";
import assert from "node:assert/strict";
import { isRegisteredTelegramCommandText } from "../src/telegram_commands.js";
import { botCommandMessage } from "./helpers/fixture.mjs";

test("registered commands are recognized", () => {
  assert.equal(isRegisteredTelegramCommandText({ text: "/start", entities: [{ type: "bot_command", offset: 0, length: 6 }] }), true);
  assert.equal(isRegisteredTelegramCommandText({ text: "/queue_mode_safe", entities: [{ type: "bot_command", offset: 0, length: 16 }] }), true);
  assert.equal(isRegisteredTelegramCommandText({ text: "/recovery_status", entities: [{ type: "bot_command", offset: 0, length: 16 }] }), true);
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/skills")), true);
  for (const command of ["/steer", "/steer@my_bot", "/queue_mode_steer"]) {
    assert.equal(isRegisteredTelegramCommandText(botCommandMessage(command)), true);
  }
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/usage")), true);
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/usage@my_bot")), true);
  assert.equal(isRegisteredTelegramCommandText({ text: "/start@my_bot", entities: [{ type: "bot_command", offset: 0, length: 13 }] }), true);
});

test("extended reasoning shortcuts are recognized in supported command forms", () => {
  for (const command of ["/reasoning_max", "/reasoning_ultra", "/reasoning_persistent"]) {
    const cases = [
      ["exact bot_command entity", botCommandMessage(command)],
      ["entity-less exact command", { text: command }],
      ["@bot mention", botCommandMessage(`${command}@my_bot`)],
      ["uppercase command", botCommandMessage(command.toUpperCase())],
      ["entity-less command with arguments", { text: `${command} apply this` }]
    ];
    for (const [label, message] of cases) {
      assert.equal(isRegisteredTelegramCommandText(message), true, `${command}: ${label}`);
    }
  }
});

test("slash-prefixed paths and unknown commands are treated as normal text", () => {
  assert.equal(isRegisteredTelegramCommandText({ text: "/home/openclaw/.openclaw/ahahhss 이 폴더를 봐줘", entities: [{ type: "bot_command", offset: 0, length: 36 }] }), false);
  assert.equal(isRegisteredTelegramCommandText({ text: "/tmp/project check this" }), false);
  assert.equal(isRegisteredTelegramCommandText({ text: "/unknown_command please handle this", entities: [{ type: "bot_command", offset: 0, length: 16 }] }), false);
});

test("ordinary text is not a command", () => {
  assert.equal(isRegisteredTelegramCommandText({ text: "please inspect /home/openclaw" }), false);
  assert.equal(isRegisteredTelegramCommandText({ text: "" }), false);
});

test("commands with bot mention only match registered command name", () => {
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/queue@my_bot", 13)), true);
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/skills@my_bot", 14)), true);
  assert.equal(isRegisteredTelegramCommandText(botCommandMessage("/not_registered@my_bot", 22)), false);
});

test("leading whitespace slash paths are normal text unless registered command", () => {
  assert.equal(isRegisteredTelegramCommandText({ text: "   /tmp/project check" }), false);
  assert.equal(isRegisteredTelegramCommandText({ text: "   /status" }), true);
});
