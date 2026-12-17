# Security boundaries and verified updates

The October 23 follow-up and migration policy is documented in
[Security Cloud 12 remediation](security-cloud-12-20261023.md). It supersedes
the older review and SDK-only approval behavior described in previous releases.

The seven earlier follow-up findings are addressed in the process environment, full-state
backup authorization, maintenance filesystem operations, and CI/update paths.

## Codex process environment

SDK, direct app-server and worker/account execution use the same positive
allowlist in `src/codex/child_env.js`. Runtime paths, locale, TLS/proxy settings
and the selected `CODEX_HOME` are retained. Default-account Codex/OpenAI API
authentication is retained; managed accounts use their own file-based login.
Bot tokens, GitHub credentials, arbitrary future secret variables and loader
variables such as `NODE_OPTIONS`/`LD_PRELOAD` are not inherited, including from
`CODEX_ENV_JSON`. Extra application variables are no longer forwarded wholesale.

This controls inheritance; it is **not OS credential isolation**. A trusted
full-access worker running as the bot's Unix user can still read that user's
files. Run untrusted workloads under a separate user/container with limited
mounts and egress. Do not describe a different `CODEX_HOME` as a security sandbox.

## Full-state backups

Both `/backup` and old `tool:backup` callbacks require an allowed user explicitly
listed in `BACKUP_ADMIN_USER_IDS`, in that user's own private chat. The underlying
manual backup service enforces the same rule before file creation. Delivery
rechecks the identity and destination. The shared tools panel no longer advertises
full-state backup. Chat-scoped export is unchanged. Internal daily snapshots have
a separate noninteractive call path and cannot be invoked by forging a source name.

## Cleanup and handoff files

Linux maintenance opens every directory component using `O_DIRECTORY|O_NOFOLLOW`
and performs mutation through pinned `/proc/self/fd` directory handles. File
candidates carry device/inode/type identity from planning and are checked again
at execution. Old previews without identity must be regenerated. Parent symlinks,
final symlinks, replaced candidates and hardlinked quarantine sources fail closed.
Cross-filesystem quarantine moves fail rather than use an unsafe path-copy fallback.

This blocks traversal redirection to external targets, including a parent swap
after validation. It does not promise transactional exclusion against another
hostile process with the same Unix account and access to the pinned directory.
Keep maintenance roots private and do not give untrusted processes the bot UID.
Non-Linux platforms have no unsafe path-based mutation fallback.

Handoffs are written only inside `CODEX_HANDOFF_DIR` (default `~/.codex/handoffs`),
never inside a repository's `docs` directory. Directories are private, files are
0600, names contain random IDs, and exclusive no-follow creation prevents
replacement of existing files. Repository-relative handoff storage is discontinued.

## CLI update trust manifest

The bot no longer downloads or executes `install.sh`. A CLI update requires an
operator-maintained `CODEX_UPDATE_TRUST_FILE` with an independently reviewed digest,
exact version and platform. Missing approval disables the update button and the
underlying staging operation. Merely fetching a checksum beside the artifact from
the same compromised endpoint is not independent verification.

Example schema (replace placeholders after independent verification):

```json
{
  "artifacts": [{
    "version": "0.178.0",
    "platform": "linux",
    "arch": "arm64",
    "url": "https://YOUR-VERIFIED-RELEASE-HOST/codex-package-aarch64-unknown-linux-musl.tar.gz",
    "format": "tar.gz",
    "layout": "codex-package-v1",
    "binary": "codex",
    "sha256": "REPLACE_WITH_64_LOWERCASE_HEX_DIGEST",
    "sdk": {
      "version": "0.178.0",
      "integrity": "REPLACE_WITH_INDEPENDENTLY_REVIEWED_NPM_SHA512_SRI",
      "lockSha256": "REPLACE_WITH_APPROVED_CANONICAL_COMPLETE_LOCK_SHA256"
    }
  }]
}
```

Keep the file outside workspaces, mode 0600, in an administrator-controlled
private directory. Group/world-writable files and symbolic manifest files are
rejected. The archive's digest is checked before parsing or execution. Extraction
requires a full standalone package with matching manifest, platform and version.
Only regular files and directories under the package layout are accepted.
Timestamp-only PAX records are ignored. Links, path overrides, duplicate entries
and missing required executables fail verification. Downloads and decompression
are bounded. Checks run in a temporary home with a filtered environment.
The SDK must match the CLI version. Service-idle gating and rollback
remain in force. Existing installed Codex continues to run without a manifest.

## GitHub Actions

The optional OAuth-backed PR reviewer is disabled. No credentialed CLI is
installed or executed and no review verdict is published by that workflow.
Re-enabling it requires a reviewed isolation design and independently verified
executable provenance; version-only validation and a separate HOME are insufficient.

Dependency installation, tests and CLI smoke checks run without publication
credentials, with read-only repository permissions and nonpersistent checkout
authentication. Only two bounded JSON files cross into a new publication runner.
The trusted publisher requires independently approved exact package and lock
file hashes, validates version-only changes and registry lock entries, then uses GitHub's data API to create a content-bound branch and PR. It
never installs packages, executes artifact content, force-pushes main, or bypasses
required review/checks. Repeated identical updates reuse the same branch/PR.
All external Actions are pinned to full commit hashes. Codex dependency changes
are excluded from automatic merging, including Dependabot proposals.

Regression evidence is in `test/security_seven.test.mjs`, account transport,
backup, cleanup, handoff, updater, and publication helper tests. Tests use temporary
files and fake credentials; no real Telegram messages or external email are sent.

## Automated dependency PR merging

`Dependency Auto Merge` runs after CI completion, on manual dispatch, and every
15 minutes (GitHub schedules can be delayed). It executes only trusted `main`
code, never installs packages or executes PR content, and uses the existing
`CODEX_AUTOMATION_TOKEN` so branch refreshes and merges trigger normal CI.

Only same-repository Dependabot dependency updates and owner-created Codex
package update PRs are considered. Existing npm version-only patch/minor bumps
and same-major Actions ref changes are eligible. Major updates, non-Codex
pre-1.0 minor changes, drafts, forks, script changes and general feature PRs
remain manual. Codex stable 0.x SDK/CLI updates retain the dedicated validator.
An existing Codex update PR prevents the daily publisher from creating another.

A stale branch is refreshed with an expected-head guard and must pass fresh CI.
All five Node versions, security audit, coverage and artifact transport checks
must succeed on the exact head before a SHA-guarded squash merge. Failed or
incomplete checks and conflicts hold the PR open. Only one merge occurs per run;
main branch protection applies to administrators too. The workflow logs why a
candidate is held. This updates public source only, not deployed bot services.
