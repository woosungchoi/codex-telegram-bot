# Optional Naver Blog drafts

Set `NAVER_BLOG_ID` to enable the Telegram integration for the configured operator’s private chat. Leave it blank to keep the default Telegram behavior.

- Set `NAVER_BLOG_PROFILE` to the directory of an existing, logged-in Chrome profile that contains `DevToolsActivePort`. Use local Chrome debugging and keep the browser running.
- Set `NAVER_DRAFT_PYTHON` to a Python 3.11+ interpreter with the Python Playwright package installed. The worker connects to Chrome rather than launching a new profile.
- `/blogdraft preview` checks the input without opening Naver. `/blogdraft` takes a Markdown post after the command or in its reply. A prepared Markdown file or `서식: v1` post can also receive an `임시저장해` reply.
- `/entertainment`, `/food`, and `/fashion` request research and drafting through Codex. They use DataLab, related searches, and Creator Advisor as distinct research signals. The entertainment workflow can use the locally installed `entertainment-trend-research` skill. These signals do not independently verify article claims.
- The worker saves drafts using the signed-in browser and returns a draft number after verification. Publishing remains a manual action.

## Common Python worker

Run `python3 src/entertainment/save_manuscript.py` with a single JSON object on standard input. For a new draft, provide `title`, `markup`, and optional photos and metadata. Use a separate `BLOGDRAFTPHOTOANCHOR:N` paragraph for each attachment. Photo requirements associate a minimum count with a kind and require the reviewed file digest, source URL, and observed scene. Provide those fields only after reviewing the image.

For an existing draft, specify `draft_id`, the exact `title`, and `edits`. Paragraph entries contain `before` and `after`. Credit updates additionally identify the original `url` and may include `replace_url`. Photo replacements use the existing filename as `before` and the replacement object as `photo`. Set `preview: true` to verify the target and requested changes without saving. If a write response is lost, the worker checks the exact remote draft before marking the edit complete.

Run the worker regressions with `python3 -m unittest discover -s test -p "naver*test.py"` after installing Python Playwright. The tests use fixtures and do not require a Naver login.
