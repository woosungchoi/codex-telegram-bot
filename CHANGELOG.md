# Changelog

Released versions are listed below, newest first.

## Unreleased

- Add an opt-in Naver Blog draft workflow with photo requirements and partial draft updates.

## 1.4.10 - 2026-12-17

### Standalone Codex updates

- Install the complete Linux package so code mode, the exec server, search tools and bundled resources remain available after an update.
- Run a local calculation and a search before and after switching releases. Check package integrity, matching CLI and SDK versions and the running App Server executable. A failed check after switching triggers rollback.
- **Operator action for paired updates** — [migrate the trust file](docs/codex-update.md#migrating-existing-approvals) to the reviewed full package and matching SDK. Older single-executable approvals no longer enable updates. Existing installations keep running.

## 1.4.9 - 2026-12-17

### GPT-6.3 Astra and Telegram replies

- Select `gpt-6.3-astra` even when the local model cache is missing. A saved `ultrafast` speed tier resolves to `fast` for Astra 6.3 without rewriting chat preferences.
- Use `/reasoning_persistent` or `/reasoning persistent` when the selected model advertises this effort. Use `/reasoning_default` to reset. Persistent reasoning can take longer and consume more quota.
- Shorter Telegram prompts in English, Korean, Russian and Traditional Chinese prioritize explicit output formats. Longer interactive tasks request meaningful progress roughly once a minute when agent updates and streaming are enabled.
- Scheduled tasks and dispatched forum jobs receive separate instructions to honor quiet conditions and skip conversational updates.

### Upgrades and compatibility

- Existing model and reasoning defaults are preserved. To opt in, set `CODEX_MODEL=gpt-6.3-astra` with an effort supported by your account, then restart the bot when idle.
- This release includes the standalone updater compatibility fix from #163 and updates the paired Codex CLI and SDK to 0.178.0.

## 1.4.8 - 2026-11-08

### Reliability and runtime security

- Apply the configured MCP OAuth credential store before starting Codex app-server,
  so headless hosts use the intended credential backend during initialization.
- Show Fast service-tier selection in the task dashboard.
- Require patched Node.js releases: 22.23.4+, 24.22.1+, or 26.12.1+ within their
  supported major versions, and align CI with these runtime floors.

### Dependency maintenance

- Include the merged Codex CLI/SDK 0.167.0 update and dependency refreshes.
- Derive required auto-merge Node checks from the trusted CI matrix, preventing
  stale check names from blocking otherwise eligible dependency updates.
- Continue to require successful security, coverage and artifact-transport checks
  on the current PR head before automatic dependency merges.

### Upgrade notes

- Upgrade Node.js to a supported patched version before installing this release.
- Preserve existing sessions, quarantine data and maintenance receipts. Public
  package updates do not automatically update a separately managed private host.

## 1.4.7 - 2026-10-25

### Telegram code blocks

- Add numbered clipboard buttons for complete code blocks of up to 256 Unicode
  characters, with English, Korean, Russian and Traditional Chinese labels.
- Preserve code whitespace and quotes without copying the fence or language
  label. Oversized, nested and incomplete blocks are never truncated into
  executable fragments; split replies attach buttons only to the final message.
- Carry programming-language metadata in HTML fallback for native code display
  instead of inserting the language name into the code body. Client support
  determines available syntax highlighting.

### Connection reliability

- Allow bounded session initialization and restore delays, support cancellation
  during startup, and add timing diagnostics without replaying uncertain input.
- Wait for authenticated worker readiness before submitting sidecar turns and
  tolerate slow recovery before admitting new work.

### Security and operator controls

- Recheck persisted request provenance and session ownership during execution,
  recovery, queue control and result delivery; bind forum access to chat/topic pairs.
- Enforce per-turn attachment access and aggregate upload quotas, authenticated
  cleanup/restore receipts, bounded state reads and operator-only shared mutations.
- Strengthen independent update approval, staged-tree integrity and release-tag
  provenance checks before executing or publishing repository content.

### Upgrade notes

- Review [operator migration](docs/security-cloud-17-20261023.md#operator-migration)
  and [security boundaries](docs/security-boundaries.md) before upgrading from 1.4.6.
  Configure operator roles and trusted maintenance control storage explicitly.
- Preserve sessions, quarantine data and maintenance receipts. Incomplete legacy
  authorization records remain blocked until an administrator reviews them.
- Copy buttons apply to new final answers; existing Telegram messages are unchanged.

### Repository maintenance

- Include the approved Codex CLI/SDK 0.164.0 update and dependency refreshes.
- Publish and merge independently approved dependency updates after exact-head
  CI validation, while keeping approval separate from CI success.

## 1.4.6 - 2026-10-15

### Paired Codex updates

- Update Codex CLI and SDK together through the bot update panel, including
  SDK-only version drift. This release uses Codex CLI and SDK 0.162.1.
- Require independently approved SDK version and integrity metadata alongside
  trusted CLI artifacts. Stage dependencies in isolation, run full verification,
  and reject unrelated dependency changes before activation.
- Wait for active jobs and final deliveries before activation; verify bot and
  worker readiness, roll back both components on failure, and recover interrupted
  swaps after restart. Remove unused staging artifacts after failed validation.

### Cleanup and connection reliability

- Add opt-in conversation database Cleanup with account-scoped exact-ID deletion,
  quarantine retention, protected-thread checks and durable compaction retries.
- Preserve active, pinned, linked and restored conversations; defer database
  compaction when locks or available disk space prevent safe completion.
- Log Telegram polling errors, slow requests, recovery and delayed message receipt
  with redacted diagnostics and polling health counters. Abort stalled receive
  requests after 75 seconds and retry without losing offsets or active jobs.

### Upgrade notes

- Paired updates require SDK trust metadata in `CODEX_UPDATE_TRUST_FILE`; missing
  metadata fails closed. External CLI installers do not update the bot SDK.
- Database Cleanup remains opt-in with `CLEANUP_DATABASE_ENABLED`. Review
  [database Cleanup](docs/cleanup-database.md) before enabling it.
- See [Telegram polling recovery](docs/telegram-polling.md) for diagnostics and
  recovery limits.

### Repository maintenance

- Refresh dependency and GitHub Actions versions; validate automated dependency
  merges against the exact pull-request head and retire stale merge automation.

## 1.4.5 - 2026-10-08

### Security hardening

- Fix seven follow-up security findings affecting child-process credentials,
  full-state backup authorization, cleanup and handoff paths, and update automation.
- Apply one positive environment allowlist to SDK, direct app-server, managed
  accounts and workers. Reject unauthorized full-backup creation and delivery,
  including stale or forged tool callbacks.
- Anchor Linux cleanup operations to no-follow directory descriptors and planned
  file identities. Store handoffs exclusively in private configured storage with
  non-overwriting 0600 file creation.
- Replace the remote CLI shell installer with independently approved version,
  platform and SHA-256 artifact verification plus bounded safe archive extraction.
- Separate PR review and dependency execution from trusted CI publication jobs;
  pin Actions and validate bounded data before publishing comments or update PRs.

### Upgrade notes

- Bot CLI updates now require `CODEX_UPDATE_TRUST_FILE` with independently reviewed
  artifact metadata. Without it, updates fail closed; the installed CLI still runs.
- Regenerate old cleanup previews without file identities. Cleanup mutations need
  Linux procfs; cross-filesystem quarantine moves fail closed.
- Handoffs now use only `CODEX_HANDOFF_DIR`, never repository-relative `docs` paths.
  Environment filtering does not provide same-UID filesystem isolation.
- See [security boundaries](docs/security-boundaries.md) for setup, limits and tests.
  This release does not imply a new scanner run.

## 1.4.4 - 2026-10-08

### Security hardening

- Remove credentialed AI diagnosis of untrusted CI logs; retain deterministic
  diagnostics and redacted artifacts.
- Authenticate worker RPC, scope question capabilities to a job, bound frames and
  connections, and fail closed on unsupported same-user sandbox isolation.
- Enforce direct-transport network, search, write-root and Git-workspace controls.
- Serialize recovery snapshot updates and prevent completed turns from returning.
- Stream and limit uploads, reject symlink escapes, send validated photo bytes,
  and bound concurrent side replies.
- Restrict full backups to private chats and explicit `BACKUP_ADMIN_USER_IDS`.
- Upgrade notes: drain jobs and deliveries, then restart both bot and worker.
  Sandboxed operators must use inline execution with the sidecar stopped;
  do not enable full access merely to bypass the new refusal. Attachment path
  checks currently require Linux `/proc/self/fd` and fail closed elsewhere.
  See [security hardening](docs/security-hardening-20261008.md).

## 1.4.3 - 2026-10-06

### Unified task dashboard

- Start each task with one pinned dashboard containing receipt, file and result
  buttons. Keep detail previews in the same card, with bounded output and a Back
  button; fall back to an ordinary card if pinning is unavailable.
- Remove the whole card and its buttons only after confirmed final-answer
  delivery. Preserve uncertain or failed delivery, retry failed deletion across
  restarts, and prevent stale callbacks from recreating completed cards.
- Show native plan, aggregate diff and token snapshots. Execution completion,
  input receipt and Telegram delivery remain separate states.

### Input confirmation and safe inspection

- Reflect durable worker input acknowledgements automatically. Distinguish
  unchecked and pending input from genuinely uncertain delivery; temporary
  lookup failures cannot erase a confirmed receipt.
- Add owner-bound `/progress` and `/recovery` inspection in the current
  chat/topic, plus changed-file, bounded diff and verified result views.
- Persist native client IDs before app-server submission and acknowledgements
  afterwards. Recover only already completed matching inputs from read-only
  history; uncertain input is never automatically resubmitted.
- Preserve distinct completed, failed and interrupted outcomes, with English,
  Korean, Russian and Traditional Chinese UI text. See
  [Task dashboard and input receipts](docs/task-dashboard.md).

### Dependencies and upgrade

- Update the Codex CLI and SDK packages to `0.160.1`.
- Restart both the bot and worker after upgrading, once active tasks and pending
  final deliveries finish, so the new receipt/inspection protocol is available.
- Transports without native receipt support can remain unchecked until a
  completed result is available. Telegram API acceptance is not a human read receipt.

## 1.4.2 - 2026-10-06

### Worker terminal delivery and recovery

- Publish terminal status, completion time, final event and cursor together in
  the job snapshot before exposing completion to delivery consumers. This fixes
  the terminal-delivery receipt race addressed by
  [PR #106](https://github.com/woosungchoi/codex-telegram-bot/pull/106).
- Replay a terminal event from the committed snapshot when its log append was
  interrupted, including a final JSON record without a newline. Preserve event
  ordering, pagination and archive replay without duplicating the final event.
- Keep raw Codex turn completion from prematurely finishing a worker job. Late
  heartbeat/control callbacks cannot reopen a completed job or move its cursor.
- Preserve failure evidence during failed admission and orphan recovery. Retain
  the existing one-worker-per-state-directory and no-power-loss-durability limits.

### Telegram steering and decisions

- Default new or unset queue modes to `steer`; enable `CODEX_STEERING` by default.
  Existing saved modes and explicit `CODEX_STEERING=false` remain respected.
- Add `/steer`, `/queue_mode_steer` and a queue-mode button. Safe mode retains an
  explicit **Apply to current task** action. Restore live replies/activity updates
  with app-server steering, without duplicate streamed text or final delivery.
- Preserve durable steering receipts, requester/chat/topic validation, duplicate
  protection and explicit holds for uncertain delivery across restarts.
- Add optional sequential Telegram decision buttons, typed answers and cancellation.
  The per-job MCP tool waits for required answers; independent chats remain concurrent.
  Frontend reconnects retain waiting questions. Interrupted worker decisions require
  explicit recovery and are never silently replayed. See
  [Telegram questions](docs/telegram-questions.md).

### Operational status

- Add opt-in `/ops` snapshots with configurable service metrics, localized labels
  and timestamps, freshness warnings and bounded read-only JSON input. No shell
  execution or provider credentials are required by this command. See
  [Operational status](docs/operational-status.md).

### Upgrade and validation

- Drain active jobs and final-message delivery before restarting the worker, then
  restart both worker and bot to load steering and terminal-state fixes. A package
  version bump alone does not update an already-running process.
- Add regression coverage for terminal publication, interrupted writes, archives,
  late callbacks, steering and decision recovery, and operational status inputs.
  Verify each distribution against its own pinned dependencies and CI gates.

## 1.4.1 - 2026-10-04

### Worker transport and concurrent admission

- Preserve Korean, emoji and other multibyte UTF-8 text when RPC data arrives
  across byte boundaries; reject incomplete frames on disconnect.
- Serialize admission through durable reservation and controller registration.
  Matching job-ID retries return the existing status without executing twice;
  different chats continue to execute concurrently.
- Keep live chat reservations even if the disk index changes. Roll back failed
  admissions; if rollback fails, pause new admission until healthy recovery.

### Event log and storage recovery

- Derive event sequences from the committed, newline-terminated JSONL prefix,
  reconciling stale state and cursors without reusing sequence numbers.
- Preserve incomplete trailing writes in private quarantine before trimming.
  Reject duplicate/decreasing sequences and logs behind persisted cursors.
- Surface `EVENT_COMMITTED` with the committed sequence when appending succeeds
  but saving job state fails. Callers must not blindly repeat that event body.
- Distinguish missing files, corrupt JSON/container structures, and permission
  or I/O errors. Rebuild missing/corrupt active indexes only after validating
  job records, preserving originals and propagating quarantine failures.
- Recover interrupted reservations at startup without re-executing orphaned work.

### Dependency pull-request merge security

- Verify updater author IDs/types and repository identity; reject spoofed branch
  names and external forks. Preserve supported owner-PAT and Actions identities.
- Inspect files at immutable commits as data; execute only trusted workflow code.
  Permit dependency-version changes or Dependabot action-reference changes,
  while routing script, permission and unrelated changes to manual review.
- Require successful CI for the exact head commit, recheck head/base SHAs before
  merging, and use `--match-head-commit` without an administrator bypass.

### Upgrade and verification notes

- Add regression coverage for UTF-8 splits, concurrent starts and retries,
  interrupted append/state saves, partial records, I/O failures, quarantine
  failures and malicious or changed dependency PRs.
- Stop accepting new work and drain running jobs plus final delivery before
  restarting the worker. Historical invalid logs require explicit recovery;
  preserve originals rather than discarding or replaying ambiguous records.
- Recovery assumes one worker per state directory. File writes are not fsynced,
  so this release does not promise OS/power-loss durability. Arbitrary event
  bodies have no deduplication key. See [Worker integrity](docs/worker-integrity.md).

### Distribution

- Update the public Codex SDK/CLI dependencies from `0.159.3` to `0.160.0`.
- Keep released changelog entries newest first with no empty unreleased heading.
- Includes [PR #99](https://github.com/woosungchoi/codex-telegram-bot/pull/99).

## 1.4.0 - 2026-10-02

### Session cleanup and disk reclamation

- Make the three Cleanup options follow distinct file operations. **Quarantine
  only** moves eligible session logs into the quarantine directory and retains
  their contents. **Permanently delete only** unlinks files that have already
  completed their quarantine period. **Both** quarantines new candidates and
  deletes only previously expired quarantine files.
- Remove backup copies from permanent deletion. Newly deleted session contents
  are no longer duplicated in `delete-backup` directories, so deleting expired
  files can reclaim their storage. Keep only small plans, results and operation
  receipts, with irreversible deletion explicitly recorded in the manifest.
- Preserve the existing retention policy: sessions become quarantine candidates
  after their configured retention period, and newly quarantined files must
  complete their own quarantine period before deletion. The default 14-day
  session retention and 7-day quarantine period are unchanged.

### Execution safety and restore behavior

- Recheck protected thread IDs and the current quarantine timestamp immediately
  before deletion. Skip files that are still protected, were quarantined too
  recently, have an invalid timestamp, or fall exactly on the retention cutoff.
  Execution uses current metadata instead of trusting a previously approved plan.
- Refuse deletion outside the configured quarantine directory or through linked
  paths; require a regular file with a matching real path. Require regular
  quarantine metadata files, and reject unsupported action names before creating
  operation artifacts.
- Keep missing-file handling idempotent: files already removed after planning
  are skipped instead of producing an `ENOENT` failure.
- Return a restore-script path only when an operation actually quarantined files.
  New permanent deletions cannot be restored. Generated restore scripts skip
  irreversible deletion records while retaining support for quarantine moves
  and historical deletion records that already have backups. Existing historical
  backups are not automatically purged by this release.
- Show the no-backup/no-restore notice in English, Korean, Traditional Chinese
  and Russian when permanent deletion occurs. Document all three options and
  their retention and restoration rules in both English and Korean READMEs.

### Security and dependencies

- Pin transitive `basic-ftp` to patched version `6.2.1` through an npm override,
  resolving [GHSA-c475-qrg2-pj4r](https://github.com/advisories/GHSA-c475-qrg2-pj4r)
  in the `proxy-agent → pac-proxy-agent → get-uri` dependency chain. Preserve the
  security audit gate and the existing proxy stack; this fix does not downgrade
  `proxy-agent` or suppress vulnerability reports. See
  [PR #95](https://github.com/woosungchoi/codex-telegram-bot/pull/95).
- Refresh the public Codex SDK and CLI packages from `0.159.0` in 1.3.9 to
  `0.159.3`. Preserve the existing application settings and persisted state.

### Verification and upgrade notes

- Add regression coverage for all three options, absence of payload backups,
  recently quarantined and protected files, changed timestamps, exact retention
  boundaries, linked paths, invalid actions, and mixed legacy/new restore records.
- Verify the full suite (860 passed, one skipped), syntax, lint, formatting,
  types, architecture and UI localization. Verify zero reported npm
  vulnerabilities and FTP compatibility through the existing `get-uri` stack.
- No state migration or new Cleanup setting is required. Review the permanent
  deletion choice with the understanding that new deletions are irreversible.

## 1.3.9 - 2026-09-30

- Refresh public Codex SDK/CLI packages and npm dependencies.
- Skip cleanup candidates that are already missing when execution begins, rather
  than reporting an `ENOENT` error for files removed after planning.
- Refresh patched `brace-expansion` and `ip-address` dependencies so security
  audits pass without weakening the audit gate.
- Delete the menu message when its Close button is pressed, without leaving a
  "menu closed" confirmation in the conversation.
- Edit the original Codex update panel with the final result after service
  verification, preserving its bot/chat/topic/message identity across restarts.
  Do not create a separate completion message or leave the launch status behind.
- Wait for the worker's status handshake after restart before restarting the
  bot or declaring activation failed. Retry transient socket startup errors
  within a bounded readiness window; retain failure handling for genuine errors.
- Add a Codex Update button below report/backup in Tools → Codex Maintenance.
  Linux standalone updates use the official installer in isolated staging,
  wait for all jobs and final responses, preserve queued requests and user
  settings, and verify required services after activation. Detached user systemd
  jobs persist results, restore interrupted/failed selections, and notify the
  exact originating bot/chat/topic. Update administrators, expiring previews,
  and host/install locks prevent unauthorized or duplicate activation.

## 1.3.8 - 2026-09-28

- Ignore Codex's nonfatal unsupported-configuration notices in live progress
  while continuing to show real task errors.
- Keep chats moving after an uncertain Telegram final-reply timeout, without
  re-running an already completed Codex turn.
- Allow guarded removal of the bot's default account and show the authenticated
  account in the usage panel.
- Refresh Codex and npm dependencies, and stabilize CI and worker heartbeat
  checks on the current Ubuntu image.

## 1.3.7 - 2026-09-16

- Add Russian and complete all 1,255 translation keys in English, Korean,
  Traditional Chinese and Russian, including settings, account and usage menus,
  skills, diagnostics, progress, time zones and default response instructions.
- Move fixed Telegram UI text into shared locale catalogs. Resolve the current
  language when rendering and preserve command syntax, callback data, model IDs,
  external messages and user content.
- Localize application validation errors at the UI boundary while retaining
  English diagnostic messages and optional locale metadata through worker
  requests, persisted events and recovery replay.
- Add a UI localization source check to verification, document the translation
  policy, and cover all supported languages, live language changes, escaping,
  callback behavior and worker error replay with regression tests.
- Update public tooling to TypeScript 7 and retain the TypeScript 6 compiler API
  for source checks. Make compiler selection explicit, preserve the existing
  strictness policy, and update Node.js types and markdown-it in
  [PR #73](https://github.com/woosungchoi/codex-telegram-bot/pull/73).

Thank you to **9Lucky9** for the Russian locale contribution in
[PR #76](https://github.com/woosungchoi/codex-telegram-bot/pull/76).

## 1.3.6 - 2026-09-14

- Update account status, selection, rotation and input/confirmation menus in the
  existing Telegram message. Keep Reset credit lists, pages and results in the
  same panel, with correct prompt bindings after unchanged edits or edit fallback.
- Update individual queue controls and cleanup previews in place instead of
  appending a new message after each button press.
- Show expired or unauthorized callback notices without overwriting the current
  menu. Serialize confirmation validation so repeated clicks cannot replace a
  completed result or redeem another Reset credit.
- Keep workspace error notices in the current panel and preserve valid retry
  buttons, including private-chat topic setup guidance.
- Add regression coverage for message identity, prompt bindings, stale callbacks,
  duplicate confirmations, queue controls, cleanup previews and topic setup.
- Update the GitHub Actions coverage artifact uploader to version 7.

## 1.3.5 - 2026-09-13

- Add emoji labels throughout Telegram command descriptions and control panels,
  including nested Settings and Tools menus. Add Previous navigation to usage,
  account, workspace and tool results while preserving the entry menu and scope.
- Split workspace feature controllers, share menu navigation rules, and validate
  account, workspace and forum translations in the locale catalogs.
- Add real route/execution integration tests, selective type checks, architecture
  boundaries, source formatting and CI coverage artifacts. Add a read-only
  repository difference checker with reviewed file fingerprints.
- Version and validate persisted state on load and before atomic saves; keep
  workspace/forum reads lightweight and expire only stale interactive UI flows.
- Start saved queues when Telegram identity is ready, without waiting for the
  long-polling loop to finish. Cancel pending startup on shutdown or launch failure.
- Index worker event logs with bounded sparse byte offsets so repeated polling
  reads new data. Preserve replay, truncation/replacement handling, and incomplete
  trailing records; reject malformed completed records.
- Coalesce ordinary streaming cursor and recovery-snapshot writes while retaining
  immediate queue, account/reset, error and final-delivery checkpoints. Repair
  running-worker recovery snapshots displaced by failed duplicate turns.
- Cache usage and session reads briefly, deduplicate concurrent requests, and cache
  session titles by file identity. Isolate account/authentication keys; explicit
  Refresh and session resume read current data, and account/reset changes invalidate
  usage results.
- Archive completed, confirmed-delivered worker logs after 30 days by default.
  Protect active/recoverable jobs and uncertain deliveries, verify gzip contents
  before removing originals, and retain archive replay. Old logs without delivery
  proof remain protected; archives and job metadata are not automatically deleted.
- Add `CODEX_WORKER_LOG_RETENTION_DAYS` (`0` disables automatic archival),
  `npm run worker:logs -- --dry-run` / `--apply`, and a reproducible synthetic
  benchmark with `npm run benchmark:runtime`.

See [maintenance checks](docs/maintainability.md) and
[runtime performance and log retention](docs/runtime-optimization.md) for the
validation commands, cache/checkpoint behavior and upgrade notes. Update both
bot and worker, letting active jobs finish before restarting the worker; back up
its whole state directory, including jobs and archives.

Thank you to **artickc** and the contributors to
[Grok Telegram Bot](https://github.com/artickc/grok-telegram-bot) for the account,
workspace and project-topic workflow ideas that this release continues to refine.

## 1.3.4 - 2026-09-13

- Add Projects, Sessions, Scheduled tasks, Task dashboard and MCP servers to
  `/menu`, with scoped input steps, cancellation, expiry and Close buttons.
- Save and browse project presets with account/model options. Preview, resume
  and watch account-scoped Codex sessions without starting a model turn to view them.
- Default `/sessions` to the current project, with an All history toggle,
  useful request titles, dates and short IDs. Preserve search and navigation;
  keep the stored sessions and names intact.
- Schedule prompts once, daily, weekly, monthly or at intervals with timezone
  handling, explicit action confirmations, persistent queues and run history.
- Add a live task dashboard and administrator MCP connection checks and toggles.
- Add `/forum_setup`, `/topics` and `/dispatch` for project topics in forum groups
  and private chats. Keep each topic's folder, account, session and queue separate;
  return completion status to the requesting bot and chat/topic.
- Support private-chat Threaded Mode with fresh capability checks, setup guidance
  for the BotFather mini app, and pause/resume controls for topic work.
- Ignore Telegram service notifications that previously produced false
  `Unauthorized.` replies; localize real access-denied messages and preserve
  user, chat and topic allowlists.
- Expand regression coverage for menus, schedules, authorization, topic isolation,
  session labels and recovery. Keep the existing public dependencies and CI configuration.

Thank you to **artickc** and the contributors to
[Grok Telegram Bot](https://github.com/artickc/grok-telegram-bot) for the project,
session, scheduling, dashboard, MCP and forum workflow ideas. This release adapts
them to Codex's App Server, account isolation and persistent execution architecture.
See [workspace menus](docs/workspace-menus.md) and [project topics](docs/forum-topics.md).

## 1.3.3 - 2026-09-12

- Add **Use Reset credit** to Accounts and Usage, with account selection,
  paged credit buttons, expiry details, and explicit automatic selection when
  the service returns only a count or capped details.
- Confirm the account and credit before redeeming through the Codex App Server.
  Show distinct results and re-read actual usage after a completed request.
- Persist each redemption's account, credit, and idempotency key before sending
  it. Recheck uncertain requests with the same key across navigation or restart;
  prevent duplicate clicks and concurrent redemption for the same account.
- Preserve private-chat administrator checks, account leases, task selection,
  and threads. Expire unused confirmations and provide Cancel and Close.
- Add redemption, retry, restart, authorization, concurrency, and persistence
  regression coverage. Verification does not spend real Reset credits.

## 1.3.2 - 2026-09-12

- Fix `/reauth` and account commands throwing a Telegraf callback-query error
  when invoked as ordinary messages.
- Add interactive account registration, naming, and confirmed removal, with
  cancellation, expiry, and recovery of pending menu steps after a restart.
- Add account management, registration, and usage shortcuts to `/menu`, plus
  Close buttons across account menus.
- Add `/usage` and a live usage panel with used/remaining quota, reset times,
  separate model pools such as Spark, and available Reset credits with expiry
  details. Queries use the account API without starting a model turn.
- Add account-name buttons to inspect another account's usage and Reset credits
  while preserving task selection and threads. Refresh stays on the viewed
  account, and deleted or unavailable accounts retain navigation.
- Preserve private-chat administrator access, account leases, HTML escaping,
  and navigation through errors. Expand command, menu, and quota regression tests.

## 1.3.1 - 2026-09-12

- Include automatic context-compaction notices in temporary progress cleanup.
- Persist progress message IDs per logical turn and restore them after bot or
  worker restarts, including completed-result replay and session-log backfill.
- Keep failed deletions for retry during recovery; preserve per-chat deletion
  policies and isolate cleanup from other turns, topics, and final answers.

## 1.3.0 - 2026-09-12

This release adds chat sign-in, isolated accounts, bounded automatic account
rotation, and more reliable Telegram delivery. Changes were cherry-picked into
the public branch while preserving its dependency and CI configuration.

The account features were inspired by
[Grok Telegram Bot](https://github.com/artickc/grok-telegram-bot) by **artickc**.
We were impressed by its chat sign-in, multiple-account management, and
auto-rotate design, and adapted these ideas for Codex. Thank you!

### Chat sign-in and account management

- Add `/reauth [name]` using Codex's official ChatGPT device-code login.
  Complete authentication in the browser; the protected one-time-code message
  is removed after completion, cancellation, or expiry.
- Add `/accounts` with account selection, custom names, status and quota checks,
  removal confirmation, and an automatic-rotation toggle. Management is limited
  to account administrators in private chats.
- Give saved accounts separate credential files, sessions, databases, model
  caches, and SDK clients under private account homes. Keep the host's existing
  login available as `default`; share installed tools and user instructions.
- Add `CODEX_ACCOUNTS_DIR` and `CODEX_ACCOUNT_ADMIN_USER_IDS`. With a single
  allowlisted user, that user is the default account administrator.

### Bounded account rotation and recovery

- Offer automatic rotation after a confirmed terminal account quota or
  authentication failure. It is disabled by default and can be enabled with
  `/accounts rotate on`.
- Wait for the CLI's retries and process exit before trying each eligible
  account once. Cancellation, generic network/throttling failures, and turns
  with prior output or tool activity do not trigger automatic replay.
- Start a new thread when changing accounts and provide the original input
  plus bounded conversation context. Preserve account identity and attempt
  history through worker and inline execution, restart recovery, and replay of
  completed responses awaiting Telegram delivery.
- Advertise worker capability `accounts-v1` and reject managed-account jobs
  sent to older workers. Prevent deletion while an account is in use.
- Fix App Server stream hangs after unexpected exits and early completion
  notifications, and preserve terminal error details needed for rotation.

### Telegram delivery and links

- Bind background completion notifications to the requesting bot and exact
  chat/topic, with identity checks and persistent delivery receipts.
- Preserve local file destinations as readable code-formatted paths in
  Telegram answers. Keep HTTP(S) links clickable and retain safe formatting
  fallbacks without inventing public URLs for private files.

### Release verification

- Validate the installed default CLI and the currently configured
  `CODEX_REAL_PATH` CLI separately, comparing each wrapper invocation with the
  executable actually selected instead of assuming they have the same version.
- Cover explicit override precedence, paths with spaces, argument forwarding,
  unset/empty overrides, `PATH` fallback, and invalid-path failures with isolated
  fixtures. Keep production environment variables and installed versions intact.
- Document how to verify an already-installed current or newer Codex CLI without
  adding a network-dependent latest-version installation to the test suite.
- Update package and lockfile metadata and the version regression assertion to
  `1.3.0`. Keep the installed dependency set and runtime configuration intact.
- Account setup, operational limits, and validation coverage are documented in
  [the account guide](docs/accounts.md). Additional live account authentication
  requires the user's browser sign-in.

## 1.2.12 - 2026-09-09

This release collects 19 public commits since `v1.2.11`, focused on reliable
Telegram networking, interrupted-worker recovery, bounded session-log reads,
and clearer CI diagnostics.

### Telegram proxy support and credential protection

- Honor `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY` for Telegram API calls,
  including long polling and uploads, remote URL attachments, and downloaded
  Telegram images and PDFs. This resolves [#59](https://github.com/woosungchoi/codex-telegram-bot/issues/59)
  through [#60](https://github.com/woosungchoi/codex-telegram-bot/pull/60).
- Share the same proxy-aware agent between Telegraf API requests, remote
  attachments, and file downloads so the three network paths use consistent
  routing instead of mixing proxied and direct connections.
- Respect non-empty lowercase proxy variables before uppercase equivalents,
  with `ALL_PROXY` / `all_proxy` as the protocol-specific fallback.
- Support authenticated proxy URLs and `NO_PROXY` host, port, domain-suffix,
  and wildcard bypass rules. Preserve direct connections when no proxy is
  configured or a URL matches an explicit bypass.
- Report proxy connection failures without silently retrying through a direct
  connection, and preserve TLS certificate validation for HTTPS proxies.
- Redact URL-embedded usernames and passwords from Telegram error summaries
  and runtime diagnostics while retaining the existing bot-token redaction.
- Document proxy setup, credential handling, lowercase precedence, bypasses,
  and the need to set `HTTPS_PROXY` for Telegram in both English and Korean.
  Add commented proxy examples to `.env.example`.

### Worker restart recovery and connection resilience

- Retry transient worker event-polling failures, including connection resets,
  refused or missing sockets, broken pipes, and timeouts, instead of failing an
  otherwise running Codex turn on the first transport interruption.
- Preserve the event cursor while polling reconnects and reset the consecutive
  failure counter after a successful read. Log the first and every tenth
  polling failure to keep prolonged outage diagnostics useful without logging
  every retry.
- Persist an explicit `worker_restart` failure reason and completion timestamp
  when reconciling jobs orphaned by a worker restart, and include that reason
  in the terminal event used by the bot.
- Continue eligible turns in the same Codex thread after a worker restart,
  using a recovery prompt that identifies the worker service and asks Codex
  to inspect completed work before continuing rather than blindly replaying
  unfinished tool calls.
- Bound restart-continuation attempts through the existing
  `BOT_RECOVERY_SUSPEND_AFTER` setting. Respect disabled recovery, explicit
  cancellation, and the configured attempt limit.
- Re-arm persisted snapshots of restart-failed worker jobs during startup
  recovery, clearing the obsolete job identifier and event cursor while
  recording a dedicated recovery event.
- Keep context-pressure lookup failures from preventing an otherwise valid
  worker job from starting; emit a warning and continue execution.
- Handle disconnected worker clients without crashing the server on expected
  `ECONNRESET` or `EPIPE` socket errors, and avoid writing RPC responses to
  sockets that are already destroyed or no longer writable.

### Codex streaming and model selection

- Treat recognized Codex `Reconnecting...` stream-disconnection notices as
  intermediate reconnect events, allowing the SDK stream to recover and
  deliver its final answer. Genuine terminal stream errors still fail.
- Honor the model catalog's explicit picker visibility: show `visibility=list`
  entries and exclude hidden entries even when they are API-supported.
- Retain the compatibility fallback for catalogs that omit visibility, while
  preserving priority ordering, deduplication, and supported reasoning-effort
  validation.
- Add picker regression coverage for visible Astra entries and hidden reserve,
  automatic-review, and API-only entries, without hardcoding a new model as
  the installation default.

### Large-session handling and image-output guidance

- Read token-usage records backward from the session log in 64 KiB chunks,
  stopping at the latest valid record instead of loading and splitting the
  entire session file in memory.
- Skip oversized session records while scanning, with a 1 MiB record
  accumulation threshold. Large inline image records no longer require an
  equally large in-memory JSON parse to obtain usage information.
- Close session file handles reliably and continue tolerating malformed or
  incomplete JSONL records during status collection.
- Append image tool-output safety guidance to built-in and custom persona
  prompts: save image files and return paths, dimensions, byte size, and
  SHA-256 metadata rather than raw image bytes, data URLs, or base64 dumps.
- Ask the agent to inspect at most one small thumbnail per tool result, capped
  at 512 px on the longest edge and 256 KB, and to checkpoint after ten image
  inspections in a thread. These are prompt instructions, not a new image
  resizing engine or a hard runtime inspection counter.
- Add English, Korean, and Traditional Chinese guidance for Codex `Bad Request`
  failures, including checking completed work and continuing in `/new` after
  image-heavy turns. Preserve the original error text for diagnosis.

### CI audit reliability and actionable diagnostics

- Separate deterministic verification from registry-dependent security checks:
  `npm run verify` runs syntax, locale, lint, formatting, and tests; a dedicated
  `Security audit` job runs `npm run audit:ci` on Node 24 with npm `11.17.0`.
- Retry audit infrastructure failures up to three times with a ten-second
  delay, including registry timeouts, HTTP 429 responses, and server errors.
  Actual vulnerability reports fail immediately rather than being retried or
  treated as infrastructure outages.
- Validate the local dependency tree with `npm ls --all --json` before treating
  a registry `Invalid package tree` response as transient. A genuinely invalid
  local tree remains a failure.
- After exhausted infrastructure-only retries, emit an explicit audit-
  unavailable warning. This existing CI policy is a soft failure, not proof of
  a clean security scan; release verification separately runs a live audit.
- Classify CI failures from concrete error signatures instead of merely seeing
  successful command names such as `npm ci`, `eslint`, `prettier`, or
  `node --test` in the logs.
- Distinguish real lockfile, assertion, formatting, vulnerability, registry,
  and permission errors, with corresponding troubleshooting commands.
- Explain rejected Codex OAuth tokens as possibly malformed, expired, or
  revoked and recommend rotating or removing the optional secret. Keep
  deterministic CI and authless diagnostics available when AI review or
  diagnosis cannot authenticate.
- Prevent synthetic audit-failure fixtures from emitting misleading GitHub
  workflow warnings during successful test runs.

### Dependencies and regression coverage

- Update `@openai/codex-sdk` and the matching development Codex CLI from
  `0.150.1` to `0.153.4` through the existing dependency update sequence.
- Update Markdown-it from `15.0.0` to `15.0.1` and ESLint from `10.9.0` to
  `10.10.0`, and refresh the corresponding lockfile entries.
- Add direct `proxy-agent` `^8.0.2` and `node-fetch` `^3.3.2` dependencies for
  consistent proxy-aware API, attachment, and download behavior on the
  supported runtime versions.
- Expand deterministic tests for reconnect notices, restart continuation and
  its attempt limit, disconnected clients, bounded session reads, model picker
  visibility, proxy routing and authentication, TLS validation, credential
  redaction, and audit-failure classification.

### Upgrade notes and known limitations

- Keep the declared Node.js runtime floor at 18 and the CI matrix at
  Node 18/20/22/24/26. No state-file migration or new mandatory environment
  variable is introduced by this release.
- Telegraf `4.16.3` multipart uploads can still stall on Node 26, including
  direct connections. Use Node 24 for installations that upload files until
  that upstream compatibility issue is resolved. The affected multipart
  integration test is explicitly skipped on Node 26; other proxy API and
  download tests remain enabled there.
- Proxy configuration in this release applies to the bot's Telegram traffic;
  Codex subprocesses and external tools retain their own networking behavior.
- Existing cleanup modes, retention defaults, authorization controls, and
  Telegram formatting fallbacks are unchanged. Restart the bot after applying
  a package or `.env` update, following the deployment's normal state-backup
  procedure.

### Release verification

- Validate syntax for 219 JavaScript files, all three locale catalogs, ESLint
  with zero warnings, and the package/workflow Prettier checks.
- Pass all 502 tests locally on Node 22 with no failures or skipped tests.
- Complete a live moderate-level npm audit with zero reported vulnerabilities.
- Verify the 155-file package with `npm pack --dry-run --json`, including
  runtime modules, command entrypoints, documentation, assets, and service
  units, with no private `.env`, runtime state, or installed dependencies.

**Full comparison:** [v1.2.11...v1.2.12](https://github.com/woosungchoi/codex-telegram-bot/compare/v1.2.11...v1.2.12)

## 1.2.11 - 2026-08-28

### Scheduled cleanup modes

- Added `CLEANUP_EXECUTION_MODE` with `manual`, `quarantine`, `delete`, and
  `both` values. The default is `manual`, so existing installations continue
  to receive approval plans until an operator deliberately enables automation.
- Connected the daily scheduler to the selected mode. Automatic modes create a
  fresh cleanup inventory at `CLEANUP_NOTIFY_TIME`, apply only the selected
  candidate groups, and persist the normal once-per-day completion marker.
- Kept `/cleanup` and approval-button plans intact for ad hoc review, candidate
  sampling, and operators who prefer an approval-first workflow.
- Added result-only daily reports for automatic runs with action, target,
  quarantined, deleted, skipped, and failed counts plus artifact paths when an
  operation produced a manifest and restore script.
- Report successful zero-candidate runs so operators can distinguish a clean
  day from a scheduler, inventory, or Telegram notification failure.

### Destructive-action safety and recoverability

- Route automatic actions through the same cleanup application path used by
  approved manual plans, avoiding a second or less restrictive deletion path.
- Re-check connected and currently running thread identifiers immediately
  before quarantine; sessions that became protected after planning are
  skipped at execution time.
- Enforce containment under the configured Codex sessions root for quarantine
  and under the quarantine root for permanent deletion.
- Preserve the existing retention and quarantine-age gates. Newly quarantined
  sessions are not folded into the same run's pre-existing permanent-delete
  candidate set.
- Back up every eligible permanent-delete candidate into the private cleanup
  artifact before removal, then finalize the operation manifest and generated
  restore script.
- Record automatic plan, apply, notification-error, and apply-error events.
  Partial failures remain visible in the result report instead of being
  collapsed into a generic success state.

### Runtime settings and Telegram UX

- Added focused Cleanup runtime controls for approval-first, daily quarantine,
  daily delete, daily both, and configured-default behavior.
- Added a one-time danger confirmation before Telegram can persist `delete` or
  `both`. Once enabled, scheduled runs execute without a daily confirmation as
  requested by the selected mode.
- Validate environment and persisted runtime values against the four supported
  modes and reject unknown values with an explicit allowed-value message.
- Display the effective execution mode beside cleanup time and retention data
  in both the Runtime overview and the focused Cleanup panel.
- Added complete English, Korean, and Traditional Chinese labels and warnings,
  plus `.env.example`, English README, and Korean README documentation.

### Dependencies and platform coverage

- Updated `@openai/codex-sdk` and the matching Codex CLI development dependency
  from `0.144.6` to `0.150.1` through the existing automated update workflow.
- Updated Markdown-it from `14.3.0` to `15.0.0`, including its current parser,
  entity, linkification, URL, and Unicode helper dependency line.
- Updated ESLint from `10.7.0` to `10.9.0` and refreshed its configuration
  helper and minimatch dependency line.
- Pinned `brace-expansion` `5.0.9` through npm overrides to retain the patched
  transitive dependency selected by the audit hardening update.
- Expanded CI coverage from Node.js 18/20/22 to Node.js 18/20/22/24/26 while
  retaining Node.js 18 as the declared package runtime floor.

### Compatibility and verification

- Preserved cleanup retention defaults, manual callback payloads, persisted
  chat and runtime state, command behavior, and the existing cleanup artifact
  format.
- Added controller tests for automatic `both`, successful zero-candidate runs,
  mode validation, scheduler dispatch, danger confirmation, and the complete
  runtime-menu mode set.
- Validated syntax, all locale catalogs, ESLint, Prettier, the complete
  deterministic test suite, the moderate-level npm audit, and the publishable
  package file set before tagging the release.

## 1.2.10 - 2026-07-21

### Focused runtime boundaries

- Completed the next decomposition pass without replacing the established
  composition model. `src/runtime.js` remains the explicit application
  composition root, while keyboard construction, panel presentation, settings
  parsing, diagnostics, cleanup, model selection, and recovery behavior now
  live behind focused modules with narrow responsibilities.
- Kept compatibility facades at the existing import paths for keyboards,
  configuration, runtime panels, diagnostics, cleanup, and model selection.
  Existing callers therefore retain the same named exports, callback payloads,
  persisted state formats, and Telegram interaction behavior.
- Split the keyboard layer by purpose into shared helpers, selection flows,
  settings navigation, operational controls, and runtime settings. Stable
  panel keys, dynamic timezone groups, navigation rows, Close controls, and
  standalone Cancel controls are now exercised as an explicit rendering
  matrix rather than depending on one large conditional module.
- Separated standalone model selection from Settings model selection while
  preserving their intentionally different transaction rules: standalone
  selection commits atomically at the end, while Settings continues to apply
  each accepted choice immediately within the control panel.

### Configuration, maintenance, and diagnostics

- Reorganized the single configuration reader into domain readers for
  Telegram, Codex, runtime behavior, recovery, maintenance, and filesystem
  paths. A complete 97-key contract test locks the public result shape,
  defaults, parsing rules, and output types so internal movement cannot
  silently change deployment behavior.
- Split cleanup behavior into inventory, scheduling, and Telegram UI modules.
  The existing audit-only retention policy, fail-closed safety checks, and
  public cleanup controller surface remain unchanged.
- Split runtime diagnostics into focused collectors and a presenter, retaining
  the prior facade exports and localized output. Status collection can now be
  tested independently from Telegram rendering and delivery.

### Recovery and delivery safety

- Moved worker-specific resume, job lookup, final-result delivery, completion,
  and queue draining out of the generic restart controller. The generic
  controller now concentrates on restart orchestration and inline-turn
  recovery, while the worker controller owns the sidecar lifecycle.
- Separated the durable worker-delivery ledger from generic turn and stream
  snapshots. Delivery state transitions and digest checks now have their own
  journal boundary without changing the on-disk record shape used by existing
  installations.
- Added an end-to-end recovery characterization that resumes a running worker
  snapshot, delivers the reconstructed final result, marks the recovered turn
  complete, and drains the next queued turn. Added focused coverage for
  ambiguous Telegram delivery failures and result-digest mismatches so the
  duplicate-prevention policy remains explicit.

### Architecture and compatibility

- Updated `docs/architecture.md` to match the current implementation. It now
  describes `runtime.js` as a dependency-construction and lifecycle-ordering
  boundary rather than the owner of handlers, settings, cleanup, diagnostics,
  or recovery algorithms, and documents the intended inward dependency flow
  between routes, controllers, services, persistence, and Telegram UI.
- Performed a post-extraction complexity review and split the remaining broad
  runtime-settings keyboard and Codex configuration readers where the review
  found independently testable responsibilities. No speculative framework or
  new dependency was introduced.
- Preserved commands, callback data, localized copy, configuration names and
  defaults, queue semantics, recovery snapshots, worker sidecar protocol,
  cleanup safety rules, and saved chat options across the refactor.

### Verification

- Passed syntax checks for 214 JavaScript files, validation for all three
  locale files, ESLint with zero warnings, Prettier checks, 462 deterministic
  tests, and the moderate-level npm audit with zero known vulnerabilities.
- Verified the packaged file set with `npm pack --dry-run`, including the new
  focused modules and corrected architecture document, and reviewed the final
  change graph and complexity report for boundary and test-impact risks.
- Merged the verified implementation into the local main branch, restarted the
  bot from that commit, and confirmed both bot and worker services remain
  active with successful process exit status.

## 1.2.9 - 2026-07-21

### Runtime architecture

- Reduced `src/runtime.js` from 7,512 lines to 1,267 lines while preserving it
  as the explicit composition root for the Telegram bot. Runtime behavior is
  now organized behind focused controllers instead of hundreds of unrelated
  top-level helpers sharing one module.
- Extracted chat option handling, Codex session and turn execution, queue and
  side-turn state, worker delivery, restart recovery, Telegram input and
  response handling, live progress, status diagnostics, model presentation,
  settings callbacks, maintenance, backup, cleanup, and panel rendering into
  independently testable modules.
- Added dedicated execution and route composition modules. Codex execution,
  recovery journaling, worker polling, and turn lifecycle wiring now live in
  one execution boundary, while command, callback, middleware, and ordinary
  message registration live in one routing boundary.
- Kept `src/runtime.js` intentionally declarative after the extraction. It now
  owns process startup, dependency construction, and lifecycle ordering rather
  than duplicating domain behavior in another abstraction layer.

### Cleanup artifact retention audit

- Added an audit-only cleanup artifact retention command that produces a
  canonical, SHA-256-integrity-protected manifest without deleting data,
  enabling an operator to review every candidate, exclusion, and blocking
  finding before any future retention action is considered.
- Limited candidates to closed, expired, or restore-complete top-level cleanup
  artifact directories older than the retention window while preserving the
  newest seven artifacts. The audit rejects nested symlinks, special files,
  filesystem crossings, malformed manifests, active approvals, restore
  markers, configured restore references, and same-user process references.
- Made retention fail closed for invalid state, incomplete artifacts,
  uninspectable process references, or a candidate set exceeding the one-GiB
  review budget. Budget overflow aborts the entire plan instead of silently
  truncating the candidate list.
- Added cleanup JSONL log inspection with monthly private-gzip rotation plans,
  strict archive filename/content validation, and a 180-day archive retention
  recommendation. The audit records plans only; no deletion path or automatic
  timer is enabled by this release.
- Hardened generated cleanup restore scripts so an active restore reference is
  published and cleared around restoration, and the manifest bytes verified
  by the restore path are the same bytes pinned by the recorded SHA-256 digest.

### Safety and compatibility

- Preserved the existing Telegram commands, callback payloads, model and
  reasoning selection behavior, queue modes, worker sidecar protocol, restart
  recovery records, persisted chat state, and localized panel output across
  the structural refactor.
- Replaced source-text assertions with behavior-focused controller and router
  tests so future internal movement does not require tests to understand the
  physical layout of `src/runtime.js`.
- Added focused coverage for state normalization, queue persistence, worker
  event reconstruction, Codex stream recovery, startup scheduling, Telegram
  routing, panel rendering, cleanup planning, command registration, redaction,
  localization, and service-facing response behavior.
- Detected a missing queue-state dependency during the post-merge live startup
  smoke, stopped the restart loop, injected the persisted state explicitly,
  and added a regression test that hydrates queued turns from the injected
  store before completing the release.
- Preserved the public dependency baseline with `@openai/codex-sdk` and the
  package-local `@openai/codex` CLI at 0.144.6 and ESLint at 10.7.0 while
  replaying the implementation commits from the private service checkout.

### Verification

- Passed syntax checks for 191 JavaScript files, validation for all three
  locale files, ESLint, package/workflow formatting checks, 455 deterministic
  tests, and the moderate-level npm audit with zero known vulnerabilities.
- Rebuilt both code graphs after the refactor and reviewed the high-impact
  session, execution, recovery, queue, and Telegram routing boundaries.
- Restarted the local bot from the final merged commit and confirmed it remains
  active with a stable process, no additional restart attempts, and no new
  warning-level startup logs.

## 1.2.8 - 2026-07-21

### Selection flows

- Reworked standalone `/model` into a single-message, cancellable selection
  flow. The bot now edits one prompt through model, model-aware reasoning, and
  optional Fast selection instead of sending a new message for every step.
- Added the same isolated, single-message behavior to standalone `/reasoning`,
  while keeping it independent from the Settings control panel.
- Kept a localized Cancel button visible at every standalone selection stage.
  Cancelling edits the existing prompt to a cancellation result, removes every
  button, and leaves the previously saved chat options unchanged.
- Deferred standalone model changes until the final required choice succeeds.
  Fast is requested only for models that advertise support, and a non-Fast
  model clears an incompatible stale Fast override during the atomic commit.
- Updated Settings -> Model to edit the existing control-panel message through
  reasoning and optional Fast selection while preserving Settings, Main, Back,
  and Close navigation. Settings selections retain their immediate-save
  behavior, so Close dismisses the panel without rolling back applied choices.

### Control panel navigation

- Added one localized Close row to every stable `/menu` panel and nested
  control-panel view, including Status, Queue, Settings, Runtime, Tools,
  Skills, maintenance results, model/reasoning/Fast choices, and confirmation
  screens.
- Applied the same Close affordance to the direct `/status`, `/queue`,
  `/settings`, and `/tools` panel commands for consistent control-panel
  behavior regardless of entry point.
- Made Close edit the current message to the localized menu-closed result and
  remove the entire inline keyboard without stopping an active Codex turn or
  creating a replacement Telegram message.
- Kept actual Busy/Processing states and separate cleanup or export result
  messages outside the Close decorator. This avoids presenting Close as task
  cancellation and prevents an in-flight result update from reopening a
  message the user just dismissed.

### Safety and correctness

- Added chat-bound, expiring selection tokens and phase claims so stale,
  superseded, duplicate, and out-of-order callbacks cannot commit a different
  selection or report a false cancellation.
- Preserved the previous options when Telegram message edits or durable state
  saves fail, leaving the active selection in a retryable and cancellable
  phase.
- Reconciled model and reasoning capabilities before mutation, including
  unsupported defaults, custom models, incompatible explicit reasoning, and
  catalog-advertised Fast support.
- Used strict edit-only behavior for selection completion, cancellation,
  expiry, and menu closing. Telegram parse fallback remains available, but an
  unavailable edit target never creates a second selection or closure message.
- Added complete English, Korean, and Traditional Chinese copy for selection
  prompts, completion, cancellation, expiry, processing, and menu closure.

### Dependencies and release hygiene

- Updated the audited transitive `brace-expansion` lock resolution from 5.0.6
  to 5.0.7, clearing the published denial-of-service advisory without changing
  the package's direct dependency surface.
- Kept the public `@openai/codex-sdk` and package-local `@openai/codex` CLI
  aligned at 0.144.6.

### Verification

- Added deterministic state-machine and runtime-harness coverage for atomic
  commit, cancel at every phase, expiry, duplicate callbacks, Fast capability,
  edit failure, save rollback, and active-turn rejection.
- Added keyboard coverage proving Close is immutable, idempotent, unique, and
  always placed last on stable panels while standalone Cancel and processing
  screens remain isolated.
- Confirmed the full syntax, locale, lint, format, test, package-audit, graph,
  and live service checks pass with the new interaction model.

## 1.2.7 - 2026-07-20

### Reliability

- Added an application-scoped Telegram HTTPS agent with keep-alive and a
  one-second address-family attempt timeout. The bot can move on to another
  viable address without pinning IPv4, IPv6, DNS answers, or Telegram IPs.
- Made typing, reaction, and live-progress delivery best-effort. A transient
  Telegram failure can no longer close the worker event iterator, cancel the
  Codex job, or turn a successful Codex execution into `turn_failed`.
- Separated completed Codex execution from final Telegram delivery with a
  durable worker-delivery ledger. Results now move through `result_ready`,
  `delivery_sending`, `delivery_failed`, and `delivery_sent` independently of
  the worker job's terminal status.
- Added read-only replay of completed worker event logs after a bot restart.
  A safely identified missing result can be reconstructed and delivered
  without starting a second Codex turn or mutating the original worker job.
- Preserved uncertain delivery state instead of retrying automatically when a
  transport error leaves Telegram receipt ambiguous. This deliberately favors
  duplicate prevention over speculative final-answer retries.

### Fixed

- Limited HTML-to-plain-text fallback to Telegram entity parsing failures.
  Network, authentication, flood-control, and server errors now remain single
  requests instead of accidentally issuing a second send.
- Treated `message is not modified` as a successful edit no-op and created a
  replacement reply only when Telegram explicitly reports that the original
  edit target is unavailable.
- Narrowed rich-message fallback to capability, parsing, and length
  rejections, while allowing transient network errors to propagate into the
  delivery state machine without duplicate fallback sends.
- Replaced active-turn snapshots when a new turn starts so stale worker job
  identifiers and recovery cursors cannot leak into later work.
- Queued new same-chat turns while a completed result is still pending final
  delivery, and exposed pending versus uncertain delivery counts in status
  output.

### Security and recovery safety

- Redacted Telegram bot-token segments from structured errors and journals.
  Delivery records store only sanitized error fields plus the final response
  digest and length, never the response body.
- Added chat, topic, job, snapshot, cursor, age, and response-digest guards to
  startup recovery. Stale, mismatched, user-stopped, incomplete, already-sent,
  and ambiguous candidates require manual review and are never auto-replayed.
- Pruned only old sent or safely orphaned legacy records. Pending and
  ambiguous entries remain durable across restarts.

### Dependencies and CI

- Updated `@openai/codex-sdk` and the package-local `@openai/codex` CLI from
  `0.144.1` to `0.144.6`, keeping the SDK and CLI versions aligned.
- Updated ESLint from `10.6.0` to `10.7.0`.
- Updated `actions/setup-node` from v6 to v7 across CI, release, dependency
  update, PR review, and CI diagnosis workflows.

### Verification

- Added deterministic coverage for Telegram transport classification,
  parse-only fallback, token redaction, progress fail-open behavior, delivery
  lifecycle transitions, recovery candidate selection, event-log replay,
  queue gating, snapshot replacement, and ledger pruning.
- Verified the progress fault-injection path consumes worker events through
  the terminal cursor after an injected timeout without a worker cancel or
  `turn_failed` transition.
- Exercised the core delivery suite on Node.js 18, 20, and 22, and completed a
  bot-only live rollout with the worker process left running.
- Confirmed one current legacy cursor gap was recovered exactly once without a
  new Codex job, older gaps were not sent, and a controlled sidecar turn showed
  both live progress and its final Telegram answer.

## 1.2.6 - 2026-07-10

### Fixed

- Prevented graceful worker restarts from leaving orphaned active jobs by
  tracking job tasks and waiting for their terminal state and active-index
  cleanup before shutdown completes.
- Reconciled persisted nonterminal jobs when a new worker process starts,
  marking interrupted work failed and removing stale active-index entries.
- Made `/stop` finalize persisted orphaned jobs even when the restarted worker
  no longer has their in-memory abort controller.
- Recorded normal cancellation requests before aborting the worker controller,
  preserving terminal event and state ordering.

### Verification

- Added deterministic regression coverage for delayed shutdown cleanup,
  startup orphan reconciliation, and controller-less orphan cancellation.
- Confirmed the full verification suite and package audit pass with worker
  active and running job counts returning to zero after cleanup.

## 1.2.5 - 2026-07-10

### Security

- Restricted runtime state, uploads, backups, recovery records, cleanup
  artifacts, worker job data, and Unix sockets to owner-only permissions.
- Created sensitive regular and atomic temporary files with mode `0600`, and
  sensitive runtime directories with mode `0700`, even under a permissive
  process umask.
- Corrected existing permissive files on write or append, and hardened copied
  backup trees without following symlinks.
- Added `UMask=0077` to both the bot and worker systemd user services.

### Changed

- Documented `chmod 600 .env` for standard and minimal installations.
- Added a symlink-safe one-time permission migration for existing default-path
  installations and restart guidance for updated systemd units.

### Verification

- Added regression coverage for forced `umask 0002`, atomic writes, append
  correction, symlink-safe tree hardening, worker sockets, recovery data,
  cleanup artifacts, and private bootstrap directories.
- Confirmed the full verification suite and package audit pass with the new
  permission invariants.

## 1.2.4 - 2026-07-10

### Added

- Added catalog-backed GPT-5.6 Sol, Terra, and Luna reasoning controls that
  preserve Codex's advertised effort order and descriptions.
- Added model-aware Telegram reasoning panels, callbacks, `/reasoning max`,
  `/reasoning ultra`, and matching shortcut commands. Ultra is shown only for
  models whose Codex catalog entry advertises it.
- Added explicit `gpt-5.6` alias handling for Sol while keeping unknown custom
  models on the conservative legacy reasoning choices.

### Changed

- Updated `@openai/codex-sdk` and `@openai/codex` to `0.144.1`, and updated
  Prettier to `3.9.5`.
- Kept `max` and `ultra` unchanged across the SDK, app-server-direct, and
  sidecar-worker execution paths.
- Documented that standard OpenAI/Codex deployments should leave the explicit
  context-window and auto-compact token overrides blank so model changes retain
  Codex's native limits.

### Fixed

- Validated the prospective effective model/reasoning pair before changing
  Telegram chat state. Unsupported inherited configured reasoning now rejects
  the transition without saving state or invalidating a cached thread.
- Registered the Max and Ultra shortcuts in the canonical Telegram command
  classifier, including entity-less command handling.
- Bounded untrusted catalog reasoning entries to the first 12 valid unique
  efforts, preventing oversized Telegram prompts and keyboards while preserving
  advertised order and default semantics.

### Verification

- Added regression coverage for model aliases, known-empty and unknown model
  behavior, forged or unsupported callbacks, command classification, state
  mutation ordering, transport propagation, and oversized catalogs.
- Confirmed the full verification suite, package audit, model-aware keyboard
  surface, rejected Luna/Ultra selection, and bounded Sol Max/Ultra turns.

## 1.2.3 - 2026-07-08

### Changed

- Reworked `/skills` into a compact inventory dashboard that reports unique,
  scanned, duplicate, status, and warning counts without spending the default
  Telegram message budget on long skill descriptions.
- Added display-level duplicate collapse for cached plugin skill copies while
  preserving source counts in detail output.
- Added short `sk:<view>:<page>` callback navigation for All, Local, Enabled,
  Cached, Disabled, and Warnings views.
- Added `/skills <query>` detail output so long descriptions are available on
  demand instead of crowding the default inventory.

### Fixed

- Prevented large enabled plugin inventories from being hidden behind a large
  "more omitted" count when the compact unique skill list fits Telegram's
  message limit.
- Parsed SKILL.md block-scalar `description: |` and `description: >` values so
  local custom skills no longer render a literal `|` as their description.
- Kept warning details out of the default `/skills` view while preserving
  sanitized warning output in the Warnings view.

### Verification

- Added focused display regression tests for compact pagination, duplicate
  collapse, warnings view, queried detail output, block-scalar descriptions, and
  bounded callback data.
- Confirmed the real Codex home inventory formats as `60 scanned`, `36 unique`,
  `24 duplicates`, `4 warnings`, and `1811` characters with no `more omitted`
  marker in the default output.
- Confirmed `npm run verify` passes, including recursive syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.

## 1.2.2 - 2026-07-08

### Added

- Added `/skill` as a Telegram command for inspecting the Codex skill inventory
  visible to the bot runtime.
- The new skills status view reports local system skills, local custom skills,
  enabled plugin skills, cached plugin skills, and disabled plugin declarations
  in one capped Telegram HTML response.
- Added observable warning output for inventory problems such as unreadable
  Codex config, ignored plugin config values, ignored plugin manifests, and
  ignored skill frontmatter, without exposing raw local exception details.
- Added English, Korean, and Traditional Chinese command descriptions and menu
  text for `/skill`, so Telegram's command list and the bot's localized UI
  surface the new command.

### Security

- Escaped all skill names and descriptions before formatting Telegram HTML.
- Redacted absolute filesystem paths, `file://` paths, URL-style file paths,
  delimiter-adjacent paths, punctuation-adjacent paths, and space-bearing local
  paths from untrusted skill metadata before replying in Telegram.
- Prevented plugin skill-root symlinks from escaping the plugin root while
  scanning cached plugin bundles.
- Kept frontmatter parsing intentionally narrow: scalar `name` and
  `description` values are accepted, while nested or unknown metadata remains
  ignored.

### Changed

- Split the skills status implementation into focused collector, formatter, and
  shared helper modules while keeping `src/codex/skills_status.js` as the public
  command facade.
- Moved the `/skill` test fixture builder into
  `test/helpers/codex_skills_status_fixture.mjs`, leaving the main test file
  focused on behavior.
- Replaced the package syntax-check glob with `scripts/check-syntax.mjs`, which
  recursively syntax-checks JavaScript and MJS files under `src`, `scripts`, and
  `test`. This prevents newly added nested helpers from silently escaping
  `npm run check`.

### Fixed

- Preserved the Telegram inline keyboard when refreshing the skills status view
  in edit mode.
- Capped the formatted skills inventory to the configured Telegram message
  length and reports omitted rows instead of overflowing the message body.
- Sanitized fallback output when skill inventory collection fails, so `/skill`
  still returns a bounded diagnostic response instead of throwing through the
  command handler.

### Verification

- Added focused `/skill` regression coverage for inventory collection, plugin
  manifest parsing, disabled plugin declarations, Telegram HTML escaping,
  message capping, path redaction, symlink containment, frontmatter parsing,
  missing-root warnings, reply mode, and edit mode.
- Confirmed the nested syntax-check script covers 106 JavaScript/MJS files in
  the current release tree.
- Confirmed locale validation covers English, Korean, and Traditional Chinese
  after adding the new `/skill` UI keys.
- Confirmed `npm run verify` passes, including recursive syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.
- Smoke-tested the `/skill` responder surface directly with reply and edit
  paths, including keyboard preservation and raw path redaction.

## 1.2.1 - 2026-07-06

### Added

- Added Traditional Chinese (`zh-tw`) as a Telegram UI language. The locale is
  loaded automatically from `src/locales/zh-tw.json`, appears in the language
  picker, and registers Telegram command descriptions for Telegram's `zh`
  language code.
- Translated the bot's menu panels, settings, queue controls, maintenance
  tools, cleanup flow, recovery notices, command descriptions, and PDF/document
  handling messages into Traditional Chinese.
- Added Traditional Chinese default Codex response-style instructions and
  Telegram Rich Markdown formatting guidance, so `TELEGRAM_LANGUAGE=zh-tw`
  keeps both UI text and default Codex replies aligned instead of falling back
  to English response-style prompts.

### Fixed

- Completed the locale against the current `1.2.x` message surface by adding
  strings introduced after the original PR branch was opened, including PDF
  upload details, unsupported document/message responses, restart recovery
  start notices, recovery idle warnings, recovery start-failure text, and
  recovery idle-timeout stop notices.
- Preserved all English placeholder tokens in the Traditional Chinese
  translations, including `{count}`, `{threadId}`, `{remaining}`, `{command}`,
  `{tool}`, `{paths}`, `{action}`, `{title}`, and other runtime substitution
  fields required by the Telegram UI.

### Verification

- Added a locale discoverability regression test proving `zh-tw` is present in
  `VALID_LANGUAGES`, `LANGUAGE_CHOICES`, and `TELEGRAM_LANGUAGE_CODES`, and that
  `textFor("zh-tw", "language")` returns the translated label.
- Extended Codex prompt tests to cover the Traditional Chinese persona and
  Telegram Rich Markdown guidance.
- Confirmed the locale validator accepts all three shipped locale files:
  English, Korean, and Traditional Chinese.
- Confirmed the release with `npm run verify`, including syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.
- Confirmed `npm pack --dry-run --json` includes `src/locales/zh-tw.json` and
  the updated runtime source/tests in the package payload.

## 1.2.0 - 2026-07-06

### Added

- Added `codex-telegram-worker` sidecar mode as the default runtime. The worker
  owns Codex turn execution, stores durable per-job JSONL events, and lets the
  Telegram bot reconnect and replay job events after a bot-only restart.
- Added worker IPC over a Unix socket with `worker/status`, `job/start`,
  `job/status`, `job/events`, and `job/cancel`.
- Added `CODEX_WORKER_MODE`, `CODEX_WORKER_STATE_DIR`, `CODEX_WORKER_SOCKET`,
  `CODEX_WORKER_CONNECT_TIMEOUT_MS`, and `CODEX_WORKER_EVENT_POLL_MS`.
- Added `CODEX_TRANSPORT=app-server-direct` as an optional direct stdio
  app-server transport using `codex app-server --stdio`.
- Added `systemd/codex-telegram-worker.service` and connected the bot service
  to it with `Wants=`/`After=`.
- Added SDK recovery stream watchdog and session backfill polling so restart
  recovery can detect missed completed output instead of timing out silently.

### Fixed

- Removed app-server daemon/proxy runtime usage, including daemon autostart and
  proxy checks. Public installs now continue to work with the default SDK
  transport without standalone app-server setup.
- Changed `bin/codex-yolo` to prefer the repository-local Codex CLI at
  `node_modules/.bin/codex` before falling back to the globally installed
  `codex` command. This keeps Telegram runtime behavior aligned with the
  package-lock version used by `@openai/codex-sdk`, instead of accidentally
  running an older global CLI after package upgrades.
- Preserved the existing `CODEX_REAL_PATH` override, so operators can still
  point the wrapper at a custom Codex executable when debugging or testing a
  specific CLI build.
- Added a regression test that executes `bin/codex-yolo --version` and compares
  it with `node_modules/.bin/codex --version`, proving the wrapper resolves to
  the package-local CLI in normal installs.
- Changed the planned restart service signal from `SIGUSR1` to `SIGUSR2`.
  Runtime smoke testing showed that sending `SIGUSR1` to the Node process
  starts the Node inspector and does not restart the bot, so the recovery
  restart path now uses
  `systemctl --user kill -s SIGUSR2 codex-telegram-bot.service`.
- Registered process signal handlers before directory setup, Telegram launch,
  and startup recovery scheduling. This reduces the window where an early
  systemd signal could hit Node's default signal behavior instead of the bot's
  planned restart handler.
- Cleared restart markers that contain no recovery candidates after startup
  planning. This prevents a planned restart with no active Codex turn from
  leaving a stale `state/recovery/restart-marker.json` behind.
- Moved startup recovery scheduling before Telegram polling launch, so restart
  markers can be inspected and cleared even when `bot.launch()` is slow to
  resolve in the service environment.
- Made direct `SIGTERM` shutdown exit explicitly after best-effort recovery
  marker flushing and Telegram stop, preventing `systemctl --user restart
  codex-telegram-bot.service` from waiting until systemd's stop timeout and
  escalating to `SIGKILL`.
- Made direct `SIGTERM` shutdown also consider persisted active-turn snapshots
  when deciding whether to write an `external_sigterm` recovery marker, so
  recovery work is preserved even if the in-memory active-turn map is not
  available during shutdown.
- Made `/recovery_cancel` clear queued recovery turns as well as the restart
  marker, while preserving normal user queue items.
- Added Telegram `/restart` redelivery dedupe using the Telegram `update_id`
  stored in recovery dedupe state, so the same delivered update cannot schedule
  the same planned restart twice.
- Added recovery failure warning tracking. When the same recovery key fails
  twice, the dedupe entry is marked with `warning: true` and the recovery
  journal records `recovery_failure_warning`.
- Added a startup recovery action planner that converts fresh startup recovery
  candidates into recovery queue turns, skips candidates whose chat is already
  active, and makes stale-marker cleanup explicit.
- Applied recovery turn thread ids to the persisted chat state before Codex
  resumes a recovery turn, and cleared mismatched cached threads so recovery
  uses the saved thread id instead of starting from the wrong cached session.
- Recorded startup recovery Telegram notice delivery as
  `recovery_startup_notice_sent` or `recovery_startup_notice_failed` in the
  recovery journal, including restart id, chat, topic, and message id metadata.
- Extracted Telegram `/restart` command handling into a focused helper so
  restart scheduling, Telegram update dedupe, scheduled replies, pending queue
  preservation, and topic notify metadata can be regression-tested without a
  live Telegram user client.
- Cleared stale restart markers when startup planning finds only stale recovery
  candidates and no fresh or suspended work remains, while recording
  `restart_marker_cleared_stale` in the recovery journal.
- Extracted direct shutdown handling so `SIGTERM` best-effort marker creation,
  ordinary no-active-turn shutdown, marker write failure logging, Telegram stop,
  and process exit are covered by focused tests.
- Suppressed stale restart marker candidates when a newer active-turn snapshot
  for the same chat/thread is no longer recovery-eligible, preventing stopped
  worker turns from spawning duplicate legacy recovery jobs after restart.
- Made worker cancellation idempotent in the Telegram runtime, so `/stop` and
  abort listeners do not send duplicate `job/cancel` RPCs for the same active
  turn.
- Treated cancelled worker recovery as stopped recovery instead of reporting a
  misleading "restart recovery failed to start" Telegram notice.
- Serialized worker job-state writes and made atomic temporary filenames unique,
  preventing duplicate event sequence numbers and `ENOENT` rename races during
  concurrent worker event writes.

### Verification

- Confirmed the local dependency tree resolves both `@openai/codex-sdk` and
  `@openai/codex` to `0.142.5` after reinstalling from `package-lock.json`.
- Confirmed `bin/codex-yolo --version` reports the same Codex CLI version as
  the package-local binary.
- Confirmed `systemctl --user kill -s SIGUSR1 codex-telegram-bot.service`
  leaves the bot PID unchanged and starts the Node inspector, so `SIGUSR1` is
  not a valid operational restart signal for this service.
- Confirmed the bootstrap signal tests cover `SIGUSR2` registration and dispatch
  through the supplied signal handler.
- Added a recovery startup test proving empty restart markers are deleted and
  recorded in the recovery journal.
- Added a recovery state test proving a `thread.started` update preserves the
  active snapshot thread id and completed turns remove the snapshot.
- Added a queue test proving recovery queue items can be removed without
  dropping normal queued user turns.
- Added a recovery dedupe test proving restart `update_id` values are persisted
  and repeated Telegram deliveries are recognized.
- Extended recovery dedupe tests to verify second-failure warning tracking and
  the matching recovery journal entry.
- Added startup recovery action tests for marker-to-recovery-turn creation,
  active-chat skipping, stale-marker cleanup, and queue ordering that keeps new
  user turns behind recovery turns during the startup gate.
- Added direct shutdown tests for active-turn `SIGTERM` marker creation,
  no-active-turn ordinary shutdown, and marker write failure logging before
  process exit.
- Added direct shutdown coverage for the persisted-snapshot SIGTERM marker
  path.
- Added a Telegram context test proving persisted pending queue metadata is
  hydrated back into topic-aware synthetic message and reply options after
  restart.
- Added restart command tests for active-turn-absent `/restart`, pending queue
  preservation during `/restart`, duplicate update suppression, and Telegram
  topic notify routing.
- Added a recovery startup test proving recovery turn thread ids are applied to
  chat state before Codex resume selection.
- Confirmed runtime smoke exposed the old direct `systemctl restart` timeout
  behavior, which is now fixed by explicit `SIGTERM` process exit.
- Confirmed the focused package binary test passes with
  `node --test test/package_bin.test.mjs`.
- Added worker protocol/store/server/executor tests, app-server-direct tests,
  config tests for sidecar defaults, recovery snapshot worker metadata tests,
  and package-bin coverage for `codex-telegram-worker`.
- Added regression tests for stale restart marker suppression after stopped
  worker turns and for serialized concurrent worker event appends.
- Confirmed `npm run verify` passes, including syntax checks, locale validation,
  ESLint, Prettier package/workflow checks, the full Node test suite, and
  `npm audit --audit-level=moderate`.
- Confirmed service-level E2E bot-only restart recovery with both a completed
  worker event log replay and a live worker job that continued through a
  running command, delivered the final Telegram reply, recorded
  `worker_recovery_completed`, removed the active snapshot, and left no restart
  marker behind.

## 1.1.6 - 2026-07-06

### Added

- Added Telegram PDF document uploads. PDF-only messages are saved under the
  configured upload directory and respond with the original filename, byte size,
  and local filesystem path without starting a Codex turn.
- Added PDF + caption support. When a PDF has a caption, the bot saves the PDF
  and runs the caption as the Codex request with the local PDF path embedded as
  text context rather than sending the PDF as an image input.
- Added replied-to PDF context. Text replies to Telegram PDF messages download
  the referenced PDF and include its local path in the Codex request while
  preserving existing replied-to image handling.
- Added recent PDF state for each chat. PDF-only uploads update the recent PDF
  record, and follow-up text that explicitly references the uploaded PDF can
  reuse that local path before the record expires.

### Changed

- Added the upload directory to Codex `additionalDirectories` automatically so
  saved PDFs remain readable even when `UPLOAD_DIR` is outside the working
  directory.
- Clarified unsupported document and message responses now that both image
  attachments and PDF documents are supported.

### Tests

- Added PDF helper tests for MIME/filename detection, PDF-only planning,
  PDF-caption planning, HTML escaping, text-only PDF references, recent PDF
  opt-in behavior, and expiry.
- Added option tests for upload directory merging and cleanup coverage for old
  PDF upload files.
- Verified the release with `npm run verify`, including syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.

## 1.1.5 - 2026-06-16

### Changed

- Hardened Telegram rich Markdown fallback rendering for Codex answers. When
  `sendRichMessage` is unavailable or rejected by Telegram, the HTML fallback
  now renders Markdown tables in readable mobile-safe forms instead of joining
  table cells together.
- Changed two-column Markdown table fallback output to bullet-style key/value
  blocks. This preserves the relationship between a row label and its value on
  narrow Telegram clients, avoiding collapsed output such as
  `문구실제 기능Spawn...`.
- Changed wider Markdown table fallback output to preformatted text tables so
  three-or-more-column comparisons remain aligned and scannable in Telegram
  clients that only receive the regular HTML fallback.
- Adjusted the persistent Codex answer style prompt to recommend Markdown
  tables only when they are compact and likely to fit on mobile. Longer
  explanatory comparisons now prefer bullets or short key/value sections.

### Fixed

- Fixed Markdown table collapse in the regular Telegram HTML fallback renderer.
  `markdown-it` table tokens are now handled explicitly instead of allowing
  inline table cell text to flow together with no separators.
- Preserved fenced code blocks that contain pipe-table-looking text. Tables
  inside code fences continue to render as code blocks rather than being
  transformed into fallback table output.
- Added safe observability for rich message rejection. Rich fallback decisions
  now include an error summary and warning log metadata without logging the full
  raw Markdown answer body.

### Maintenance

- Removed the empty `Unreleased` changelog heading left after the `1.1.4`
  release.

### Tests

- Added fallback renderer regression tests for two-column tables, wider tables,
  and pipe-table text inside fenced code blocks.
- Added rich message tests covering rejection summaries, safe warning logging,
  and readable HTML fallback output after rich rejection.
- Added prompt tests for the new mobile-safe table guidance.
- Verified the release with `npm run verify`, including syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.

## 1.1.4 - 2026-06-16

### Added

- Added local image artifact delivery for Codex answers. When an answer
  contains a standalone `[[telegram_photo:/absolute/path|caption=...]]`
  directive, the bot removes that directive from the text reply and sends the
  referenced image as a native Telegram photo message.
- Added standalone Markdown image artifact support for local files such as
  `![caption](/absolute/path.png)`. This lets Codex responses use familiar
  Markdown while the Telegram runtime converts the image line into
  `replyWithPhoto` instead of displaying a raw local filesystem path.
- Added image artifact validation before upload. The runtime now requires an
  absolute path, an allowed image extension, an allowed artifact root, and an
  existing regular file before attempting to send the photo.
- Added topic-aware photo replies. Image artifacts are sent with the current
  Telegram chat and forum topic context, preserving `message_thread_id` for
  topic conversations.
- Added fallback reporting for rejected or failed image uploads. Unsupported,
  missing, or out-of-root artifacts are reported in the text reply, and upload
  failures keep the file path visible without exposing secrets.

### Changed

- Updated the Codex package baseline to `@openai/codex-sdk` `0.140.0` through
  the automated dependency update flow.

### Tests

- Added Telegram photo artifact tests covering directive parsing, standalone
  Markdown image parsing, allowed-root validation, unsupported contexts inside
  fenced code blocks, topic-aware `replyWithPhoto` payloads, photo-only
  answers, and upload failure fallback text.
- Verified the release with `npm run verify`, including syntax checks, locale
  validation, ESLint, Prettier package/workflow checks, the full Node test
  suite, and `npm audit --audit-level=moderate`.

## 1.1.3 - 2026-06-15

### Added

- Added restart recovery for active Codex turns. The bot now records active
  turn snapshots, planned restart markers, and recovery journal events under
  the recovery state directory so in-flight work can be resumed after a restart.
- Added startup recovery planning. Fresh restart markers and active turn
  snapshots are converted into recovery queue items before Telegram polling
  starts, and recovery turns resume the saved Codex thread id when one exists.
- Added planned self-restart support through `/restart`, `/restart_continue`,
  and `SIGUSR2`. Planned restarts write a recovery marker, wait briefly for
  active work to drain, and then exit with the configured restart code.
- Added direct shutdown recovery handling for process stops such as
  `systemctl --user restart`. The bot writes best-effort recovery markers and
  preserves persisted snapshots before exiting.
- Added manual recovery controls: `/recovery_status`, `/recovery_resume`, and
  `/recovery_cancel`.
- Added recovery queue metadata for Telegram topics and replies, including
  message thread ids, origin message ids, origin update ids, and reply targets.
- Added synthetic Telegram context helpers so persisted queue and recovery
  items can reply back to the correct chat/topic after process restart.
- Added recovery prompt guidance that asks Codex to inspect repo state, service
  state, logs, and tests before resuming a saved task, reducing duplicate or
  unsafe execution after restart.
- Added restart recovery configuration options:
  `BOT_RESTART_RECOVERY_ENABLED`, `BOT_RESTART_EXIT_CODE`,
  `BOT_RESTART_DRAIN_TIMEOUT_SECONDS`, `BOT_RESTART_DELAY_SECONDS`,
  `BOT_RECOVERY_DIR`, `BOT_RECOVERY_STALE_SECONDS`,
  `BOT_RECOVERY_TURN_TTL_SECONDS`, and `BOT_RECOVERY_SUSPEND_AFTER`.

### Changed

- Changed the package `codex-yolo` launcher to prefer the package-local
  `node_modules/.bin/codex` binary before falling back to a globally installed
  `codex`, while still respecting `CODEX_REAL_PATH`.
- Changed planned restart signaling from `SIGUSR1` to `SIGUSR2`, avoiding
  Node.js inspector activation on `SIGUSR1`.
- Registered restart and shutdown signal handlers earlier during bootstrap, so
  recovery state is available even if startup fails before Telegram polling
  launches.
- Moved startup recovery scheduling ahead of Telegram bot launch, ensuring
  saved recovery work is queued before new incoming updates are processed.
- Queued normal user input behind pending startup recovery work while recovery
  is active.
- Applied recovered Codex thread ids to chat state before resuming recovery
  turns, and cleared mismatched cached thread ids when recovery data indicates a
  different active thread.
- Recorded Telegram startup recovery notice delivery and failure events in the
  recovery journal.
- Updated `/status` context usage reporting to prefer the last turn's token
  usage for context-window pressure while still showing cumulative thread usage
  separately.
- Kept the public dependency baseline from `origin/main`, including ESLint
  `10.5.0`.

### Fixed

- Cleared empty and stale restart markers during startup recovery planning.
- Made direct `SIGTERM` shutdown exit explicitly after marker flush and
  Telegram stop, preventing a user service restart from waiting until a hard
  timeout.
- Made `/recovery_cancel` remove pending recovery queue items in addition to
  marking recovery state as cancelled.
- Deduplicated repeated Telegram `/restart` updates by update id.
- Warned and suspended automatic recovery after repeated failures for the same
  recovery key, preventing restart recovery loops.
- Preserved Telegram topic routing for persisted pending queue items and
  recovery replies.
- Preserved restart recovery snapshots on `SIGTERM` instead of deleting them
  before the next process can inspect them.

### Tests

- Added recovery state, journal, startup planning, controller, and shutdown
  tests.
- Added restart command tests for disabled recovery, no active turn,
  pending-queue restart, duplicate Telegram updates, and topic notification
  metadata.
- Added bootstrap signal tests for the `SIGUSR2` planned restart path and direct
  shutdown behavior.
- Added queue hydration and synthetic Telegram context tests for topic-aware
  queued/recovery replies.
- Added package launcher tests for package-local Codex CLI resolution.
- Added `/status` usage tests for last-turn context pressure versus cumulative
  thread usage.

## 1.1.2 - 2026-06-15

### Added

- Added same-thread Codex auto compact configuration support. The bot now maps
  dedicated environment variables into Codex CLI config overrides passed through
  `@openai/codex-sdk`, so long-running Telegram conversations can continue in
  the same Codex thread while Codex performs its native context compaction.
- Added `CODEX_MODEL_CONTEXT_WINDOW` for optional `model_context_window`
  overrides. When this is set and `CODEX_AUTO_COMPACT_TOKEN_LIMIT` is not set,
  the bot derives `model_auto_compact_token_limit` from
  `CODEX_CONTEXT_COMPACT_THRESHOLD_PERCENT`.
- Added `CODEX_AUTO_COMPACT_TOKEN_LIMIT` for explicit
  `model_auto_compact_token_limit` control when the desired token threshold is
  known.
- Added `CODEX_TOOL_OUTPUT_TOKEN_LIMIT` to pass Codex
  `tool_output_token_limit`, reducing pressure from large command, file, and web
  output in persisted thread context.
- Added `CODEX_COMPACT_STRENGTH` with `default`, `light`, `balanced`, and
  `aggressive` modes. The non-default modes select compact prompts that retain
  the current goal, constraints, decisions, relevant files, commands,
  verification results, risks, and next steps at different detail levels.
- Added `CODEX_COMPACT_PROMPT_FILE` to pass Codex
  `experimental_compact_prompt_file`. When set, the prompt file takes precedence
  over `CODEX_COMPACT_STRENGTH`.
- Added a context guard controlled by `CODEX_CONTEXT_GUARD_ENABLED`,
  `CODEX_CONTEXT_COMPACT_THRESHOLD_PERCENT`, and
  `CODEX_CONTEXT_MIN_REMAINING_TOKENS`. Before a turn runs, the guard reads the
  latest Codex `token_count` event from the connected session and sends a
  localized Telegram notice when the thread is near the configured threshold.
- Added English and Korean Telegram copy for the context guard notice. The
  notice reports context usage, remaining tokens, the auto compact limit, and
  that the bot will continue in the same thread.
- Added focused compact-helper tests for config mapping, derived compact limits,
  prompt-file precedence, default prompt behavior, and token-pressure parsing.
- Added config tests for the new compact/context environment variables and
  validation of invalid compact strength and percent values.

### Changed

- Updated the SDK constructor configuration summary to show the effective auto
  compact token limit, compact strength, and context guard thresholds.
- Updated backup/config summaries so exported state reports the compact and
  context guard settings without exposing secrets.
- Documented the new compact/context settings in both the English and Korean
  READMEs.

### Maintenance

- Ignored local CodeGraph state with `.codegraph/` so generated graph databases
  are not included in public commits.
- Updated the package version and public baseline test for `1.1.2`.

## 1.1.1 - 2026-06-14

- Added persistent language-specific Telegram rich Markdown style instructions
  to every Codex turn, so answers are encouraged to use headings, tables,
  lists, preformatted code blocks, dividers, bold text, inline code, and fenced
  code blocks when useful.
- Kept custom `CODEX_PERSONA_PROMPT` overrides compatible by appending the rich
  Markdown formatting guidance after the custom persona prompt.
- Added focused prompt tests for English, Korean, custom persona overrides, and
  language fallback behavior.
- Documented the persistent formatting guidance in the English and Korean
  READMEs.

## 1.1.0 - 2026-06-14

- Added Telegram rich Markdown delivery for Codex answers via
  `sendRichMessage`, enabling native rich rendering for tables, dividers,
  headings, lists, bold/italic text, inline code, and fenced code blocks when
  `TELEGRAM_FORMAT_CODEX_ANSWERS=markdown`.
- Preserved the existing `safe` and `off` answer-format modes and kept the
  Telegram HTML fallback for rich-message rejection or rich length limits.
- Promoted short standalone inline-code lines into one-line rich preformatted
  code blocks so Telegram can show compact background code blocks like Hermes.
- Added focused tests for rich payload preservation, topic/thread routing,
  fallback classification, long-message fallback, and standalone inline-code
  promotion.
- Documented the rich-first Markdown behavior in the English and Korean
  READMEs.

## 1.0.9 - 2026-06-11

- Improved `/status` usage reporting with explicit sample age and stale
  reset-passed limit handling, so old quota percentages are not shown as
  current values.
- Added an explicit `Refresh usage` status-panel button that runs a tiny
  separate Codex probe turn, after confirmation, to fetch a fresher usage
  sample without polluting the current chat thread.
- Added authless deterministic CI diagnosis for failed GitHub Actions runs, including failed job/step summaries, log-tail pattern classification, safe redaction, PR comments, and diagnosis artifacts.
- Kept Codex AI CI diagnosis optional: `CODEX_ACCESS_TOKEN` only gates the AI add-on, while basic CI diagnosis continues without Codex auth.
- Added an `actionlint` CI step for GitHub Actions workflow syntax/script checks.
- Updated development tooling and GitHub Actions dependencies.

## 1.0.8 - 2026-06-03

- Tightened local and CI verification with `npm run verify`, zero ESLint
  warnings, package dry-run checks, and a Node 18/20/22 CI matrix.
- Extracted runtime bootstrap, Codex input/stream helpers, UI builders, handoff
  rendering, maintenance parsing, and cleanup artifact handling into focused
  modules with tests.
- Added strict numeric Telegram id validation for user, chat, thread, and
  cleanup notification allowlists.
- Changed upload cleanup to a preview-plan-confirm flow. `/cleanup_uploads`
  creates a stored plan and files are deleted only from the inline confirm
  button; the legacy typed confirm command now gives guidance without deleting.
- Documented the current format-check scope and rechecked GitHub MIT license
  metadata.

## 1.0.7 - 2026-06-03

- Added strict runtime config parsing with user, chat, and thread allowlists.
- Added safe Telegram HTML/Markdown rendering helpers and Markdown-aware
  message splitting tests.
- Extracted queue state helpers and upload cleanup helpers with focused tests.
- Added `/cleanup_uploads` and `/cleanup_uploads_confirm` for downloaded image
  retention cleanup.
- Added the `codex-telegram-bot` package executable for `npx` and global
  installs.
- Added lint, format, audit, package, release, and rollback verification
  coverage.
- Split the runtime into `src/runtime.js` while keeping `src/bot.js` as a thin
  entrypoint.

## 1.0.5 - 2026-05-21

- Updated `@openai/codex-sdk` and the public development `@openai/codex` CLI
  package to `0.132.0`.

## 1.0.4 - 2026-05-17

- Moved cleanup action messages, status text, and result summaries into locale
  files.
- Removed remaining hard-coded Korean/English Telegram UI branches from the
  public bot code.
- Improved translation extensibility so new languages can be added by filling
  `src/locales/<lang>.json`.

## 1.0.3 - 2026-05-17

- Improved cleanup action button feedback.
- Added cleanup callback acknowledgements for missing, expired, ignored, and
  active cleanup actions.
- Replaced cleanup action buttons with a temporary processing state to prevent
  accidental duplicate execution.

## 1.0.2 - 2026-05-15

- Added locale-based Telegram UI translations under `src/locales/*.json`.
- Added a translation guide and locale validation command for contributor PRs.
- Synced Telegram command-menu descriptions with the selected UI language.
- Expanded time zone settings into a hierarchical region/UTC-offset menu.
- Normalized Back buttons so they appear at the bottom of control panels.
- Added real Telegram screenshots to the README.

## 1.0.1 - 2026-05-15

- Fixed slash-prefixed non-command text handling so paths like `/home/...` are
  passed to Codex instead of being ignored.
- Added GitHub Actions CI.
- Added optional Codex OAuth PR review and failed CI diagnosis workflows.
- Added automated `@openai/codex-sdk` and `@openai/codex` update testing and
  PR creation.
- Added public project hygiene files: security policy, changelog, contribution
  guide, issue templates, PR template, Dependabot, architecture docs, and
  security model docs.
- Expanded the Korean README.
- Updated GitHub Actions to Node 24 action runtimes.

## 1.0.0 - 2026-05-15

- Initial public release.
- Added Telegram bridge for Codex CLI via `@openai/codex-sdk`.
- Added queue modes, inline settings, image input support, cleanup, backups,
  export, health checks, and maintenance tools inspired by keep-codex-fast.
- Added English and Korean README files, hero image, and MIT license.
