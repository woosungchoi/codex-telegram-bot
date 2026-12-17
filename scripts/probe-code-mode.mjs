// Local, credential-free probe of codex.code_mode.v1.CodeModeHost over gRPC stdio.
// Keep this in a bounded subprocess so stalled hosts cannot block an update.
import { spawn } from "node:child_process";
import { connect } from "node:http2";
import { Duplex } from "node:stream";
import { once } from "node:events";
import { randomUUID } from "node:crypto";

// The request only uses short, length-delimited protobuf strings.
export function field(number, value) {
  const bytes = Buffer.from(value);
  if (bytes.length > 127) throw new Error("Unexpected code mode field size");
  return Buffer.concat([Buffer.from([number * 8 + 2, bytes.length]), bytes]);
}

export function rpc(client, method, fields) {
  const stream = client.request({
    ":method": "POST", ":path": "/codex.code_mode.v1.CodeModeHost/" + method,
    "content-type": "application/grpc", te: "trailers"
  });
  const data = Buffer.concat(fields);
  const header = Buffer.alloc(5);
  header.writeUInt32BE(data.length, 1);
  stream.end(Buffer.concat([header, data]));
  return stream;
}

export async function* messages(stream) {
  let data = Buffer.alloc(0);
  for await (const chunk of stream) {
    data = Buffer.concat([data, chunk]);
    if (data.length > 65536) throw new Error("Oversized code mode probe response");
    while (data.length >= 5) {
      const end = 5 + data.readUInt32BE(1);
      if (data[0] !== 0 || end > 65536) throw new Error("Unsupported code mode frame");
      if (end > data.length) break;
      yield data.subarray(5, end);
      data = data.subarray(end);
    }
  }
  if (data.length) throw new Error("Truncated code mode probe response");
}

export async function probe(client) {
  const lease = messages(rpc(client, "OpenSession", []));
  const { value: opened } = await lease.next();
  if (opened?.[0] !== 10 || opened[2] !== 10 || !opened[3] || opened[3] > 127 || opened.length < 4 + opened[3]) throw new Error("Code mode session unavailable");
  const session = opened.subarray(4, 4 + opened[3]);
  const result = rpc(client, "Execute", [
    field(1, session), field(2, randomUUID()), field(3, randomUUID()), field(4, 'text("codex-probe-" + (6 * 7))')
  ]);
  for await (const event of messages(result)) {
    if (event[0] === 18 && event.includes(field(2, field(1, field(1, "codex-probe-42")))) && event.includes(field(5, ""))) return;
  }
  throw new Error("Code mode execution failed");
}

if (import.meta.main) {
  const host = spawn(process.argv[2], ["--listen", "grpc+stdio://"], { stdio: ["pipe", "pipe", "inherit"] });
  const client = connect("http://localhost", {
    createConnection: () => Duplex.from({ readable: host.stdout, writable: host.stdin })
  });

  const timer = setTimeout(() => host.kill("SIGKILL"), 6000);
  try {
    await Promise.race([probe(client), once(host, "exit").then(() => { throw new Error("Code mode host exited early"); })]);
    console.log("codex-probe-42");
  } finally {
    clearTimeout(timer);
    client.destroy();
    host.kill("SIGKILL");
  }
}
