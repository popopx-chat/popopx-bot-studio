# Changelog

Notable changes to POPOPX Bot Studio, kept in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
order under [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The root `VERSION` file is the
single source of the version, and `.github/workflows/release.yml` refuses a tag that does not equal
`v$(cat VERSION)`.

## [Unreleased]

### Added — one-click install, `/setup` initialization wizard and permanent lock

- `install.sh` (repository root): one-click zero-config daemon deployment on macOS
  and Linux — Python ≥ 3.11 preflight (`--check`), isolated data directory
  (default `~/.popopx-studio`, `0700`), automatic `0600` secret generation via the
  existing zero-config bootstrap, user-level daemon registration (macOS
  LaunchAgent / Linux systemd --user, loopback only unless `--lan`), `/healthz`
  polling and a printed `http://127.0.0.1:<port>/setup` link; `--dry-run` prints
  without touching disk and `--uninstall` removes the daemon but keeps the data
  directory.
- Browser initialization wizard `GET /setup` + `GET /api/setup/status` +
  `POST /api/setup/complete`: set the admin password, pick loopback / Cloudflare
  Tunnel / own-domain HTTPS, and get `<data_dir>/studio.env` and
  `<data_dir>/admin.token` atomically written (`0600`); a loopback peer without
  forwarded headers may finish without a token, while proxied or remote callers
  need the current admin token (401 + rate limit). Completion **locks the wizard
  permanently**: the API answers `403 setup_already_completed`, `GET /setup`
  redirects home, and no file is rewritten; only manually deleting
  `setup.state.json` re-arms it. Instances managed by explicit configuration
  (production, strict secrets, or an explicit token source) refuse with
  `403 setup_requires_external_config`.
- Config precedence is now process env > wizard-managed `<data_dir>/studio.env` >
  repo `.env` (`Settings.admin_token_source` records the winner); a zero-config
  process re-reads `admin.token` live (mtime-cached), so the wizard's new password
  applies without a restart and the old bootstrap token stops working immediately.
- Bilingual (zh/en) seven-step, one-click-copy Cloudflare Tunnel guide is served
  from a single source (`setup_wizard.tunnel_guide`) and embedded both in the
  wizard page and in the console **Security** panel (`SetupGuide.tsx`), with the
  wizard state chips (locked / open / externally managed).
- Self-test group `setup_wizard` (131 assertions): state machine, credential
  gate, payload validation, config precedence, `0600` atomic writes, permanent
  re-install lock with byte-identical files, live token rotation, external-config
  refusal, guide interpolation, `install.sh` CLI contract and the offline-only
  wizard page. Totals re-pinned to **50 groups / 14564 assertions**.

## [1.3.0] - 2026-12-13

### Added — v1.3.0 release readiness and operations

- `docs/RELEASE_NOTES_v1.3.0.md` compares the published `v1.2.0`
  (schema v15, 39 groups / 12990 assertions) with `v1.3.0` (schema v17,
  49 groups / 14431 assertions; baseline `main` was 14388): the 16-state task
  ledger, independent platform layer, Operations Center, PAP v1 adapters and the
  signed self-update pipeline, plus an explicit release-readiness checklist.
  `VERSION` is `1.3.0`, and the `v1.3.0` tag and Release are cut from this
  ledger.
- `docs/PAP-V1.md` gains hard unblock criteria for the three BLOCKED interop
  paths (Service Suite status round-trip, Mac Node pinned-key summary callback,
  real peer mDNS broadcast); `scripts/verify_pap_interop.py` is a manual,
  stdlib-only probe for `--target suite|node` that stays out of the default
  offline CI.
- `docs/OPERATIONS_RUNBOOK.md` (backup before upgrade, single-instance flock
  exit 75, `/healthz` vs `/ready`, two-rename rollback, fail-closed restart
  semantics, `scope_violation` diagnosis), `docs/PLUGINS_AND_IM_BRIDGES.md`
  (six bus plugins and the Telegram/WhatsApp/WeCom bridges with their rejection
  codes) and `docs/ECOSYSTEM_BOUNDARIES.md` (Bot Studio / Service Suite /
  Mac Node / Embedded / client responsibilities).
- Importable industry DAG templates in `studio/workflow_templates/` use only
  implemented `popopx.workflow.v1` nodes, exposed through
  `GET /api/admin/workflows/templates[/{template_id}]` and covered by the
  workflow self-test group.
- `.github/ISSUE_TEMPLATE/` adds deployment, protocol-compatibility and console
  regression forms; `config.yml` routes security reports to a private advisory.

### Added — post-v1.2.0 hardening

- RTL/bidi completion for the glass console: every `.lg-mono` node (15 sites) and
  every `.lg-kv dd` value carry `dir="auto"` alongside `direction: ltr;
  unicode-bidi: isolate`; the locale picker switches languages live, and a
  cross-tab `storage` write or an in-app picker change updates the toolbar,
  `html lang/dir` and translations without a reload.
- Interaction coverage: 7 new Vitest cases (`locale.test.tsx`: cross-tab sync,
  picker switch with persistence, unknown-locale ignore; `bidi.test.tsx`: KV/
  capsule attributes plus a source census of all `.lg-mono` nodes) and browser
  harness assertions for the native 21-locale selector, the CSRF double-submit
  flow (bare cookie POST → 403 `csrf_failed`; readable `studio_csrf` +
  `X-CSRF-Token` → validation 400) and HttpOnly `studio_token` invisibility.
  The layout matrix grows from 1027 to 1126 assertions.
- Supply-chain visibility: the blocking Trivy gate is unchanged (`ignore-unfixed:
  true`), and two non-blocking full scans (`ignore-unfixed: false`, JSON + table)
  upload a `trivy-full-report` artifact so vendor-unfixed CVEs remain auditable.
  The first full report (run 47983742053) was reviewed package-by-package:
  80 HIGH/CRITICAL rows = 27 unique CVEs, all Debian OS packages, none with a
  fixed version, 0 Python/Node runtime findings; per-item disposition is in
  `docs/audit/POST-V1.2.0-SECURITY-FIXES.md` §4.1.
- `docs/audit/STAGING_INTEGRATION_PLAN.md` defines the isolated staging matrix
  (test Bots, real CLI start/stop, two-ended SMP pairing, IM platforms, online
  models, rollback drill) to run once credentials and callbacks exist.
- Console CI gate: `npm ci`, Vitest tests (session exchange, CSRF header,
  same-origin base, logout), production build compared byte-for-byte against the
  committed `lg-console.js`, and `npm audit --audit-level=high`.
- Security scan job: `pip-audit --strict`, Bandit (high severity) and Gitleaks 8.30.1
  over the full history, with the binary downloaded and checksum-verified; the only
  allowlist entries are the self-test fixtures and the published invite test vectors.
- Executed drills in CI: `studio/tests/db_upgrade_drill.py` (real SQLite v12 → v15:
  per-migration transactions, idempotent re-open, interrupted-migration rollback,
  WAL-consistent backup and integrity, pre-restore copy, restore rollback, downgrade
  refusal, `field.key` custody) and `studio/tests/security_regression.py` (SSRF
  categories incl. mapped IPv6 and metadata hosts, cache/policy isolation,
  `safe_fs` symlink refusal, runtime lock → exit 75, A2A nonce single-use under
  concurrency, classic-console storage invariants).
- Browser layout job (320/375/768/1440 px × 21 locales, RTL + bidi isolation) runs the
  harness in strict mode (`NARROW_LAYOUT_REQUIRE=1`): a missing Chrome or Python
  interpreter fails the job instead of silently skipping, and the interpreter probe is
  a real `--version` call (the old `existsSync("python3")` was always false in CI).
  A container job (real `docker build`, compose hardening asserts,
  `scripts/ci/container-check.sh`). The runtime image applies bookworm-security
  upgrades at build time, drops pip/setuptools/wheel (their vendored copies carried
  fixable CVEs), and Trivy fails only on HIGH/CRITICAL findings that have a fix
  available (`ignore-unfixed: true`); Debian `will_not_fix` / `fix_deferred` /
  `affected` entries stay out of scope.
- Release workflow now enforces immutability: for an existing tag it downloads the
  published assets and body and compares them offline — identical is an idempotent
  success, any difference fails with named diffs; there is no `--clobber` and no
  `gh release edit`.
- Both `Dockerfile` stages pin `python:3.11.18-slim-bookworm` to its manifest-list
  digest, and a self-test assertion pins the exact `FROM` lines. 3.11.18 is the
  newest 3.11 patch release; Trivy on the previous 3.11.14 base failed on
  base-image package CVEs that are fixed in later bookworm rebuilds.
- Repository governance is enforced server-side (2026-12-08): `main` requires the seven
  CI checks (`strict`, `enforce_admins: true`) plus one non-author approval, with force
  pushes and deletions disabled; a `protect-release-tags` ruleset rejects updates and
  deletions of `refs/tags/v*`, and GitHub Immutable Releases is enabled. The approval
  path was verified end-to-end: collaborator `rwadep` approved and merged PR #2
  (merge commit `4c0a53fd`; the PR-head run `48074561313` and the main run `48075153748`
  both passed all seven jobs with zero annotations).

### Added — PAP v1 ecosystem calls and signed self-update

- PAP v1 caller: `pap_crypto` implements the nine-key signed envelope
  byte-for-byte (canonical JSON, `popopx.pap.v1\n` preimage, raw Ed25519
  b64url), `pap_suite` registers/dispatches/tracks tasks on a Service Suite and
  `pap_node` sends 12-key task envelopes to a Mac Node with `field=value`
  signing bodies; both inbound callback paths verify pinned keys, the ±120 s
  replay window, nonce single-use and the result whitelist. `mdns` decodes
  DNS-SD wire packets (compression pointers, malformed input) for LAN discovery
  with an explicit config fallback, and `eco_dispatcher` queues work with 0600
  pending/result files and audit rows that never carry payload plaintext.
  Admin routes are cookie/token + CSRF gated; machine routes authenticate the
  peer instead (`POST /api/pap/v1/bot/tasks`, `POST /api/pap/v1/node/callback`).
- Signed self-update: `auto_update` checks GitHub Releases for a newer
  `VERSION`, downloads the archive + `BUILD-MANIFEST.json` + `SHA256SUMS.txt`
  plus both detached signatures, and only then stages the update. Failures at
  any link of the chain (signature, sums shape, hashes, manifest, tar member
  rules) abort with the old version untouched and staging removed. Apply
  validates the staged tree, performs a two-rename swap that preserves
  `.env`, `.venv`, `var` and `dist`, writes a 0600 marker, restarts, and rolls
  back in reverse order if the new release refuses to come up; `recover_on_start`
  resolves every marker phase after a crash.
- Release pipeline now signs the archive and `SHA256SUMS.txt` with an Ed25519
  key from the `RELEASE_SIGNING_KEY` secret, verifies both signatures
  fail-closed before publishing, uploads five assets (archive, sums, manifest,
  two `.sig` files), and publishes the public key as `UPDATE_PUBKEY=` in the
  step summary.
- New self-test groups `pap_eco` (223 assertions) and `auto_update` (225
  assertions), both also runnable standalone via `python3 -m app.selftest_*`.
- `docs/PAP-V1.md` (envelope spec, trust model, routes, BLOCKED live interop
  list) and `docs/SELF-UPDATE.md` (trust chain, swap/rollback phases, operator
  runbook).

### Changed

- Console test suite is now 5 files / 31 cases (was 3 / 24).
- `docs/DEPLOYMENT.md` §5 requires a reverse proxy to overwrite
  `X-Forwarded-Proto` (the cookie `Secure` attribute derives from it) and to keep
  the app port reachable only from the proxy.
- Browser console authentication is now a cookie session in both skins: the token is
  exchanged once via `POST /api/admin/session/cookie` for an HttpOnly `studio_token`
  cookie plus a readable `studio_csrf` double-submit token; the token never enters
  `localStorage`, `sessionStorage`, the URL or the DOM, legacy keys are purged at
  boot, and the admin API base is strictly same-origin. Header/Bearer clients are
  unchanged.
- Self-test total is **14431** assertions (49 groups, 0 failures); the exact
  group/assertion census is recorded in `docs/RELEASE_NOTES_v1.3.0.md` §2.5.

### Fixed

- The locale-picker browser assertion waits for the toolbar to converge on the
  target language before sampling; the first run otherwise caught a one-frame
  stale label (1/1126).
- `narrow_layout_check.mjs` waits for the async token gate before measuring the cold
  start, removing a race that failed 2/1027 assertions on a slow first paint.
- The shell-deliverable assertion accepts additional `scripts/ci/*.sh` tooling while
  still verifying the four installer scripts and every shell file's content rules.

## [1.2.0] - 2026-12-08

### Added — release engineering and operations

- `GET /ready` reports whether the instance can actually serve (SQLite readable, schema
  version matches the program) while `GET /healthz` stays a liveness probe; optional
  dependencies such as the CLI or an unreachable provider appear as `checks` fields and
  never fail the instance.
- `python -m app.main --backup` takes an online SQLite snapshot, and `--restore` validates
  the source's integrity and schema version, keeps a pre-restore snapshot, removes stale
  `-wal`/`-shm` files and swaps the database atomically; a backup from a newer schema is
  refused.
- A multi-stage `Dockerfile` runs as a dedicated non-root user (UID/GID 10001) with a
  `/healthz` healthcheck, and `docker-compose.yml` publishes on loopback only with
  `cap_drop: ALL` and `no-new-privileges`.
- `docs/DEPLOYMENT.md`, `docs/ENVIRONMENT.md` and `docs/BACKUP.md` document installation,
  the environment variables, both probes, backup/restore and the single-instance rule.

### Changed — engineering hardening

- The monolithic `main.py` facades were split into `i18n`, `db`, `guest`, `im` and `agent`
  modules; behaviour is unchanged and the self-test gate pins the same output.
- Workflow runs accept an `Idempotency-Key`: a retried dispatch returns the existing run
  (deterministic `wr_<hash>` primary key) instead of duplicating work.
- Repeated authentication failures are capped (`STUDIO_AUTH_FAILURE_LIMIT/WINDOW`) and
  the admin surface is rate limited; limits fail closed.
- Dependencies: `fastapi 0.165.2`, `uvicorn[standard] 0.56.0`, `cryptography 51.0.1` and
  `regex==2024.11.6`; `pip-audit` reports 0 known vulnerabilities across the 29 installed
  packages.

### Security

- The query-string admin token is off by default (`STUDIO_ALLOW_QUERY_TOKEN` opts in);
  header auth is the norm, and enabled query auth answers with `deprecation`/`warning`
  headers plus an `auth_source` marker.
- Admin state-changing calls are CSRF-protected, and credential fields (webhook secrets,
  provider keys) are encrypted at rest with AES-256-GCM, legacy plaintext rows migrating
  idempotently.
- A2A nonces are consumed atomically under a lock; an approved tool call re-verifies the
  digest of its persisted arguments with `hmac.compare_digest` before the single-use
  token is consumed.
- File tools reach the workspace only through `safe_fs`: an `O_NOFOLLOW` dirfd walk from
  `/`, fd-bound reads/writes, `fstat` regular-file checks with a byte cap, `0600`/`0700`
  creation, and a loud startup warning on platforms without `dir_fd`/`O_NOFOLLOW`, which
  fall back to `lstat`→open→`fstat` identity checks.
- Outbound URL validation resolves the host and re-applies the IP policy (including the
  per-call loopback decision) on every request; the resolution cache stores only IPs.
- Operator-supplied regular expressions run on a ReDoS-safe engine, and untrusted XML is
  rejected with entity expansion disabled (XXE).
- A runtime `flock` pins one Studio process per data directory: a second instance exits
  with code 75, and `--restore` takes the same lock, so recovery always happens with the
  service stopped.

### Migration — v1.1.0 → v1.2.0

- The ledger schema moves from v12 to v15. All three migrations (13, 14, 15) are
  additive (`ALTER TABLE` plus indexes), each in its own transaction; the upgrade was
  tested on a v12 database copy, is idempotent, and an interruption mid-transaction
  leaves no partial state. Downgrades are not supported — take a `--backup` first.
- One-time state (pending approvals, A2A nonces, rate-limit counters, guest quota ledger)
  lives in process memory and resets on restart; the direction is fail-closed (approvals
  must be redone, nothing is allowed by default).
- Multi-instance operation is not supported, and this is now enforced rather than
  assumed.

### Testing

- The self-test gate grows from 35 groups / 12,164 assertions to **39 groups / 12,990
  assertions / 0 failures** (`python3 -m app.main --self-test`, ~30 s offline); CI pins
  the same counts on Python 3.11 and 3.12.
- New coverage includes the TOCTOU race harness (150 publish/read flips, zero leaks), a
  migration interrupted with `os._exit(9)` and resumed cleanly, backup/restore
  round-trips, XXE rejection, SSRF cache-policy tests and the approval-digest gate.

## [1.1.0] - 2026-12-05

### Added — Liquid Glass administration console

- A new console built on `glisse@1.0.2` (Apple's Liquid Glass for the web) with React 19, TypeScript
  and Vite 7 is now the default administration UI at `/`. It is one self-contained ESM bundle,
  `studio/static/liquid/lg-console.js` (673,890 bytes), served by the Python process from `/static`,
  so neither the runtime nor CI needs Node.js and the page makes no third-party request.
- Three views behind a glass segmented toolbar: **Dashboard** (bots, supervisor state, per-Bot
  capability scopes), **Orchestration** and **Security**, plus a token gate, a locale picker and
  toast notices. The view refreshes `/api/admin/overview`, `/api/admin/status` and `/api/admin/bots`
  every 8 seconds and reads each Bot's scope from `/api/admin/bots/{id}/scope`.
- The status capsule shows the version and ledger schema taken from the API, so it cannot drift from
  what the process actually reports.
- All copy comes from the existing 21-locale catalog and uses logical CSS properties; `ar` renders
  right-to-left and the document `lang`/`dir` attributes follow the selected locale.
- The legacy zero-build console is untouched: `?classic=1` opts out of the glass loader, and the boot
  script falls back to `?classic=1` automatically if the bundle has not mounted within 6 seconds.

### Changed — English-first documentation

- `README.md` is now the English document; `README.en.md` was removed and `README.zh-CN.md` added as
  its translation twin, so English is the repository default language (commit `d202327`).
- `studio.app.__version__` derives from `app.version.APP_VERSION` instead of repeating a literal, and
  the built-in fallback version matches this release, leaving `VERSION` as the only number to bump.
- The `site/` health-check sample reports the released version.

### Security — no deployment domain in the repository

- A tracked-file census finds 0 occurrences of the former SMP cluster hostname and 0 `.onion`
  literals, so nothing in the repository pins a deployment address; SMP endpoints stay
  operator-supplied configuration.
- The console adds no listener, port or asset host of its own: requests go to
  `window.location.origin`, which remains a loopback bind, and React, glisse and every style are
  inlined in the committed bundle.
- Licence posture unchanged: AGPL-3.0-only code, the bundled Needle 3 weights
  (`studio/assets/models/needle3.cact`, 35,335,380 bytes) stay a third-party Apache-2.0 asset, and no
  `popopx-cli` binary is committed.

### Testing

- Self-test gate unchanged at **35 groups / 12,164 assertions / 0 failures / exit 0**
  (`python3 -m app.main --self-test`, ~25 s offline). The `release_packaging` group re-derives the
  version through `/api/health`, `/healthz` and `/api/admin/status` and verifies the archive contents
  on every run, so a stale `VERSION` fails the build rather than shipping.
- Ledger schema stays v12: upgrading from 1.0.0 needs no migration.

## [1.0.0] - 2026-11-30

### Added

- First tagged release: a self-hosted Bot factory, zero-code auto-reply engine, message router,
  Open API and plugin gateway that supervises any number of external `popopx-cli` processes over
  loopback WebSockets.
- `capp_t` per-Bot capability scopes enforced inside the tool dispatcher: fail-closed declaration
  parsing, intersection with the execution profile, session-level narrowing, and audits that record
  only the capability and `domain:action`, never paths or message bodies.
- Offline release packaging: `scripts/build-release.sh` collects git-tracked files only and emits
  `popopx-bot-studio-<VERSION>.tar.gz`, `BUILD-MANIFEST.json` and `SHA256SUMS.txt`; the
  tag-triggered release workflow runs the full self-test, then builds and publishes the archive.
- 21-locale web console and install-free guest booking, 24/7 stand-in scheduling with end-to-end
  encrypted slot negotiation, external IM bridges (Telegram, WhatsApp, WeCom), workflow canvas,
  governance and auditing, multi-provider failover and AES-256-GCM field encryption (schema v12).

[1.3.0]: https://github.com/popopx-chat/popopx-bot-studio/compare/v1.2.0...v1.3.0
[1.1.0]: https://github.com/popopx-chat/popopx-bot-studio/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/popopx-chat/popopx-bot-studio/releases/tag/v1.0.0
