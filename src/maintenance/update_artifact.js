import fs from "node:fs/promises";
import { constants } from "node:fs";
import { createHash } from "node:crypto";
import { gunzipSync } from "node:zlib";

export async function approvedArtifact(config, target) {
  if (!config.codexUpdateTrustFile) throw new Error("CLI update disabled: configure an independently reviewed CODEX_UPDATE_TRUST_FILE first.");
  const file = await fs.open(config.codexUpdateTrustFile, constants.O_RDONLY | constants.O_NOFOLLOW);
  try {
    const stat = await file.stat();
    if (!stat.isFile() || stat.size > 64 * 1024 || (stat.mode & 0o022)) throw new Error("Unsafe update trust manifest.");
    const manifest = JSON.parse(await file.readFile("utf8"));
    const entry = manifest.artifacts?.find((a) => a.version === target && a.platform === process.platform && a.arch === process.arch);
    if (!entry || !/^[a-f0-9]{64}$/.test(entry.sha256) || entry.format !== "tar.gz") throw new Error("No independently approved artifact for this version/platform.");
    if (entry.layout !== "codex-package-v1") throw new Error("Full Codex package approval required. Single-binary updates are disabled.");
    const url = new URL(entry.url);
    if (url.protocol !== "https:" || url.username || url.password || entry.binary !== "codex") throw new Error("Invalid approved artifact metadata.");
    return entry;
  } finally { await file.close(); }
}

export function extractApprovedPackage(compressed, entry) {
  if (compressed.length > 256 * 1024 * 1024 || createHash("sha256").update(compressed).digest("hex") !== entry.sha256) throw new Error("Update artifact digest mismatch.");
  const tar = gunzipSync(compressed, { maxOutputLength: 512 * 1024 * 1024 });
  const files = new Map();
  const seen = new Set();
  let terminated = false;
  for (let offset = 0; offset + 512 <= tar.length;) {
    const header = tar.subarray(offset, offset + 512);
    if (header.every((byte) => byte === 0)) {
      if (tar.length - offset < 1024 || tar.subarray(offset).some(Boolean)) throw new Error("Invalid archive trailer.");
      terminated = true;
      break;
    }
    const field = (a, b) => header.subarray(a, b).toString("utf8").replace(/\0.*$/s, "");
    const stored = field(148, 156).trim();
    const actual = [...header].reduce((sum, byte, i) => sum + (i >= 148 && i < 156 ? 32 : byte), 0);
    if (!/^[0-7]+$/.test(stored) || parseInt(stored, 8) !== actual) throw new Error("Invalid tar header checksum.");
    const name = [field(345, 500), field(0, 100)].filter(Boolean).join("/");
    const sizeField = field(124, 136).trim();
    const type = header[156];
    if (!/^[0-7]+$/.test(sizeField) || !name || name.startsWith("/") || name.includes("\\") || name.split("/").includes("..")) throw new Error("Unsafe archive entry (path, link or extension).");
    const size = parseInt(sizeField, 8);
    if (!Number.isSafeInteger(size) || offset + 512 + size > tar.length) throw new Error("Truncated update archive.");
    // Official packages include one timestamp-only PAX record per entry.
    // Never interpret path, linkpath, size, or other extraction overrides.
    if (type === 120 && name === "././@PaxHeader" && size <= 64) {
      const record = tar.subarray(offset + 512, offset + 512 + size).toString("utf8");
      if (!record.startsWith(`${size} `) || !/^\d+ mtime=\d+(?:\.\d+)?\n$/.test(record)) throw new Error("Unsafe archive metadata.");
      offset += 1024;
      continue;
    }
    if (![0, 48, 53].includes(type)) throw new Error("Unsafe archive link or extension.");
    const relative = type === 53 ? name.replace(/\/$/, "") : name;
    if (!relative.split("/").every((segment) => /^[A-Za-z0-9_-][A-Za-z0-9_.+-]*$/.test(segment))
      || !/^(?:codex-package\.json|(?:bin|codex-resources|codex-path)(?:\/.*)?)$/.test(relative)
      || seen.has(relative) || seen.size >= 4096) throw new Error("Unexpected or duplicate package path.");
    seen.add(relative);
    const mode = field(100, 108).trim();
    if (!/^[0-7]+$/.test(mode)) throw new Error("Invalid archive mode.");
    if (type !== 53) {
      files.set(relative, { data: tar.subarray(offset + 512, offset + 512 + size), executable: Boolean(parseInt(mode, 8) & 0o100) });
    } else if (size !== 0) throw new Error("Invalid archive directory.");
    offset += 512 + Math.ceil(size / 512) * 512;
  }
  if (!terminated) throw new Error("Missing archive trailer.");
  const manifest = files.get("codex-package.json")?.data;
  if (!manifest?.length || manifest.length > 65536) throw new Error("Full Codex package manifest required.");
  const pkg = JSON.parse(manifest.toString("utf8"));
  const cpu = { arm64: "aarch64", x64: "x86_64" }[process.arch];
  if (!cpu || pkg.layoutVersion !== 1 || pkg.variant !== "codex" || pkg.version !== entry.version
    || pkg.target !== `${cpu}-unknown-linux-musl` || pkg.entrypoint !== "bin/codex"
    || pkg.execServer !== "bin/codex-exec-server" || pkg.resourcesDir !== "codex-resources"
    || pkg.pathDir !== "codex-path") throw new Error("Codex package layout, platform or version mismatch.");
  for (const file of ["bin/codex", "bin/codex-code-mode-host", "bin/codex-exec-server", "codex-path/rg", "codex-resources/bwrap"]) {
    if (!files.get(file)?.executable || !files.get(file).data.length) throw new Error(`Missing or non-executable package component: ${file}`);
  }
  return files;
}
