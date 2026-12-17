import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import os from "node:os";
import { field, messages, probe, rpc } from "../scripts/probe-code-mode.mjs";
import { verifyCodexRuntime } from "../src/maintenance/update_install.js";
import { verifyRelease } from "../src/maintenance/update_runner.js";
import { dependencyTreeDigest } from "../src/maintenance/tree_integrity.js";

function frame(data) {
  const header = Buffer.alloc(5);
  header.writeUInt32BE(data.length, 1);
  return Buffer.concat([header, data]);
}

test("code mode RPC writes a framed short field and rejects long values", () => {
  let sent;
  const client = { request: (headers) => {
    assert.equal(headers[":path"], "/codex.code_mode.v1.CodeModeHost/Execute");
    return { end: (data) => { sent = data; } };
  } };
  rpc(client, "Execute", [field(1, "x")]);
  assert.deepEqual([...sent], [0, 0, 0, 0, 3, 10, 1, 120]);
  assert.throws(() => field(1, "x".repeat(128)), /field size/);
});

test("code mode handles split frames and rejects invalid and truncated streams", async () => {
  const bytes = Buffer.concat([frame(Buffer.from("a")), frame(Buffer.from("b"))]);
  const chunks = [bytes.subarray(0, 3), bytes.subarray(3)];
  assert.deepEqual((await Array.fromAsync(messages(chunks))).map(String), ["a", "b"]);
  await assert.rejects(Array.fromAsync(messages([bytes.subarray(0, 5)])), /Truncated/);
  await assert.rejects(Array.fromAsync(messages([Buffer.from([1, 0, 0, 0, 1, 0])])), /Unsupported/);
  await assert.rejects(Array.fromAsync(messages([Buffer.alloc(65537)])), /Oversized/);
});

test("code mode requires an opened session, correct calculation and successful completion", async () => {
  function client(text, completion, opened = field(1, field(1, "session"))) {
    return { request: (headers) => {
      const first = headers[":path"].endsWith("/OpenSession");
      const event = first ? opened : field(2, Buffer.concat([field(2, field(1, field(1, text))), completion]));
      return {
        end(data) {
          if (first) return;
          assert.ok(data.includes(field(1, "session")));
          assert.ok(data.includes("6 * 7"));
        },
        async *[Symbol.asyncIterator]() { yield frame(event); }
      };
    } };
  }
  await probe(client("codex-probe-42", field(5, "")));
  await assert.rejects(probe(client("wrong", field(5, ""))), /execution failed/);
  await assert.rejects(probe(client("codex-probe-42", field(5, field(1, "error")))), /execution failed/);
  await assert.rejects(probe(client("codex-probe-42", field(3, ""))), /execution failed/);
  await assert.rejects(probe(client("", field(5, ""), Buffer.from([10, 4, 10, 2]))), /session unavailable/);
});

test("runtime rejects incorrect helper versions, probe output and bundled search results", async (t) => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "runtime-test-"));
  t.after(() => fs.rm(dir, { recursive: true, force: true }));
  const release = path.join(dir, "candidate");
  await fs.mkdir(release);
  const version = "0.178.0";
  const outputs = ["codex-cli " + version, "codex-exec-server " + version, "codex-probe-42", version];
  for (const index of [0, 1, 2, 3]) {
    let next = 0;
    await assert.rejects(verifyCodexRuntime(release, version, async (_file, _args, options) => {
      assert.equal(options.env.CODEX_HOME, options.cwd);
      assert.equal(options.env.HOME, options.cwd);
      assert.equal(options.env.OPENAI_API_KEY, undefined);
      return { stdout: next === index ? "incorrect" : outputs[next++] };
    }), [/CLI version/, /Exec server/, /Code mode/, /search tool/][index]);
    assert.deepEqual(await fs.readdir(dir), ["candidate"]);
  }
  const hash = await dependencyTreeDigest(release);
  await verifyRelease(release, hash);
  await fs.writeFile(path.join(release, "unexpected"), "changed");
  await assert.rejects(verifyRelease(release, hash), /changed after staging/);
});
