import test from "node:test";
import assert from "node:assert/strict";
import {
  buildStyleInstructionPrompt,
  defaultPersonaPrompt,
  defaultRichMarkdownPrompt
} from "../src/codex/prompts.js";

test("default style instructions include English rich Markdown guidance", () => {
  const prompt = buildStyleInstructionPrompt({ language: "en" });
  assert.match(prompt, /Response style instructions:/);
  assert.match(prompt, /Telegram Rich Markdown formatting instructions:/);
  assert.match(prompt, /Markdown tables/);
  assert.match(prompt, /inline code/);
  assert.match(prompt, /fenced code blocks/);
  assert.match(prompt, /\*\*bold\*\*/);
  assert.match(prompt, /Answer simple questions directly/);
  assert.match(prompt, /only when they fit on mobile/);
  assert.match(prompt, /actual available HTTP\(S\) URLs directly/);
  assert.match(prompt, /Keep local paths as inline code/);
});

test("style instructions keep image tool output bounded and rotate long image sessions", () => {
  const prompt = buildStyleInstructionPrompt({ language: "en" });
  assert.match(prompt, /never return multiple images in one tool result/);
  assert.match(prompt, /Never include raw image bytes, data URLs, or base64/);
  assert.match(prompt, /path, pixel dimensions, byte size, and SHA-256 hash/);
  assert.match(prompt, /one small low-resolution thumbnail/);
  assert.match(prompt, /at most 10 images in one conversation thread/);
  assert.match(prompt, /fresh \/new thread/);
});

test("default style instructions include Korean rich Markdown guidance", () => {
  const prompt = buildStyleInstructionPrompt({ language: "ko" });
  assert.match(prompt, /응답 스타일 지침:/);
  assert.match(prompt, /Telegram Rich Markdown 서식 지침:/);
  assert.match(prompt, /Markdown 표/);
  assert.match(prompt, /inline code/);
  assert.match(prompt, /fenced code block/);
  assert.match(prompt, /\*\*bold\*\*/);
  assert.match(prompt, /모바일에서 한눈에 들어갈 때만/);
  assert.match(prompt, /실제로 이용 가능한 HTTP\(S\) 주소를 직접 제공합니다/);
  assert.match(prompt, /로컬 파일 경로는 inline code로 표시/);
});

test("default style instructions include Traditional Chinese rich Markdown guidance", () => {
  const prompt = buildStyleInstructionPrompt({ language: "zh-tw" });
  assert.match(prompt, /回覆風格指引：/);
  assert.match(prompt, /Telegram Rich Markdown 格式指引：/);
  assert.match(prompt, /繁體中文/);
  assert.match(prompt, /Markdown 表格/);
  assert.match(prompt, /inline code/);
  assert.match(prompt, /fenced code block/);
  assert.match(prompt, /\*\*bold\*\*/);
  assert.match(prompt, /手機上能一目了然/);
  assert.match(prompt, /實際可用的 HTTP\(S\) 網址/);
  assert.match(prompt, /本機檔案路徑使用 inline code/);
});

test("custom persona prompt is combined with persistent rich Markdown guidance", () => {
  const prompt = buildStyleInstructionPrompt({
    language: "ko",
    personaPrompt: "사용자 지정 말투"
  });
  assert.match(prompt, /^사용자 지정 말투\n\nTelegram Rich Markdown 서식 지침:/);
  assert.doesNotMatch(prompt, /응답 스타일 지침:/);
  assert.match(prompt, /Markdown 표/);
});

test("unsupported prompt language falls back to English", () => {
  assert.equal(defaultPersonaPrompt("missing"), defaultPersonaPrompt("en"));
  assert.equal(defaultRichMarkdownPrompt("missing"), defaultRichMarkdownPrompt("en"));
});

test("all Telegram prompts prioritize requested formats and verified outcomes", () => {
  for (const language of ["en", "ko", "ru", "zh-tw"]) {
    const guidance = defaultRichMarkdownPrompt(language);
    assert.ok(guidance.length < 700);
    assert.match(guidance, /JSON/);
    assert.match(guidance, /HTTP\(S\)/);
    const prompt = buildStyleInstructionPrompt({ language });
    assert.match(prompt, /Check feedback against evidence/);
    assert.match(prompt, /Complete and verify authorized work/);
    assert.match(prompt, /intended audience/);
    assert.doesNotMatch(prompt, /60 seconds|Unattended job/);
  }
});
