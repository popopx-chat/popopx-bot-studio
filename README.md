# POPOPX Bot Studio

English | [简体中文](./README.zh-CN.md)

A self-hosted Bot factory, zero-code auto-reply engine, message router, developer Open API
and plugin gateway for the POPOPX network. One process supervises any number of
`popopx-cli` Bot instances over loopback WebSockets, with a web console (21 locales,
including Arabic RTL) and an offline cold-backup tool.

As of this version every Bot can also run a **24/7 stand-in**: a small on-device model extracts
intent, a large model only writes the wording, and the calendar is never touched until the owner
taps confirm. Two stand-ins negotiate over end-to-end-encrypted SMP **exchanging masked candidate
slots only**, while external visitors book through a one-time web link that needs no install, no
account and no e-mail address.

## 30-second zero-config quick start

Prerequisite: Python 3.11+ — or Docker. No `.env`, no keys, no token, no external model and no
`popopx-cli` are needed to create and run your first agent.

```bash
git clone https://github.com/popopx-chat/popopx-bot-studio.git
cd popopx-bot-studio
./scripts/quickstart.sh
```

The first boot creates `~/.popopx-studio/` (override with `POPOPX_STUDIO_DATA_DIR`), generates
every secret with `0600` permissions — `field.key` (AES-GCM field master key), `eco.key` (PAP
ecosystem root; per-Bot Ed25519 identities are derived from it) and the admin token — and
nothing is written into the repository, migrates the SQLite ledger to the current schema
**v17**, and prints the console URL plus the admin token **exactly once**. Open
`http://127.0.0.1:8090/`, paste the token, and the console shows a **3-step wizard**: name &
persona → industry template → create the Bot. Five templates ship in `studio/seed_templates/`
(`customer_support`, `knowledge_qa`, `workflow_assistant`, `content_creator`, `ops_monitor`),
each with a persona, a minimal tool allowlist and a published Workflow v2 graph. The result page
shows the connect URI `popopx://bot/<bot_id>?fp=…&pap=…` with a QR code, and a Live Playground:
answers are produced in-process by the `builtin_starter` executor, and every outgoing delivery
pauses for your approve/reject decision.

For a one-click background deployment use `./install.sh`: it checks Python ≥ 3.11, creates an
isolated `.venv`, registers a user-level daemon (macOS LaunchAgent / Linux systemd --user —
loopback only unless you pass `--lan`), waits for `/healthz`, then prints
`http://127.0.0.1:<port>/setup` (`--check` preflights, `--dry-run` prints without touching
disk, `--uninstall` removes the daemon but keeps the data directory). The **`/setup` browser
wizard** sets the admin password, picks the network mode (local loopback / Cloudflare Tunnel
zero-exposure ingress / own-domain HTTPS) and atomically writes `<data_dir>/studio.env` +
`<data_dir>/admin.token` (both `0600`, taking effect without a restart). Completing it locks
the wizard permanently — the API answers `403 setup_already_completed` and the page redirects
home; only deleting `setup.state.json` re-arms it. The wizard and the console *Security* panel
embed the same bilingual, one-click-copy Cloudflare Tunnel guide.

Docker is equally zero-config:

```bash
docker compose up -d
docker compose logs studio | head -40   # console URL + one-time admin token
```

- Licence: code is AGPL-3.0-only (see `LICENSE`); the bundled Needle 3 weights are a third-party
  Apache-2.0 asset — text and attribution live in `studio/assets/models/` (section 12).
- Zero binary bundling: this repository never contains or ships a compiled `popopx-chat`
  binary. At runtime it only drives external `popopx-cli` processes over
  `ws://127.0.0.1:<port>`; the installer can fetch the binary on demand into
  `/usr/local/bin/popopx-cli`, and `--no-node-download` skips that entirely.
- Zero model downloads: `needle3.cact` (33.7 MiB, under 50 MB) ships inside the repository, is
  SHA-256 verified before loading, and is usable the moment the service starts. Without a C
  runtime or SDK the runtime falls back to the deterministic extractor in this repo (section 5).
- Self-test gate: `python3 -m app.main --self-test` → **50 groups / 14564 real assertions /
  0 failures / ~40 s / exit code 0**. It only needs `studio/tests/fake_popopx_cli.py`
  (a local stand-in that speaks the same wire protocol and keeps profiles in `bot_chat.db`,
  so it survives a restart like the real CLI) — no network, no SMP server.
- Independent agent platform: a unified executor contract (local / provider / MCP / plugin /
  remote node / external service), one authoritative 16-state task ledger with a
  lease/heartbeat/backoff/DLQ dispatch worker, a versioned workflow engine (draft → immutable
  published → run, approvals and checkpoint resume), a tool registry with per-Bot scopes,
  quotas, rate limits and an encrypted secret vault, and six Operations Center panels.
  Every external channel is optional; with Chat/Mac Node/Service Suite all offline, local
  agents still create, run, cancel and recover — [PLATFORM-ARCHITECTURE](./docs/PLATFORM-ARCHITECTURE.md),
  audit in [INDEPENDENT-PLATFORM-AUDIT](./docs/INDEPENDENT-PLATFORM-AUDIT.md).
- PAP v1 eco calls: signed envelopes call the `popopx-service-suite` scheduler/gateway and
  dispatch heavy inference/media tasks to a LAN `popopx-mac-node`. The connection path is
  explicit — `ECO_NODE_URL` plus a **pinned public key** (`ECO_NODE_PUBKEY`); mDNS is only
  an optional candidate list, and the current Mac Node (`main @ cb454ef`) has no Bonjour
  broadcast, so discovery never connects on its own — [PAP-V1](./docs/PAP-V1.md).
  Both receivers are merged in their own `main` (Service Suite `main @ 1f9d3e4`, Mac Node
  `main @ cb454ef`); the only remaining blocker is a recorded real-service round trip
  (**BLOCKED**), gated by `scripts/verify_pap_interop.py`.
- Signed self-update: GitHub Releases carry an Ed25519 signature over `SHA256SUMS.txt`,
  `release-manifest.json` and the archive; the legacy updater does a two-rename directory
  swap, and the `popopx-studio update` CLI drains worker leases, backs up the SQLite file,
  swaps an install symlink between release directories, probes `/healthz` and rolls the
  version and database back on failure — [SELF-UPDATE](./docs/SELF-UPDATE.md).
- Documentation: [SECURITY.md](./SECURITY.md) (trust boundaries, capability contract,
  audit retention), [CONTRIBUTING.md](./CONTRIBUTING.md), and `docs/` —
  [DEPLOYMENT](./docs/DEPLOYMENT.md) (Docker, systemd/launchd, reverse proxy),
  [ENVIRONMENT](./docs/ENVIRONMENT.md) (every variable),
  [API-AUTH](./docs/API-AUTH.md), [BACKUP](./docs/BACKUP.md) (ledger backup/restore and
  cold bundles), [TROUBLESHOOTING](./docs/TROUBLESHOOTING.md),
  [OPERATIONS-RUNBOOK](./docs/OPERATIONS_RUNBOOK.md) (cold backup, single-instance
  `flock`, probes, atomic rollback, fail-closed restart semantics),
  [PLUGINS-AND-IM-BRIDGES](./docs/PLUGINS_AND_IM_BRIDGES.md) (six bus plugins and the
  official Telegram/WhatsApp/WeCom bridges), [ECOSYSTEM-BOUNDARIES](./docs/ECOSYSTEM_BOUNDARIES.md)
  (Bot Studio vs Service Suite / Mac Node / Embedded / client),
  [PLUGIN-DEV](./docs/PLUGIN-DEV.md), [WORKFLOW-DEV](./docs/WORKFLOW-DEV.md),
  [AGENT-TOOL-DEV](./docs/AGENT-TOOL-DEV.md), [PAP-V1](./docs/PAP-V1.md) and
  [SELF-UPDATE](./docs/SELF-UPDATE.md), plus
  [PLATFORM-ARCHITECTURE](./docs/PLATFORM-ARCHITECTURE.md) and
  [INDEPENDENT-PLATFORM-AUDIT](./docs/INDEPENDENT-PLATFORM-AUDIT.md).
- Workflow template library: `studio/workflow_templates/` ships two importable industry
  DAGs (`ecommerce_order_exception`, `manufacturing_quality_alert`) built only from
  implemented node kinds; list them via `GET /api/admin/workflows/templates`, import via
  `POST /api/admin/workflows/import`. Their demo domains must be replaced before production.
- Release notes: [RELEASE_NOTES_v1.3.0](./docs/RELEASE_NOTES_v1.3.0.md) compares
  `v1.2.0` (schema v15) with `v1.3.0` (schema v17) and records the mandatory
  `--backup` before the schema upgrade and the unsupported downgrade path.

---

## 1. Architecture

```
browser console / developer clients
        │  http://127.0.0.1:8090        X-Studio-Token / cookie
┌───────▼────────────────────────────────────────────────────────────┐
│ POPOPX Bot Studio (Python 3.11 + FastAPI, single process)          │
│  main.py           routing, auth, lifecycle                                      │
│  config.py         .env / environment, permission checks (0700·0600)             │
│  database.py       SQLite (WAL) ledger + schema_migrations (currently v17)        │
│  bot_supervisor.py per-Bot isolated data dir, loopback port, wrapper, backoff    │
│  ws_protocol.py    line-protocol frames, /_address /_create /_send commands      │
│  gateway.py        inbound event → rules/router/plugins → outbound send          │
│  rule_engine.py    auto-reply (exact / prefix / regex / default)                 │
│  router_engine.py  keyword routing and ticket hand-off                           │
│  orchestrator.py   11-state task lifecycle, approval gate, execution profiles,   │
│                    hop/concurrency guards, timeout, fan-out, audit replay        │
│  orchestrator_local.py  five read-only capability projections, isolated per      │
│                    target Bot                                                    │
│  plugin_manager.py plugin bus: discovery, lifecycle, isolated dispatch, masking  │
│  open_api.py       Telegram-style developer API                                   │
│  i18n.py           21 locales, negotiation, welcome templates, parity asserts     │
│  workflows.py      no-code DAG workflows: graph validation, persistence,         │
│                    template import/export, offline executor with approval pause  │
│  schedule_negotiator.py  two-party scheduling, popopx.schedule.negotiate.v1      │
│  workflow_admin.py /api/admin/workflows and schedule admin routes                │
│  tool_loop.py      controlled multi-step ReAct: per-tool authorization,          │
│                    approval parking, output sanitization, step cap              │
│  provider_registry.py multi-provider registry: encrypted keys, masking,          │
│                    failover and probing                                         │
│  agent_versioning.py immutable version snapshots, digests and audited rollback  │
│  session_replay.py correlation_id replay with zero plaintext and JSON export    │
│  field_crypto.py   AES-256-GCM field encryption, masking, legacy migration      │
│  capability_scope.py capp_t scope grammar, canonical matching, fail-closed     │
│  version.py        VERSION reader, semver validation and built-in fallback     │
│  ── stand-in robot ──────────────────────────────────────────────────────────    │
│  agent_runtime.py      orchestration: intent → preference filter → proposal →    │
│                        card → approval → receipt, every step audited             │
│  needle3_runtime.py    on-device small engine (extracts the 5 tool calls only)   │
│                        plus the deterministic fallback extractor                 │
│  needle_assets.py      bundled weight discovery and the SHA-256 gate             │
│  agent_preferences.py  per-Bot rules: working hours, buffers, blocked periods,   │
│                        keywords, negotiation policy                              │
│  agent_copy.py         22 copy kinds × 21 locales, placeholder/script gates      │
│  reasoner_bridge.py    the large model writes wording only (loopback/https only) │
│  mac_node_bridge.py    local Mac Node bridge: status, availability, approve      │
│  eco_cards.py          ::POPOPX_ECO:: card and ::CB:: receipt codec              │
│  a2a.py                channel A: masked-slot negotiation frames                 │
│  guest_portal.py       channel B: HMAC one-time link, masked slots, .ics         │
│  ics.py                RFC 5545 event generation (escaping, UTC instants)         │
│  agent_admin.py        /api/agent admin routes plus the /book/<token> portal     │
└───────┬───────────────────────┬─────────────────────────────────────┘
        │  ws://127.0.0.1:5230..5299 (never 0.0.0.0)
   popopx-cli ×N   one process per Bot, data in <data_dir>/bots/<bot_id>/cli-data
        │
   built-in dual-stack SMP cluster (example hosts: smp1..8.example.invalid; BOT_SMP_SERVERS overrides)
        ▲ channel A: ::POPOPX_A2A:: frames, signed with the peer session key, masked slots only
        │
   http://127.0.0.1:18920  Mac Node: X-PPX-Token, loopback only, non-loopback refused outright
   http(s)://<studio>/book/<one_time_token>  channel B: no session, no cookie, no external assets
```

Independent platform layer (schema v17):

```
TaskRuntime → dispatch_jobs (lease · heartbeat · backoff · DLQ · recover)
            → ExecutorRegistry: local · provider · mcp · plugin · remote_node · external_service
WorkflowRuntime v2: draft → immutable published → run (versioned, node records, checkpoint)
ToolRegistry: per-Bot grants · file/domain scope · quotas · rate limits · encrypted vault
AdapterHub: PAP v1, Chat/Node/Service/ExternalPAP — optional, status() ≠ probe()
Operations Center: /ops six panels, /api/admin/ops/{panels,trace,adapters,adapters/probe,adapters/toggle}
```

Isolation contract (guarded by the `supervisor`, `config`, `install`, `mac_node`,
`guest_portal` and `a2a` groups):

| Aspect | Value |
| --- | --- |
| Console bind | `127.0.0.1:8090` by default; a non-loopback bind requires `STUDIO_ALLOW_LAN=1` or an explicit `--lan` |
| Bot control ports | from `BOT_WS_PORT_BASE` (default 5230, ceiling 5299), loopback only |
| Bot data directory | `<STUDIO_DATA_DIR>/bots/<bot_id>/cli-data`, dirs `0700`, files `0600` |
| Stand-in preference dir | `<STUDIO_DATA_DIR>/bots/<bot_id>/agent/preferences.json`, same `0700`/`0600`, one file per Bot and never shared |
| Mac Node bridge | only `http://127.0.0.1:18920` or `http://localhost:18920`; any other host is rejected inside `load_settings()` (anti-SSRF), requests carry `X-PPX-Token` |
| Reasoner endpoint | plaintext `http` is loopback-only, anything remote must be `https`, and userinfo in the URL is refused; the key is read from `.env` and echoed back masked |
| Guest link | `<base>/book/<token>`; the token is a self-verifying HMAC signature (`{v,lid,iat,exp,mus,dur}`), the server creates no session and sets no cookie |
| Launch wrapper | `run-cli.sh` (`#!/bin/sh` with per-token `shlex.quote`, so quote-stripping supervisors cannot split it), keeps `0755`; carries `--user-display-name <profile>` only while cli-data is still empty, so a headless start never blocks on the interactive prompt |
| Bot profile | provisioning and restarts reuse the stored profile via `/user` → `/users` → `/_user <id>`; `/_create user` is never sent twice |
| SMP cluster | inherits the binary's built-in dual-stack cluster (example hosts `smp1..8.example.invalid`); override with `BOT_SMP_SERVERS` |
| Credentials | `STUDIO_ADMIN_TOKEN` is read from `.env` (0600) or the environment only — never inlined into the plist or unit file |

## 2. Layout

```
install_ubuntu22.sh        Ubuntu 22.04 installer (native = service user + /opt + systemd / dev = venv only)
install_macos.sh           macOS installer (LaunchDaemon im.popopx.botstudio)
start_macos.sh             everyday macOS launcher (venv, random token, --check/--self-test)
docker-compose.yml         orchestration (loopback publish only, cap_drop + no-new-privileges)
VERSION                    single version source (health, --version, release archive)
scripts/build-release.sh   offline release build (tracked files + manifest + SHA256SUMS)
.github/workflows/         CI: self-test, console build/tests, security scans, drills, layout, container; v* tag release (immutable assets)
console/                   Liquid Glass console sources (React 19 + TypeScript + Vite, glisse@1.0.2)
site/index.html            product site and tutorial
.env.example               configuration template, 30 keys (stand-in, Mac Node, guest portal, reasoner)
official_tools/
  export_bot_bundle.py     offline cold backup: export / list / verify / restore / invite (plain and AES-256-GCM)
  verify_needle_assets.py  SHA-256 manifest checker for the bundled Needle 3 weights
studio/
  app/                     engine sources (see the diagram above)
  assets/models/           bundled model assets: needle3.cact, manifest, config, licence text, notes
  plugins/                 the six built-in plugins
  presets/                 bundled Bot presets (welcome_guide_bot: 21-locale onboarding)
  static/index.html        web console page: classic zero-build SPA + inline glass boot loader
  static/liquid/           built glass bundle (lg-console.js, committed — CI never runs Node)
  tests/fake_popopx_cli.py protocol stand-in used by the self-test
  requirements.txt         pinned dependencies
```

## 3. Installation

### macOS

```bash
./install_macos.sh --check          # diagnostics only, nothing changes
./install_macos.sh --dry-run        # prints every planned action plus the plist
sudo ./install_macos.sh             # installs to /opt/popopx-bot-studio, registers LaunchDaemon
```

For day-to-day work use the launcher (no root; it creates `.venv`, installs
dependencies on demand and writes a random token into `.env` with mode 0600):

```bash
./start_macos.sh                    # 127.0.0.1:8090
./start_macos.sh --check
./start_macos.sh --self-test
```

### Ubuntu 22.04

```bash
sudo ./install_ubuntu22.sh --mode native --check
sudo ./install_ubuntu22.sh --mode native --dry-run
sudo ./install_ubuntu22.sh --mode native
systemctl status popopx-bot-studio
```

`native` creates the `popopx-studio` system user, a Python 3.11 venv and
`/etc/systemd/system/popopx-bot-studio.service` (`Environment=STUDIO_HOST=127.0.0.1`).
The service user's primary group always comes from `--group` (defaulting to `--user`):
`groupadd --system --force` pre-creates it, `useradd --system --gid <group>` uses it, and an
existing user whose primary group differs is converged with `usermod -g` — a matching user is
left alone. `useradd -U/--user-group` is deliberately not used: it creates a group named after
the user and silently bypasses `--group`, after which `Group=` in the unit and the ownership of
the data directory point at a group the service user is not a member of. systemd only checks
that the group exists, so the mismatch produces no error at all. `--check` re-verifies the
primary group, that the group exists in the group database, and the owning group of
`STUDIO_DATA_DIR`, printing the correcting command when they diverge.
`dev` only builds the venv plus `.env` and can run unprivileged. Both installers accept:

| Flag | Effect |
| --- | --- |
| `--dry-run` / `-n` | print all planned actions; no writes, no downloads |
| `--check` | diagnose layout, python, dependencies, `.env` mode, CLI, bind address, service unit, and whether the service user's primary group and the data directory's owning group match `--group` |
| `--uninstall` | remove the service (keeps `.env`, data directory and CLI) |
| `--no-node-download` | do not download `popopx-cli`; Studio then runs in offline-degraded mode |
| `--lan` (macOS) | explicitly bind `0.0.0.0` and set `STUDIO_ALLOW_LAN=1` |

On-demand download: when `/usr/local/bin/popopx-cli` is absent and `--no-node-download`
was not passed, the installer detects OS and CPU architecture, pulls the latest asset
from the `popopx-chat/popopx-chat` GitHub Releases, verifies its SHA-256 and installs it
as `/usr/local/bin/popopx-cli` with mode 755.

Model weights are never part of that download: both installers run
`official_tools/verify_needle_assets.py` against the bundled `studio/assets/models/needle3.*`
(manifest, byte counts, per-file SHA-256, licence text present). `--check` only reports the
problem, while a real install aborts when the check fails — a hand-edited manifest or a truncated
weight file is worse than having no on-device model at all.

### Docker

```bash
docker compose up -d                       # zero config: no .env, no token
docker compose logs studio | head -40     # console URL + one-time admin token
```

Compose publishes on the host loopback only
(`127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`), never publishes the Bot control ports,
mounts the sources read-only and keeps state in the named volume `studio-data` (the
generated `0600` keys and admin token live there, inside the container at
`/var/lib/popopx-studio`). To pin a token or customise ports, copy `.env.example` to `.env`
(`chmod 600`) and `docker compose up -d` again.

## 4. Console and APIs

Console at `http://127.0.0.1:8090/` — served in two skins: the Liquid Glass console by
default, and the classic zero-build console behind `?classic=1` (section 4.1). Both drive the
same APIs: Bot factory (create/start/stop/cold backup),
auto-reply rules, message routing, plugin configuration, message log and the Open API
reference, plus three new panels — **Stand-in robot** (extraction engine and on-device weight
state, a try-a-sentence box, the five tool slots, the per-Bot preference rule editor, peer
pairing, pending proposals, negotiation start, and the full-lifecycle audit trail),
**Guest links** (issue and list one-time links, revoke, fetch the full link on demand,
visit/claim counters) and the **Workflow canvas** (drag-and-connect six node kinds, node
settings, resource allowlist, validate/run/approve and template import/export — no code
required). The admin token comes from `STUDIO_ADMIN_TOKEN`; browsers use the
`studio_token` cookie or the `X-Studio-Token` header.

Admin API, prefix `/api/admin`: `session` `overview` `bots` `bots/{id}` (plus
`qrcode` `qr.png` `send` `contacts` `groups` `rules` `routing` `start` `stop` `restart`)
`rules/{id}` `rules/preview` `routing/{id}` `routing/preview` `plugins` `plugins/{id}`
`presets` `logs` `updates` `backup/export` `backup/import` `backups` `config` `i18n/parity`.

Cross-product task plane (E1–E3): `/api/admin/tasks` (create/list/detail, `stats`,
`outbox`, `outbox/drain`, `sweep`, and per-task `approve` `reject` `revoke` `cancel`
`confirm-cancel` `dispatch`), `/api/admin/nodes` (`register` `discover` `trust`
`heartbeat` `revoke`) and `/api/admin/services` (`trust` `rotate` `revoke`), plus two
signature-verified machine callbacks — `POST /api/pap/v1/tasks/node-callback` and
`POST /api/pap/v1/tasks/suite-callback` (they never read the admin token). Approvals are
Ed25519-bound to the task scope; the Chat confirmation card is `popopx.taskcard.v1` over
the existing `::CB::ppxok/ppxno` channel. The two PAP v1 envelopes remain physically
separate; see `docs/engineering/TASK-LIFECYCLE.md` and the E1/E2/E3 documents.

`qrcode` and `qr.png` return an opaque `https://popopx.chat/i/v1/<Base64URL ciphertext>` invite
link by default (HKDF-SHA256 + ChaCha20-Poly1305, hiding the real SMP node hostnames;
the IKM/salt/info/AAD parameters match `popopx-service-suite`'s
`opaque_invite_codec.py @ a6c1632` byte-for-byte, so clients carry one decryption key; the
codec accepts the same URI-scheme allowlist of `popopx:/`, `popopx://` and `https://`, with
the legacy `smp://` vector kept only as a rejected case); only the collapsed diagnostics block
in the QR dialog and `qr.png?raw=1` reveal the raw `smp://` address.
Failures are separated: an unknown Bot is 404, a Bot without a permanent address is 409, and a
link rejected by the scheme allowlist or the byte cap is 409 as well — the console therefore
still opens the dialog when no image comes back and writes the reason into the raw-diagnostics
drawer instead of showing a blank panel. One measured boundary matters: the codec accepts 2048
bytes of plaintext (aligned with the service suite) while a QR code at version 40 with error
correction Q holds only 1663 bytes, so links in that band "seal but cannot be drawn" — the API
answers 409 with a capacity message, never a 500.

Stand-in admin API, prefix `/api/agent` (same `require_admin` guard): `summary`,
`engine` (GET state / POST switch), `extract` (try a sentence), `prefs/{bot_id}` (GET/POST)
and `prefs/{bot_id}/reset`, `peers` (GET/POST) and `peers/remove`, `proposals` and
`proposals/{id}/decision`, `negotiations` and `negotiate`, `audit`, `guest/links` (GET/POST),
`guest/links/{id}/revoke`, `guest/links/{id}/url` (returns the full link once, nonce-guarded
against replay), `node` (GET) and `node/probe` (POST).

Cross-agent orchestration shares the `/api/agent` prefix (same `require_admin` guard):
`orch` (policy and task snapshot), `orch/grants` (GET/POST), `orch/grants/{id}/toggle`,
`orch/grants/{id}/delete`, `orch/dispatch`, `orch/fanout`, `orch/tasks`, `orch/tasks/{id}`,
`orch/tasks/{id}/cancel` and `orch/replay?correlation_id=`.

Workflow canvas admin API, prefix `/api/admin`: `workflows` (GET list / POST create),
`workflows/template` (sample template), `workflows/templates` (industry template catalog)
and `workflows/templates/{template_id}` with 404 for unknown IDs, `workflows/import`,
`workflows/{id}` (GET/POST/DELETE), `workflows/{id}/validate`, `workflows/{id}/export`,
`workflows/{id}/run`, `workflows/{id}/runs` and `workflows/{id}/runs/{run_id}/decision`.
The graph is plain JSON
(`popopx.workflow.v1`: six node kinds, directed edges, canvas coordinates); saving runs
cycle/self-loop/dangling/reachability validation, tool nodes must clear the
`ExecutionProfile` three-tier allowlist both at save time and at execution time
(default deny), and deliverables only receive `output_guard`-sanitised output.
Schedule negotiation admin API: `schedule` (list), `schedule/start`, `schedule/{id}`,
`schedule/{id}/approve`, `schedule/{id}/decline`, `schedule/{id}/handle` and `schedule/tick`.

Ecosystem calls and self-update admin API, prefix `/api/admin`: `pap/status`, `pap/register`,
`pap/dispatch`, `pap/tasks/{task_id}`, `pap/node/dispatch`, `pap/results`,
`pap/nodes/discover`, `self-update/status`, `self-update/check` and `self-update/apply`.
The machine-facing PAP routes take a signed envelope, not the admin token:
`POST /api/pap/v1/bot/tasks` accepts an inbound task only from a pinned `ECO_TRUSTED_SOURCES`
key, and `POST /api/pap/v1/node/callback` accepts a result only from the pinned node key,
inside a ±120 s window and with single-use `message_id`s. `self-update/apply` requires
`{"confirm": "<current version>"}`; without `UPDATE_RESTART_COMMAND` the swap is refused.
The signed atomic updater adds Operations Center routes `GET /api/admin/ops/update/status`
and `POST /api/admin/ops/update/check|drain|resume|apply|rollback` (each action audited
under `update:<trace_id>`; `apply` drains worker leases first, `rollback` targets the
journal's `from_version`) plus the `popopx-studio update` CLI.

Guest channel (no admin token — the token *is* the credential): `GET /book`,
`GET /book/<token>`, `POST /book/<token>` (submit a time preference) and
`GET /book/<token>/invite.ics` (only serves an .ics once the owner has approved).

Developer API (Telegram-style, prefix `/api/v1`, each method mounted twice: bare path and
`/bot<TOKEN>/…`):

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/getMe` | Bot identity, address, online state |
| POST | `/sendMessage` | direct or group send, quote reply, idempotent `message_id` |
| POST | `/broadcastGroup` | multi-group broadcast with throttling and a failure list |
| POST | `/setWebhook` | register the inbound message callback (https or loopback http only) |
| GET | `/getUpdates` | long-poll the buffered updates (`offset`, `limit≤500`, `timeout≤30s`) |

Inbound webhook delivery: `POST /api/v1/hooks/<bot_id>/<secret>`, claimed by whichever
enabled plugin owns that `secret`.

### 4.1 Liquid Glass console (default) and the classic skin

`/` boots the **Liquid Glass console**: React 19 + TypeScript + Vite on top of `glisse@1.0.2`,
built as one ES2020 module, `studio/static/liquid/lg-console.js`, and served from `/static/liquid/`
by the same Python process. Running it needs no Node.js; CI does run Node (`npm ci && npm test &&
npm run build`) and fails if the committed bundle differs byte-for-byte from its sources, so a
rebuilt bundle has to land in the same commit as its sources.

Three views sit behind the glass segmented toolbar:

- **Dashboard** — Bot cards (`GET /api/admin/bots`, `POST /api/admin/bots/{id}/start|stop|restart`),
  port and event counters, incoming/outgoing message totals, and a `capp_t` chip per Bot that reads
  *Default-deny* while no scope is declared (`GET /api/admin/bots/{id}/scope`).
- **Orchestration** — the grant table and policy limits (hops, concurrency, fanout, timeout window),
  dispatch, the task ledger and correlation replay (`/api/agent/orch`, `orch/grants`,
  `orch/dispatch`, `orch/replay?correlation_id=`, `/api/v1/tasks/…`).
- **Security** — studio configuration, plugin enable/disable, model providers with keys masked to
  the last 4 characters, Bot token rotate/revoke behind a confirmation dialog, and the audit log
  with server-side CSV/JSON export (`/api/admin/config`, `plugins`, `providers`, `tokens/…`,
  `audit-logs`, `audit-logs/export`).

A status capsule under the toolbar shows `host:port`, loopback state, `v<VERSION>` and
`schema v<N>` **read from `/api/admin/overview` and `/api/admin/status`**, so it cannot drift from
what the process reports, plus running/total Bots, message counters and whether `popopx-cli` is
present. Data refreshes on an 8 s interval; the per-Bot scope reads follow the Bot list.

The token is typed once into a glass dialog and exchanged for a session: `POST
/api/admin/session/cookie` with `X-Studio-Token` in the request header answers with an HttpOnly
`studio_token` cookie (`SameSite=Strict`) and a readable `studio_csrf` double-submit token. The
token never enters `localStorage`, `sessionStorage`, the URL or the DOM, and a 401 reopens the
gate. Copy comes from the same server-injected 21-locale catalog (`ar` is the only RTL locale),
resolved as `localStorage` → `navigator.languages` → catalog fallback; the only storage key either
console writes is `popopx.locale`. Nothing leaves the origin: React, glisse and every style are
inlined, the aurora backdrop is painted on a `<canvas>` rather than loaded as an image, the page
carries `referrer: no-referrer`, and `studio/static/index.html` contains no external `src`/`href`.

**The classic skin is not deleted.** Both skins live in the same document: the inline `lg-boot`
script sets `?classic=1` opt-out, hides the classic markup only while the bundle is mounted, and
reverts to `?classic=1` on its own if the bundle has not mounted within 6 seconds. The panels the
glass views have not absorbed yet — the auto-reply rule editor, message routing, message log, the
Open API reference page, the stand-in robot panel, guest links, the workflow canvas and cold backup —
are reached there.

Build: `cd console && npm ci && npm run build` (`tsc --noEmit && vite build`, `base: "/static/liquid/"`,
dynamic imports inlined, no sourcemap). `process.env.NODE_ENV` is pinned in `vite define` because
glisse reads it at runtime and a browser bundle has no `process` object.

## 5. The stand-in robot (24/7)

Each inbound message is split in two halves: **the small on-device model only extracts intent,
the large model only writes wording**, and no calendar change happens until the owner approves.

### 5.1 Extraction engine and dual-engine routing

- `needle3_runtime.py` loads `Cactus-Compute/needle3` (`needle3.cact`, 33.7 MiB, 121 M parameters,
  engine 3.1.0) and produces one of five tool calls in milliseconds: `calendar.get_availability`,
  `calendar.propose_create`, `calendar.propose_reschedule`, `calendar.propose_cancel`,
  `workspace.summarize_file`. All five tool functions are **read-only echo stubs** (`TOOL_STUBS`):
  they record arguments for the layer above, never write a calendar and never read file contents.
- Weights are loaded from the in-repo path only after `needle_assets.ensure_weights()` passes the
  SHA-256 gate — **no model is ever downloaded at runtime**. The manifest and the re-fetch recipe are
  in `studio/assets/models/needle3.manifest.json`; verify independently with
  `python3 official_tools/verify_needle_assets.py` (both installers and `--check` run it, and an
  install aborts if it fails).
- No C runtime, missing SDK, a failed checksum or a load error all degrade to the built-in
  **deterministic extractor**: Chinese and English patterns for booking, asking availability,
  rescheduling, cancelling and summarising, plus relative dates (tomorrow, Thursday, next week),
  clock times (3 pm, 15:00), durations (half an hour, 45 min) and timezone hints. The clock comes
  in through `hints={"now": …}`, so self-test results never depend on the day they run. The engine
  identity, the degradation reason and the call counters are all exposed via `status()`; extraction
  never raises into the caller. Measured here on the fallback path, 2400 mixed sentences: median
  0.05 ms per message — the same figure `extract()` reports as `latency_ms`.
- `reasoner_bridge.py` writes the copy: Ollama native (`/api/generate`, `/api/chat`) and
  OpenAI-compatible (`/v1/chat/completions`) dialects are normalised from the URL. The system prompt
  forbids adding, changing or guessing any time, date, timezone, duration, name or place, and
  forbids claiming the calendar was written. Every failure (disabled, illegal address, timeout,
  non-200, no copy field) falls back to an `agent_copy` template with the reason recorded, non-200
  counts as an error too, and outbound error text always goes through `redact()` — both key-name
  shapes (`Authorization: Bearer …`, `"api_key": "…"`, `REASONER_API_KEY='…'`, bare `key=…`) and
  token shapes (`sk-`, `ghp_`, `xoxb-`, …). Plaintext `http` is loopback-only, remote endpoints must
  be `https`, and userinfo in the URL is refused.
- Availability and persistence come from the Mac Node; when it is unreachable the runtime reads the
  masked local `calendar_cache`, which stores slots only — never titles.

### 5.2 Per-Bot preference rules

Rules live in `<STUDIO_DATA_DIR>/bots/<bot_id>/agent/preferences.json` (dir `0700`, file `0600`,
one per Bot, never shared). A `version` that disagrees with the code is refused and replaced by the
defaults, and that rescue is recorded. Editable sections: `working_hours` (weekdays and
start/end, where `end` may be `24:00`), `buffers` (pre/post meeting buffers, which only clamp
against the working-hours bounds), `blocked_periods` (fixed blocks, judged against the raw
candidate span), `keywords.boost/block` with `match_fields`, `meeting` (default duration, maximum
duration, minimum gap), `negotiation` and `copy`. Hard limits: `require_owner_approval` must stay
`true` — only the owner taps the final confirmation and no rule can override that; at most 40
keywords per list, blocked-period ids up to 24 characters, durations and buffers bounded. Every
rejected candidate returns a readable reason ("Thursday is not a working day", "with buffers this
falls outside 09:00-18:00 (needs 10:00-11:00 ±15/10 min)", "hits the blocked period \"lunch\"",
"that slot is in the past", "a slot spanning days needs the owner's own confirmation"), and those
reasons go to the audit log instead of being swallowed.

### 5.3 Confirmation card and local persistence

Mobile and desktop render the `::POPOPX_ECO::` dynamic confirmation card (codec rules in
`eco_cards.py`, sharing the client constraints of the `::CB::` inbound frame). The owner taps
confirm → the orchestration layer calls `mac_node_bridge.MacNodeBridge.approve` (strict loopback
`http://127.0.0.1:18920` or `http://localhost:18920`, carrying `X-PPX-Token`; non-loopback hosts
are rejected in `load_settings()`) → the proposal becomes `approved` in the ledger → both sides get
an RFC 5545 invite generated by `ics.py`. Restart and cold-restore revival are idempotent.

### 5.4 Channel A: encrypted A2A negotiation

Frame format `::POPOPX_A2A::<base64url(json)>.<base64url(hmac-sha256)>`, signed with the **peer
session key** (the SMP channel already has one), verified with `hmac.compare_digest` plus a version,
a time window and nonce replay protection. "Masked candidate slots only" is enforced structurally by
three independent gates: `mask_slots` rebuilds each slot through a whitelist projection (only
`start/end/tz/free/ref` can survive; a `title` pushed from upstream does not), `encode_frame` walks
the payload before signing and refuses to send if any `FORBIDDEN_KEYS` name appears, and
`intersect_slots` works purely in absolute epochs — wall-clock text never enters the arithmetic, so
timezone and DST errors are not representable. The state machine `open → converged/rejected/expired/
aborted` lives on `a2a_negotiations`, every transition writes one audit row whose detail may contain
only ids, counters and reason codes, and `converged` produces **one `pending` proposal and writes not
a single byte to the calendar**. Rescheduling is an explicit `counter` re-open (the old proposal
becomes `superseded`); `expired/rejected/aborted` rows can never be revived.

The same privacy discipline ships in a standalone Bot-side two-party scheduling engine
(`schedule_negotiator.py`, open protocol `popopx.schedule.negotiate.v1`, fully interoperable
with the phone app and the Mac Node): the state machine
`propose_slots → counter_slots → consensus_reached → confirmed / declined` persists to
`schedule_negotiations` and `schedule_events`, with single-use nonces against replay. Representing
its owner it auto-answers bookings, comparing the configured free rules and re-countering with a
recomputed intersection on conflict. Outbound payloads carry only masked UTC start/end timestamps
and timezone labels (frame-body key whitelist, forbidden-key gate, plus zero-leak assertions on
titles, bodies, e-mails and venues in the self-test); once consensus is reached it pushes an
Approval Card, and **both parties must sign a receipt before `confirmed`** — a one-sided approval
never touches the calendar.

### 5.5 Channel B: zero-install guest booking

The owner mints `<base>/book/<one_time_token>`: a self-verifying HMAC token carrying only
`{v,lid,iat,exp,mus,dur}` — the owner's identity and calendar never enter the token. Opening it runs
signature → version → expiry → revocation → visit budget → claim, and the visit counter is a
one-shot check-and-set inside a `threading.Lock` (two concurrent coroutines would otherwise both
pass the budget check). The budget is `min(token mus, max_uses in the ledger)`: raising the stored
number afterwards cannot revive a spent single-use token, and tightening it takes effect immediately,
as does revocation (status is re-read on every request, no authorisation is cached). The visitor
writes a time preference, the portal asks the injected availability source for **masked** free slots
(if it returns nothing it says so honestly rather than inventing slots), and once a single slot
converges it stores a `pending` proposal with `source="guest"` and pushes the `::POPOPX_ECO::` card
to the owner. Before that approval, `GET /book/<token>/invite.ics` serves nothing. The `VEVENT`
contains only a meeting-room link or a "POPOPX Chat call" note — never the owner's real address,
name, e-mail or full schedule. The page is self-contained HTML: no session, no cookie, no
`<script>`, no external reference, visitor input HTML-escaped, the form posts to `action=""`, and
all 21 locales ship with identical placeholders, and the Arabic page is rendered with `dir="rtl"`.

### 5.6 Channel C: in-process multi-agent task orchestration

One Bot's capabilities can be lent to another under an explicit policy, but only inside the
Studio process and only through the five read-only projections in `orchestrator_local.py`
(`reply.compose`, `router.plan`, `calendar.availability`, `workspace.summarize`,
`ledger.profile`) — no extra listening port, no direct SMP connection, no other Bot's ledger rows.

* **Default deny**: a dispatch needs an `(origin, target, capability)` row in
  `agent_task_grants`, otherwise it is refused with `no_grant`. `target` accepts a `*` wildcard,
  but the wildcard still has to be created explicitly and can be disabled or deleted at any time.
* **Budgets**: 3 hops (the `parent_id` ancestry walk refuses cycles), 32 concurrent tasks,
  a 0.5–300 s per-task timeout enforced by `asyncio.wait_for`, and fan-out targets deduplicated
  to at most 8, run under `shield(gather(...))` so one failure never discards the other results.
* **11-state lifecycle**: `created → authorized → scheduled → allocated → running →
  awaiting_user → completed → workspace_cleanup`, plus the failure-side terminals `failed`,
  `cancelled` and `refused`. The stored status only says *where* a task stopped; the derived
  `outcome` answers *how it ended* (`succeeded` / `failed` / `cancelled` / `pending`). Every
  success settles on `workspace_cleanup`, every terminal state runs the workspace-cleanup
  callback synchronously, and the outcome is `cleanup_detail` — a failing cleanup is recorded
  but never re-judges the result. The wired stack points it at the Mac Node
  `task-scratch/<task_id>` directory.
* **Execution profile**: each Bot carries an `ExecutionProfile` (`agent_runtime.py`, normalised
  by `orchestrator.normalize_profile`): compute (preferred node, `process|sandbox` isolation,
  0.5–300 s runtime cap), privacy (`zero_retention|ephemeral|user_owned` retention plus whether
  memory writes need approval) and permission allow-lists (files/browser/network). A profile can
  only tighten, never loosen: effective timeout is the smaller of grant and profile;
  `zero_retention` replaces the result with `{"redacted": true}` before persistence and
  `ephemeral` purges the result body at cleanup with a `;result_purged` marker. Unknown enums,
  out-of-range numbers and truthy strings fall back to the conservative defaults.
* **Approval gate**: when a grant sets `require_approval` or the target profile sets
  `memory_write_approval`, the task stops at `awaiting_user` after `running` and keeps holding
  its concurrency budget. The owner's approval resumes it in place; a decline lands on
  `cancelled/declined`, and a parked task can also be cancelled outright. Approval is an *extra*
  human gate, never a bypass: a task without a grant row is refused with `no_grant` before it can
  ever wait.
* **Task cards**: every task message carries two layers. The first line is the standard
  `::POPOPX_ECO::` `sc` card with a top-level `task` extension (protocol
  `popopx.agent.task.v1`) and fully localised `fields/actions` as the fallback — progress bar,
  approval with its permission scope (approve/reject), multi-select choice card and result
  summary carrying the `retention_mode` label. The second line is the native
  `::POPOPX_AGENT::v1::` frame (`popopx.agent.task.v1`), whose four kinds — progress,
  approval, choice and result — new clients render directly; old clients never see the second
  line and keep rendering the first exactly as before. Approve/reject/option taps from new
  clients send a `::POPOPX_AGENT_RCPT::v1::` Ed25519-signed receipt
  (`popopx.agent.receipt.v1`); Studio verifies the signature and passes through the same
  approval gate, while the legacy `::CB::ppxok_<task_id>` / `::CB::ppxno_<task_id>` /
  `::CB::ppxalt_<task_id>.<option>` callbacks stay supported. Update frames carry only
  `m:"u"` and never repeat the visible body.
* **Task API**: the console and clients share four stable endpoints — `POST /api/v1/tasks`,
  `GET /api/v1/tasks/{task_id}` (row plus children), `POST /api/v1/tasks/{task_id}/approve` and
  `POST /api/v1/tasks/{task_id}/cancel`. They all use the same auth and the same ledger, and a
  policy refusal is `200 + refused row`, not an HTTP error.
* **Audit and replay**: every dispatch writes a row into `agent_tasks` with a `correlation_id`,
  elapsed time, a result summary and the refusal reason. Children inherit the parent's
  correlation id, so `orch/replay` rebuilds the whole tree and the console's orchestration panel
  draws it. Hard deleting a Bot retires its grants and tasks, and the projections immediately
  report `unknown_target`.
* **Scrubbing**: anything reaching `agent_tasks.detail` or the audit text passes shape-based
  redaction first (`sk-…`, `Bearer …`, `key: …`, URLs, multi-label hostnames), including executor
  exception text, so node hostnames never leak into logs.

### 5.7 New configuration keys

| Key | Default | Purpose |
| --- | --- | --- |
| `AGENT_ENABLED` | `1` | master switch for the stand-in (off = messages keep using the existing rules/router/plugin chain) |
| `REASONER_ENABLED` | `0` | let the large model write the copy; off means everything comes from `agent_copy` templates |
| `REASONER_BASE_URL` | empty | reasoner endpoint; plaintext http only for loopback, https required remotely |
| `REASONER_MODEL` | empty | model name (same field in both dialects) |
| `REASONER_API_KEY` | empty | request header only, masked on read and write, never logged or prompted |
| `REASONER_TIMEOUT_SECONDS` | `20.0` | per-request timeout |
| `MAC_NODE_ENABLED` | `0` | enable the Mac Node bridge (availability reads and approval persistence) |
| `MAC_NODE_URL` | `http://127.0.0.1:18920` | only `127.0.0.1` / `localhost` are accepted |
| `MAC_NODE_TOKEN` | empty | sent as the `X-PPX-Token` header |
| `MAC_NODE_TIMEOUT_SECONDS` | `8.0` | bridge timeout |
| `GUEST_ENABLED` | `1` | guest portal switch |
| `GUEST_SECRET` | empty | HMAC key for the links; without it no link can be minted |
| `GUEST_PUBLIC_BASE_URL` | empty | externally reachable base URL (required behind a reverse proxy) |
| `GUEST_DEFAULT_TTL_HOURS` | `72` | default lifetime of a one-time link |
| `AGENT_MEETING_BASE_URL` | empty | base of the meeting-room link written into the .ics |

## 6. Built-in plugins

| plugin_id | Priority | Scope | Function |
| --- | --- | --- | --- |
| `welcome_guide` | 20 | message | official onboarding guide (the `welcome_guide_bot` preset): pushes a `popopx.agent.task.v1` three-way choice card on first contact and answers offline with a personal invite code, a 10-second burn-after-reading demo, and a no-phone-number privacy card; zero LLM key, no message body stored, enabled only on the preset Bot |
| `personal_agent` | 30 | message | the 24/7 stand-in: hands inbound messages to Needle 3 for intent extraction, filters slots through the per-Bot preference rules, and produces proposals plus the `::POPOPX_ECO::` card (see section 5) |
| `webhook_relay` | 40 | message | pushes external monitoring alerts from `POST /api/v1/hooks/<bot>/<secret>` to groups/contacts, and relays inbound messages to the Bot's `webhook_url` |
| `auto_reply` | 60 | message | keyword and command auto-reply, nested command menus, scheduled announcements (rules live in the plugin config, editable in the UI) |
| `msg_router` | 65 | message | cross-chat routing: opens a ticket from a customer's direct chat into a group, replies in the group with the ticket number to hand it back |
| `llm_bridge` | 80 | message | OpenAI-compatible `/chat/completions` bridge with custom base URL, key, model, system prompt and per-session context memory |

Bus discipline: one module in `studio/plugins/` exposes `StudioPlugin` subclasses. Every
lifecycle call and dispatch is wrapped, counted and logged — a raising plugin only
increments `errors` and writes one `status="error"` log line, it can never take the gateway
down. Plugins run in ascending `priority` order and the first `handled=True` result stops
the chain. `password` fields are masked as `********` on both read and write paths.

## 7. Internationalisation

- 21 locales: the 18 iOS-aligned ones (`en, zh-Hans, zh-Hant, ja, bg, cs, de, es, fi, fr, hu,
  it, nl, pl, ru, th, tr, uk`) plus the web-only Brazilian Portuguese `pt-BR`, Korean `ko` and
  Arabic `ar`; `pt` / `pt-PT` resolve to `pt-BR`, `ko-KR` / `ar-EG` collapse to their base
  language, and any missing entry falls back to `en`.
- Arabic is the only RTL locale: the root element gets `dir="rtl"` and `lang="ar"`, and the
  other 20 locales restore `dir="ltr"`. Sidebar, drawer, badge and table spacing use logical
  properties (`margin-inline`, `padding-inline`, `inset-inline`) so the browser mirrors the
  layout without hard-coded left/right overrides.
- Technical values stay LTR: `127.0.0.1:8090`, control ports `5230–5299`, `/api/agent/orch*`
  routes, SQLite status fields, SHA-256 hashes and terminal blocks carry `dir="ltr"` plus
  `unicode-bidi:isolate` (or `direction:ltr`), so the bidi algorithm cannot reorder them under
  Arabic.
- Zero build: the structured JSON catalog is inlined at render time
  (`__I18N_CATALOG_JSON__`); the front-end dictionary engine combines `localStorage` with
  `navigator.languages`, and the top switcher changes language without a reload and persists
  the choice.
- FastAPI fills each Bot's default welcome template according to its `default_locale`,
  expanding placeholders such as `{bot_name}`.
- The `i18n` self-test group asserts that every locale's key set matches `en` exactly, that
  placeholders never drift and that no entry is empty; `/api/admin/i18n/parity` exposes the
  same check at runtime.
- The stand-in keeps its own catalog: 22 kinds × 21 locales in `agent_copy.py`, gated by
  `agent_copy.assert_catalog()` on four invariants — identical key sets, identical placeholder
  sets, numbers that come from facts rather than from the translation, and script families (a
  Han character inside a Hungarian sentence is a copy-paste accident the placeholder check cannot
  see). The guest page requires the same 21-locale parity with matching placeholders.
- A skippable browser check covers narrow screens and RTL:
  `node studio/tests/narrow_layout_check.mjs` walks all 21 locales on the site and on `/` — which
  boots the glass console — at 320px, asserting no horizontal overflow, correct `dir`/`lang` and
  persisted choice. Its `direction:ltr` + `unicode-bidi:isolate` check reads the classic markup,
  which the glass page keeps in the same document but hides, so it does not cover the `.lg-*` fields.
- The glass console reads the same catalog through the `#i18n-catalog` JSON block, so it adds no
  second translation table. Its stylesheet keeps direction in logical properties
  (`margin-inline-end`, `padding-inline-end`) with no left/right margins or paddings; the only
  physical offset is the toast's symmetric `left: 50%` + `translateX(-50%)` centering, which does
  not flip, and `dir`/`lang` on the root element follow the selected locale.

## 8. Offline cold backup

```bash
cd studio
../.venv/bin/python ../official_tools/export_bot_bundle.py list
../.venv/bin/python ../official_tools/export_bot_bundle.py invite --bot <id> --qr /secure/invite.png
../.venv/bin/python ../official_tools/export_bot_bundle.py export --bot <id> --out /secure/backups
../.venv/bin/python ../official_tools/export_bot_bundle.py verify /secure/backups/<name>.botbundle
../.venv/bin/python ../official_tools/export_bot_bundle.py restore --bundle <file> --data-dir <new-dir>
```

`list` and `invite` only emit the opaque `https://popopx.chat/i/v1/<Base64URL ciphertext>`
invite link by default; `--raw` / `--raw-links` expose the raw `smp://` address and SMP
server list for advanced diagnostics.

Artifacts are `.botbundle` (gzip tar) plus the sidecar `<name>.botbundle.json`; with
`--passphrase` (or `--passphrase-stdin`) you get an AES-256-GCM package (magic `PBSB`).
The per-member SHA-256 list inside the manifest is self-referential — only the sidecar's
`payload_sha256` can anchor it, so **a missing sidecar fails verification**.
Restore is idempotent: reply rules upsert on `(bot_id, trigger_type, pattern)`, routing
rules are deduplicated by content signature, and a Bot at the same address reuses the
existing ledger row; `--replace-rules` means "wipe the target's extra rules". Restored
`cli-data` files are clamped to `0600` (`run-cli.sh` keeps its executable bit).

Exit codes: `0` ok / `1` runtime error / `2` usage error / `3` Bot not found /
`4` Bot deleted / `5` destination not writable / `6` corrupt or failed verification /
`7` passphrase problem / `8` ledger write failure.

## 9. Capability scopes (capp_t) and offline releases

### 9.1 capp_t — narrowing a delegated token to an explicit scope

`capp_t` is a comma-separated allowlist of `domain:action:target_pattern` grants
(≤ 2048 chars, ≤ 32 grants):

```
file:read:/workspace/*            # read-only workspace
net:https:api.telegram.org        # https to that host only (*.telegram.org works)
im:send:telegram                  # external sends via Telegram only
command:exec:git *                # git subcommands only
calendar:write:*                  # coarse action wildcard
*:*:*                             # explicit full authority (same as no scope)
```

- Domains and actions: `file:read|write`, `net:http|https`, `im:read|send`,
  `command:exec`, `plugin:event|hook`, `calendar:read|write`, `workflow:run`,
  `config:write`, `memory:write`, `agent:dispatch`. Targets are matched after
  canonicalisation (realpath, lowercase host, IM platform prefix); a `net` grant's action
  must equal the URL scheme.
- **The scope is a ceiling, not an incremental deny list**: the profile and the three-level
  resource allowlists decide first, then the scope intersects. Profile allowlists, a one-time
  `resource_gate` signature and plugin priority can never revive an out-of-scope call; blocked
  calls return `scope_violation`, and the tool loop terminates without creating an approval card.
- Invalid declarations fail closed (unknown domain/action, relative paths, `..`, shell
  metacharacters, length and grant caps). At runtime a broken declaration becomes
  `invalid:<code>` and is treated as a denial, never as “no scope”.
- The token scope lives in `bots.capability_scope` and is managed through
  `GET|PUT /api/admin/bots/{bot_id}/scope` (writes audited as `token.scope.update`).
  `run(..., capp_t=...)` adds a session scope; both are intersected.
- Violation audits (`capability.scope_violation`) carry only the capability, `domain:action`
  and Bot id — never paths, commands or chat bodies. Deployments without `capp_t` are unchanged.

### 9.2 Version and automated release archive

- The root `VERSION` (semver, starting at `1.0.0`) is the single source: `/api/health`,
  `/healthz`, `/api/admin/status` and `python3 -m app.main --version` all read it.
- `scripts/build-release.sh [--out DIR]` collects tracked files through `git ls-files` only,
  excluding `.git/`, Python caches, `.venv`, `node_modules`, `.env`, keys, live SQLite files
  and every untracked file. It emits `popopx-bot-studio-<VERSION>.tar.gz`,
  `BUILD-MANIFEST.json` (`popopx.release.manifest.v1`: version / commit / describe / dirty /
  file count / bytes) and `SHA256SUMS.txt`, then self-checks required files, forbidden
  entries and the archived `VERSION`.
- `.github/workflows/release.yml` runs on `v*` tags: full self-test with count gates, then
  tag == `v$(cat VERSION)` and `GITHUB_SHA` checks, the build plus `sha256sum -c`, Ed25519
  signing of `SHA256SUMS.txt` and the archive (fail-closed: a missing
  `RELEASE_SIGNING_KEY` secret aborts the job), a verify-before-publish step, and finally
  `gh release create` with five assets (archive, `SHA256SUMS.txt`, `BUILD-MANIFEST.json`
  and the two detached signatures). The signing public key is printed to the run summary
  for operators to pin in `UPDATE_PUBKEY`.
- Release flow: bump `VERSION` → commit → `git tag v1.2.3` → `git push origin main --tags`.
  Existing releases are immutable: re-running the tag compares the published assets and
  body and fails on any difference.

```bash
scripts/build-release.sh --out /tmp/release
ls -l /tmp/release   # tar.gz + BUILD-MANIFEST.json + SHA256SUMS.txt
```

## 10. Self-test

```bash
cd studio
../.venv/bin/python -m app.main --self-test                 # everything
../.venv/bin/python -m app.main --self-test --group bundle  # one group
../.venv/bin/python -m app.main --check                     # config/permissions/deps only
```

| Group | Assertions | Coverage |
| --- | --- | --- |
| `config` | 62 | environment parsing, loopback constraint, permission warnings, illegal Mac Node/reasoner endpoints |
| `database` | 110 | ledger CRUD, migrations v1..v17, soft delete, plugin config, proposal/negotiation/guest tables, workflow and schedule tables |
| `agent_ledger` | 153 | proposal and negotiation state persistence, audit writes, availability cache, idempotency, plus the v7 11-state task rows and the row-by-row v6 mapping (11-state vocabulary, derived `outcome`, `timeout` error-code backfill) |
| `ws_protocol` | 103 | line-protocol frames, command grammar, probe commands and error-frame wake-ups, errors and timeouts |
| `supervisor` | 86 | port allocation, isolated dirs, wrapper and first-launch profile name, reconnect backoff |
| `provisioning` | 76 | Bot creation, `/_address`, name and avatar retention, restart and cold-restore idempotency |
| `rules` | 60 | exact/prefix/regex/default matching and priority |
| `router` | 78 | keyword routing, ticket ids, templates and cooldown |
| `gateway` | 94 | inbound pipeline, plugin dispatch, update buffer |
| `plugins` | 114 | discovery, lifecycle, masking, isolation and counters (including `personal_agent` and the preset-only `welcome_guide`) |
| `presets` | 594 | `welcome_guide_bot` preset strict validation (policy red lines, 21 locales × 23 copy keys, placeholder parity), offline choice cards for all 21 locales, the three `::CB::` callbacks and Ed25519 signed receipts, `zero_retention` gateway redaction with a full-retention control Bot, `/_send ttl` pass-through, and the `GET /api/admin/presets` + preset-branch `POST /api/admin/bots` flow |
| `open_api` | 119 | five methods, auth, idempotency, long polling, webhook |
| `web_admin` | 152 | console routes, CSRF/cookie, authorisation and audit |
| `i18n` | 444 | 21-locale completeness, RTL metadata, negotiation, welcome text, page injection |
| `web_live` | 60 | real ASGI lifecycle, WebSocket, cold-backup round trip, privacy QR |
| `invite_codec` | 121 | HKDF/ChaCha20 standard vectors, the service-suite key and codec parameters matched byte-for-byte, the two cross-repo vectors re-sealed over sanitised example hosts, the `URI_SCHEMES` allowlist (the legacy `smp://` vector is rejected on both decode and encode), `/i/v1/` path-host checks, random nonce, no plaintext leak, tamper rejection |
| `orchestration` | 406 | in-process cross-agent dispatch gates (default-deny, hop budget, cycle guard, concurrency), the 11-state lifecycle and derived `outcome`, the approval gate (approve-resume/decline/parked cancel), execution profiles (clamping, zero-retention/`ephemeral`, the three-level resource allowlists with legacy-key compatibility, profile-source degradation), workspace-cleanup callbacks (mapping/raising/non-mapping, refusal side included), timeout circuit-breaker, exception scrubbing, sub-agent result sanitization before persistence, result aggregation and partial success, cancellation, replay and task tree, `task_stats`, the four `/api/v1/tasks` endpoints, plus the five projections (profile/reply.compose/router/calendar mask/workspace.summarize) exercised on a real assembled stack rather than stubs |
| `qrcode_diag` | 129 | `/qrcode` and `/qr.png` envelope separation for 404/409/401, the 2048-byte codec cap against the 1663-byte QR capacity boundary, per-call nonce, `contact_address` fallback, `box` clamping, 0700/0600 on-disk modes, and the console drawer's assembly order (clear stale state -> request -> 409 still opens the drawer) |
| `bundle` | 281 | export/verify/tamper/cross-ledger migration/idempotency, CLI `invite` and `--raw-links` |
| `eco_cards` | 89 | `::POPOPX_ECO::` card and `::CB::` receipt codec, rejection of out-of-contract fields |
| `ics` | 65 | RFC 5545 escaping, UTC instants, UID/DUMPSTAMP, durations and day-spanning events |
| `install` | 288 | script syntax and flags, dry runs, service-user primary group vs `--group` (including a stubbed real run of `create_service_user`), loopback and zero-bundling, bundled-weight manifest check, no stubs |
| `mac_node` | 201 | strict loopback and SSRF blocking, `X-PPX-Token`, status/availability/approve, timeouts and degradation |
| `a2a` | 223 | masked projection, the `FORBIDDEN_KEYS` gate, HMAC signing and replay, timezone intersection, state machine |
| `guest_portal` | 598 | token issue/verify/expiry/revocation/visit budget, concurrent claims, masked availability, the .ics gate, page escaping and RTL |
| `agent_engine` | 6108 | Needle 3 extraction and the deterministic fallback, the weight SHA-256 gate, preference rules, 22 kinds × 21 locales of copy, the four task-card payloads with dedupe/callbacks, reasoner degradation, secret hygiene |
| `agent_console` | 396 | `/api/agent/*` and `/book/*` routes, auth, panel data shapes (execution profile and task sections included), 21-locale strings |
| `security` | 172 | tool-output stripping of zero-width/ANSI/bidi layers, neutralization of forged `::POPOPX_SYS::` / `::POPOPX_AGENT::` / `::CB::` frames, untrusted boundaries and truncation budgets, recursive structured cleaning; file/command/domain allowlists (traversal, symlinks, shell metacharacters, URL userinfo and wildcard semantics), out-of-scope requests turned into approval cards, Ed25519/HMAC verification with single-use consumption, expiry and pending caps, SHA-256-only audit; deliverable scan/staging/manifest re-hash, result-card file metadata and manifest hash, post-delivery cleanup under `zero_retention`, and refusal to send hash-mismatched files |
| `workflow` | 62 | graph validation (cycles, self-loops, dangling nodes, missing trigger/output, unreachable nodes), save and load echo, updates persisting graph and profile together, `ExecutionProfile` default-deny and allowlisted pass (both at save and at run), approval pause and resume, topology-ordered run trace, template export/import with identical digests, and the industry template catalog (exactly two DAGs, implemented kinds only, runnable by default, 401/400/404 and import-through-API) |
| `schedule_negotiate` | 82 | the `popopx.schedule.negotiate.v1` state machine (propose/counter/consensus/confirmed/declined), conflict recomputation and intersection, zero-leak masked payloads (title/body/e-mail/venue, re-signed tamper rejection), and the both-party dual-sign closure |
| `im_bridge` | 200 | inbound verification for Telegram's secret token, WhatsApp `X-Hub-Signature-256`, and WeCom SHA1/AES-CBC plus URL verification; forged-frame/zero-width/boundary-escape sanitization; zero sends without approval, unsigned `::CB::` taps refused, single-use HMAC/Ed25519 release, tampered bodies and replayed receipts rejected; no plaintext credentials in admin views, approval cards or audit logs, and 0600 on-disk config |
| `governance` | 92 | the unified capability gate's per-tool tiers (unknown/write/sensitive denied by default, deny list wins, three-level resource allowlists, single-use `resource_gate` release, loopback network exception); the plugin bus blocks before execution with empty-body denial logs and counters while unrelated plugins keep working; scheduled announcements and runtime cards/receipts are authorized before their direct send as well; Needle intent recognition stays separate from Dispatcher authorization (denials keep the extraction audit and send nothing); rotated/revoked tokens are rejected on the very next request; admin audit covers Bot create/update/delete, plugin config, resource allowlists, workflow saves and token operations, storing field names only and exporting no plaintext secrets, profile values or chat bodies |
| `agent_tooling` | 221 | controlled multi-step loop: allowlisted reads run automatically, forged frames/zero-width are stripped and the output is wrapped in an untrusted boundary, writes/external sends park for single-use HMAC or Ed25519 receipts with signer TOFU, denial/timeout/explicit red-line termination and a step cap; multi-provider registry: AES-GCM at rest, `****` + last 4, 5xx failover with secret-free audit, loopback/domain probe policy; incrementing version snapshots with audited rollback; correlation replay with zero plaintext and JSON export; field-encryption legacy migration and fail-closed bad ciphertext |
| `capability_scope` | 102 | capp_t grammar and canonicalisation, fail-closed validation (unknown domain/action, relative paths, `..`, shell metacharacters, length and grant caps), Dispatcher intersection semantics (profile allowlists and `resource_gate` can never revive an out-of-scope call), hard block in the tool loop with no approval card, session scope intersected with the stored scope, resume rejected after the scope was tightened while parked, invalid `capp_t` refused before a run starts, and violation audits carrying only capability and `domain:action` |
| `release_packaging` | 72 | `VERSION` semver validation and fallback, matching versions from `/api/health` `/healthz` `/api/admin/status` with schema 17, the scope admin routes (401/404/400, canonicalisation, clearing, audit field names), release-script syntax and exec bit, tracked-files-only archive (untracked sentinel, `prompt.md`, caches, keys and database files excluded), manifest file count equal to the archived file count, `SHA256SUMS` re-checked with hashlib, archived VERSION matching the root |
| `hardening` | 148 | P0 hardening on real routes and ledger: query-token policy, CSRF, credential encryption at rest, identity boundaries and A2A audit |
| `p1_hardening` | 305 | P1 hardening on real implementations: Docker non-root/loopback/bundling static contract, ReDoS-safe regex, cron grammar, path sandboxing, command execution limits, SSRF blocking, crash-safe SQLite, tool isolation, approval security and guest portal boundaries |
| `p2_engineering` | 173 | P2 engineering: sliding-window rate limiting (real 429 + `Retry-After`), tool/workflow reliability, module facades and API contract checks |
| `p3_engineering` | 200 | P3 engineering: multi-stage container contract, config hardening (masking, production secrets), `/health` `/ready` semantics, real CLI backup/restore roundtrip with 0600/integrity/retention/downgrade refusal, audit operator fingerprint and workflow/tool audit rows, and the documentation/community contracts (runbook, plugins/IM, ecosystem boundaries, PAP unblock criteria, manual interop script, issue templates, release notes) |
| `pap_eco` | 223 | Service Suite PAP v1 vectors byte-for-byte (canonical JSON, signing preimage, Ed25519, §4.1 signature), envelope rejection codes, URL policy, injected-transport register/dispatch/task/callback; Mac Node `field=value` signing body, 12-key task envelope, pinned-key callback with ±120 s/replay/result whitelist; mDNS wire decoding (compression pointers, malformed packets) and the dispatcher's nonce single-use, 0600 pending/result files and audit field names; admin/machine route auth and rejection paths |
| `auto_update` | 225 | semver/pre-release ordering, `SHA256SUMS` shape, detached signature rotation/tamper, URL allowlist with ≤4 validated redirects, tar extraction attacks (absolute/`..`/links/devices/wrong prefix/VERSION and manifest mismatches, setuid stripped), check/prepare failures that clean staging, two-rename apply with preserved `.env/.venv/var/dist`, restart-failure rollback, every `recover_on_start` phase, and the real `sign-release-asset.py` CLI (0600 keygen, refuse-overwrite, env seed, verify/tamper/wrong key) |
| `task_lifecycle` | 63 | illegal transitions and terminal locks (rejected/expired/revoked never re-enter the run chain), idempotency keys, Ed25519-bound approvals (wrong seed/tampered scope/wrong target set/expired/revoked/single-use), transactional outbox with offline retry and backoff, callback idempotency, and a zero-plaintext audit sweep over every ledger column |
| `eco_adapters` | 71 | mDNS candidates stay `DISCOVERED` until a fingerprint-pinned trust, SSRF re-checks before dispatch, PAP Node envelope/callback verification with ±120 s window and persistent nonces, Service Suite data minimization (body keys refused, secrets masked, traversal refs refused) plus key rotation/revocation, and task cards with `::CB::ppxok/ppxno` approval receipts |
| `platform_runtime` | 87 | the executor contract exercised end-to-end with `LocalExecutor` plus injected-transport remote fakes (remote receipts are never counted as success, `supports_cancel=False` is reported honestly; provider/mcp/plugin are registered production implementations not driven against real services here), the 16-state task authority, dispatch payload delivery, single consumption of one-time approvals, idempotent duplicate submits, job lease/heartbeat/exponential backoff/max attempts/DLQ/crash recovery, real cancellation with late-result reconciliation, persisted rate limits that survive a restart, and persisted nonce replay rejection across orchestrator instances |
| `workflow_engine_v2` | 89 | draft → immutable published → rollback, runs record version/inputs/outputs/executor/duration/errors/`trace_id`, per-node records keyed by `(run,node,attempt)`, serial/parallel/condition/bounded loop/subworkflow/data mapping, retry/fallback/catch, approval pause and checkpoint resume, cron bucket dedupe and event triggers, and `tool_denied` instead of `workflow_crashed` |
| `tool_registry` | 50 | unified tool schema (permissions, timeout, risk level, version), per-Bot grant intersection, file and domain scopes resolved fail-closed, quota and sliding-window rate limits, encrypted per-Bot secret vault with cross-Bot denial, and Ed25519-signed execution receipts |
| `ops_center` | 81 | the six panels' data shapes (Bot Fleet, Workflow Monitor, Task Center, Integration Center, Security Center, Resource Center), `trace` lookup by `trace_id`/`task_id`/`correlation_id`, adapter enabled/configured/reachable shown truthfully, one-shot probe and toggle semantics, and 401/422 boundaries |
| `signed_update` | 380 | `release-manifest.json` schema/signature matrix (pass, tamper, wrong key, garbage, every invalid field), trusted-key env/builtin resolution and fingerprints, manual/security_only/auto policy decisions, two-directory layout bootstrap/stage/activate/rollback/cleanup with foreign-symlink and permission refusals, 0600 journal merge semantics, worker drain wait/timeout with timeout audit and claim blocking, physical DB backup (exact name, 0600, integrity, reuse, corrupt-backup refusal), network tamper matrix (sums/manifest/archive/BUILD-MANIFEST signatures, version/sha drift, traversal, redirects, staging cleanup), rollout success plus health-failure database restore and start/stop/backup failures, service apply/rollback journaling with spawn-failure recovery, the ops-center update API (auth, confirm, grace, trace timeline, 503 without updater) and the real CLI (`status --json`, `apply` without `--yes` refused) |
| `quickstart` | 121 | zero-config bootstrap on a fresh data dir (one-time high-entropy admin token persisted 0600 and reused idempotently, field/eco key generation, strict mode that generates nothing and never writes a token file), the five seed templates, cold start reaching the admin API with the generated token, template-bound `builtin_starter` answers (intent, sources, readable fallback), Bot creation with persona/tools/published workflow, the connect URI (`popopx://bot/…?fp=sha256:…&pap=…`) with a square QR matrix, and the Live Playground approval loop (pending binding, approve and reject, no pending approval afterwards) |
| `setup_wizard` | 131 | `/setup` state machine on real routes: loopback-without-forwarded-headers skips the credential while proxies/remote peers must present the current token (401 + rate limit), the three modes (loopback / `tunnel` / `domain`) with domain/host/port validation and weak-password refusal, config precedence (process env > wizard-managed `studio.env` > repo `.env`), atomic 0600 writes of `studio.env` + `admin.token` + `setup.state.json` (commit point last), the permanent re-install lock (second POST `403 setup_already_completed`, files byte-identical, `GET /setup` → 302) and live token rotation without a restart, the external-config refusal (`403 setup_requires_external_config` for production / strict secrets / explicit tokens), the bilingual seven-step Cloudflare Tunnel guide with port/domain interpolation, and the `install.sh` contract (`bash -n`, `--help`, `--check`, `--dry-run` with no side effects, `--port` bounds) plus the wizard page's offline-only asset and copy-button guarantees |
| total | **14564** | 50/50 groups, 0 failures, exit code 0 |

## 11. Operations and security notes

- The admin token is the only gate: keep the bind on loopback, or put a TLS reverse proxy
  in front. `--lan` is an explicitly auditable decision.
- `.env` must be `0600` and `STUDIO_DATA_DIR` must be `0700`; both `--check` and startup warn.
- Soft-deleted Bots keep their name and control port; the detail endpoint returns
  `status:"deleted"` rather than 404.
- Protect backup directories yourself — a cold bundle contains Bot identity material.
- Never use the non-existent `/address` or `/auto_accept` commands; addresses and incognito
  handling go through `/_address 1` and `/_address_settings 1 {...}`, keeping
  `acceptIncognito` at `false` so the Bot retains its own name and avatar.
- Profile ownership is decided by the `/users` list, never by error wording: `/user` may answer
  with a `noActiveUser` error frame *or* an `activeUser` frame carrying `user: null`, and both
  shapes must fall back to `/users` plus `/_user <id>` to reactivate the stored profile. While a
  profile exists, `/_create user` is never sent (`CreateActiveUser` answers `userExists`), and
  renaming a Bot never silently overwrites the existing card.
- A restored cold backup brings its own profile, so `boot()` after a Studio restart and a
  Web-side restart of the same Bot must both reuse it. `--user-display-name` is injected on the
  first launch of an empty cli-data only: keeping it resident would turn "rename this Bot" into
  "the CLI never starts again".
- Stand-in data is not in the cold bundle: `export_bot_bundle.py` packs `cli-data/` plus the rules
  in the ledger, so `agent/preferences.json` needs its own backup. It is `0700`/`0600` like
  cli-data, but losing it means reconfiguring.
- **A guest link is the credential**: whoever holds `/book/<token>` can spend one visit slot. Share
  it over a private or encrypted channel and revoke it when done. Rotating `GUEST_SECRET`
  invalidates every outstanding link immediately — that is the intent, not a bug.
- After rotating `MAC_NODE_TOKEN`, update `.env` too, or every `approve` fails; a failing bridge
  only degrades to template copy and logs `approve_failed`, so the calendar is never silently
  corrupted, but the proposal stays `pending`.
- A2A adds no new root of trust: only an already-paired peer can write into that SMP queue, so the
  signing key is the peer session key. Negotiation audit rows carry ids, counters and reason codes
  only — never copy or titles.
- To keep the stand-in fully offline: `REASONER_ENABLED=0` makes all copy come from the 21-locale
  templates and the chain touches no network. With `MAC_NODE_ENABLED=0` the persistence and
  availability reads fall back to the masked local cache, and the card flow still works.

## 12. Licence

AGPL-3.0-only, see `LICENSE`. No `popopx-chat` binary is distributed from this repository.

Bundled third-party model asset: `studio/assets/models/needle3.cact` and its
`config-needle3.json` are Needle 3 weights from Cactus-Compute, SHA-256
`c9d915eca282ed42d1a09b143b592adb4cc6744ffe2d294adf5cfc5548170c38` (35,335,380 bytes), licensed
under **Apache-2.0**; the text is `studio/assets/models/LICENSE-needle3.txt` (SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`). Attribution as recorded in the
manifest: *Needle 3 weights (c) Cactus Compute, Apache License 2.0. Not authored or endorsed by the
POPOPX project.* The file ships with this repository and is never fetched at runtime; deleting
`studio/assets/models/needle3.cact` leaves Studio working — `needle_assets` fails the check and the
runtime uses its deterministic extractor instead (section 5.1), it simply stops using the on-device
model.

Contact: [chat@popopx.chat](mailto:chat@popopx.chat) · [https://popopx.chat](https://popopx.chat)
