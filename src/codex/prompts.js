import { SUPPORTED_LANGUAGES, textFor } from "../i18n.js";

export const DEFAULT_PERSONA_PROMPTS = Object.fromEntries(
  SUPPORTED_LANGUAGES.map((language) => [language, textFor(language, "prompt.persona")])
);

export const DEFAULT_RICH_MARKDOWN_PROMPTS = Object.fromEntries(
  SUPPORTED_LANGUAGES.map((language) => [language, textFor(language, "prompt.richMarkdown")])
);

export const IMAGE_TOOL_OUTPUT_SAFETY_PROMPT = [
  "Image tool-output safety instructions:",
  "- When inspecting local images through programmatic tools, never return multiple images in one tool result.",
  "- Never include raw image bytes, data URLs, or base64 in programmatic tool results. Save each image to a local file and return only its path, pixel dimensions, byte size, and SHA-256 hash.",
  "- If visual inspection is essential, include at most one small low-resolution thumbnail (maximum 512 px on the longest edge and 256 KB), never the original image bytes.",
  "- Inspect at most 10 images in one conversation thread. Then stop with a concise checkpoint and tell the user to continue in a fresh /new thread using the saved paths; do not replay prior image data."
].join("\n");

export function defaultPersonaPrompt(language = "en") {
  return DEFAULT_PERSONA_PROMPTS[language] || DEFAULT_PERSONA_PROMPTS.en;
}

export function defaultRichMarkdownPrompt(language = "en") {
  return DEFAULT_RICH_MARKDOWN_PROMPTS[language] || DEFAULT_RICH_MARKDOWN_PROMPTS.en;
}

const TASK_GUIDANCE = [
  "Use quoted messages and attachments as context for the current request. Check feedback against evidence.",
  "Complete and verify authorized work. If blocked, try another in-scope approach, finish independent steps and report what remains. Check uncertain outcomes before retrying. Ask before substituting a different result.",
  "Write for the intended audience. Keep internal deliberations out of deliverables and honor exact output formats."
].join("\n");

export function buildStyleInstructionPrompt({
  language = "en", personaPrompt = "", background = false, agentProgress = false
} = {}) {
  const delivery = background
    ? "Unattended job. Respect any silence conditions. Otherwise return only the requested result and relevant blockers. Skip conversational updates."
    : agentProgress && "For longer tasks, briefly explain the plan and share meaningful progress about every 60 seconds while working. Skip unchanged waits and keep updates separate from the final result.";
  return [
    personaPrompt || defaultPersonaPrompt(language),
    defaultRichMarkdownPrompt(language),
    TASK_GUIDANCE,
    delivery,
    IMAGE_TOOL_OUTPUT_SAFETY_PROMPT
  ].filter(Boolean).join("\n\n");
}
