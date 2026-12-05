# Changelog

Notable changes to POPOPX Bot Studio, kept in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
order under [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The root `VERSION` file is the
single source of the version, and `.github/workflows/release.yml` refuses a tag that does not equal
`v$(cat VERSION)`.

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

[1.1.0]: https://github.com/popopx-chat/popopx-bot-studio/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/popopx-chat/popopx-bot-studio/releases/tag/v1.0.0
