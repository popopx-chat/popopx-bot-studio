# Popopx Bot Studio — Phase 1（P0）加固报告

- 日期：2026-12-07
- 基线提交：`4b857d4`（tag `v1.1.0`），见 `docs/audit/BASELINE.md`
- 工作区：`main`；未跟踪文件 `prompt.md`、`1207upprompt.md`、`docs/readme-liquid-glass-draft.md`
  仍属用户，未改动。本阶段改动尚未提交、未推送。
- 约束遵循：不推倒重写、不删除既有能力/数据、不伪造测试结果、不降低断言强度。

## 0. 门禁（已执行）

```
cd studio && ../.venv/bin/python -m app.main --self-test
合计 12318 条断言，36/36 组，0 条失败，用时 23.4s
自检分组 36/36 组，断言 12318 条，失败 0 条
退出码 0
```

- 新增第 36 组 `hardening`（148 条断言，全部为本阶段 P0 语义）。
- `.github/workflows/ci.yml` 与 `release.yml` 的计数门禁已同步重钉为
  `合计 12318 条断言，36/36 组` / `自检分组 36/36 组，断言 12318 条`
  （同提交重钉，未放宽任何检查）。
- 说明：自检输出中的一条 `RuntimeError: p0-secret-internal-message` 堆栈是
  **刻意**的 500 封套探针（临时子应用 `/boom`），属于预期输出，不影响通过。
- 本组断言 148 条的分布见第 7 节逐项对照。

## 1. P0-01 URL Query Token 认证移除（已实施）

改动：

- `studio/app/main.py` `request_token()`：查询串 `?token=` 默认**不**参与认证；
  仅 `STUDIO_ALLOW_QUERY_TOKEN=1` 的显式兼容模式接受，并把来源写入
  `request.state.auth_source`（header / bearer / query / cookie）。
- 兼容模式每次命中都返回 `Deprecation: true` 与 `Warning: 299 ...` 头（不回显令牌），
  启动时输出弃用警告（`config.py`）。
- `STUDIO_ENV=production` 时弱/缺失 `STUDIO_ADMIN_TOKEN` 直接拒绝启动（`config.py`）。
- 凭证优先级固定：`X-Studio-Token` 头 → `Authorization: Bearer` → 查询串（仅开关）→ Cookie。

测试（已执行，均在第 36 组）：

- 查询串令牌被 401 拒绝；拒绝响应不回显令牌；默认设置 `allow_query_token == False`。
- 请求头与 Bearer 正常；错误令牌 401 且不泄露期望值。
- 显式开关生效、启动弃用警告存在、兼容模式下响应带 `Deprecation`/`Warning` 头、
  会话如实标注 `auth_source=query`。
- Cookie 会话正常工作（GET 无 CSRF 要求）。
- **WebSocket**：本应用没有任何入站 WebSocket 路由（断言路由表为空）；CLI 的
  WebSocket 是**出站**控制通道，不经 HTTP 认证面，故 P0-01 的 WS 要求不适用。
- 令牌不进日志/错误响应：见第 5 节（结构与脱敏断言）。

测试与任务书对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| Query Token 被拒绝 | 已执行 | `hardening:query-token` 401 断言 |
| Authorization Header 正常工作 | 已执行 | header/bearer 200 断言 |
| 合法 Cookie 正常工作 | 已执行 | `auth_source=cookie` 200 断言 |
| 无效 Token 被拒绝 | 已执行 | 401 断言 |
| 过期 Token 被拒绝 | 部分映射 | 管理/Open API 令牌为静态共享密钥、无 TTL（设计如此，加 TTL 会破坏兼容）；**访客令牌过期**已由既有第 68 条断言覆盖：过期链接 410 + 状态改写（`guest_portal` 组）；A2A 帧过期在第 4 节 |
| Token 不出现在日志中 | 已执行 | JSON/text 日志抓取断言（第 5 节） |
| Token 不出现在错误响应中 | 已执行 | 401/403/422/500 均断言不回显 |
| WebSocket 不能绕过 HTTP 策略 | 已执行（空面） | 路由表无 `APIWebSocketRoute` 断言 |

## 2. P0-02 CSRF 全面防护（已实施）

改动（`studio/app/main.py`）：

- 新增 `POST /api/admin/session/cookie`：用请求头凭证换取 HttpOnly `studio_token`
  Cookie + 非 HttpOnly `studio_csrf` Cookie（可控 JS 读取用于双重提交）；
  `SameSite=strict`、`Max-Age=8h`、HTTPS（含 `X-Forwarded-Proto`）下自动 `Secure`。
- 新增 `DELETE /api/admin/session/cookie`：登出并清除两个 Cookie。
- `require_admin()`：当凭证来源为 Cookie 且方法属于
  `POST/PUT/PATCH/DELETE` 时，强制校验
  ① `Origin`（缺失则回退 `Referer`）netloc 与请求 `Host` 完全一致；
  ② `studio_csrf` Cookie 与 `X-CSRF-Token` 头常量时间相等。
  失败抛 `AuthorizationError(error="csrf_failed")` → 403 统一封套。
- 请求头/Bearer 凭证免 CSRF（浏览器无法跨站伪造自定义头）——这是明确记录的认证策略。
- 新增 `SecurityHeadersMiddleware`：`nosniff` / `X-Frame-Options: DENY` / `no-referrer`；
  不引入 CORS（同源部署）。
- GET 路由不做状态修改（测试断言 GET 不能触发签发/创建）。

测试（已执行）：

- 跨站 Origin POST → 403 `csrf_failed`，原因点明「不一致」；两个失败请求均未落库。
- 缺失 Origin/Referer → 403；缺失 CSRF Cookie → 403「双重提交」；
  双重提交不匹配 → 403「不匹配」。
- 同源 + 正确 CSRF → 200 且真实创建；无 Origin 时同源 Referer → 200；跨站 Referer → 403。
- 请求头/Bearer 状态修改 → 200（免 CSRF 策略）。
- 403 响应不回显 CSRF 令牌、带 `request_id` 且与 `X-Request-ID` 响应头一致。
- Set-Cookie 属性：凭证 Cookie `HttpOnly` + `SameSite=strict`；CSRF Cookie 非 HttpOnly；
  HTTP 下无 `Secure`，HTTPS（`base_url=https://`）下声明 `secure=True` 且属性含 `Secure`。
- 登出：返回清 Cookie（`Max-Age=0`）且之后 Cookie 会话 401。
- GET 不改变状态：`GET /session/cookie` 405；带写意图参数的 GET 仍走只读列表，
  Bot 数量前后不变。

## 3. P0-03 敏感凭证保护（已实施）

现状：`field_crypto`（AES-256-GCM、HKDF 派生、随机 12B nonce、用途绑定 AAD）此前只覆盖
`bots.webhook_secret` 与 `model_providers.api_key`。本阶段补齐：

- **Bot Token**（Schema v13）：`bots.bot_token` 改存密文；新增 `bots.bot_token_hash`
  = HMAC-SHA256 等值查询指纹（独立 HKDF 派生 `lookup-hmac-sha256`，不可逆推明文）。
  `get_bot_by_token` 指纹优先、旧明文行回退全表比对，兼容未加密历史库。
- **Plugin Config 整包**：`plugin_configs.config` 的 JSON 字符串整体加密；
  Hook 密钥等内嵌字段随之封存。
- **Guest Portal Token**（Schema v14）：`guest_links.token` 改存密文；
  `token_hash` + 部分唯一索引（`WHERE token_hash != ''`）保持「重复令牌拒绝」语义，
  且历史明文行不阻塞建索引。
- 读路径：全部 `_decode_*` 解密还原；解密失败 fail-closed（`LedgerError` 安全提示，
  不输出密文/密钥）；指纹列一律从 API 响应与导出包中剔除。
- `seal_legacy_secrets()`：对 webhook/bot/plugin/provider/guest 五类旧行
  「解密→按各自 purpose 重加密→补指纹」，幂等；无法解密的历史行跳过并保留原值，
  不删除任何数据。启动时与 `attach_field_cipher` 时调用。
- 密钥不硬编码：主密钥来自 `studio.key`（0600）或环境变量（既有机制）。
- 日志/异常/错误响应脱敏：`logging_utils.scrub` + `register_known_secrets`（第 5 节）。

测试（已执行）：

- 加密正确性：四类（bot/webhook/plugin/provider）+ guest 落盘均 `enc:v1:` 封套，
  读接口还原明文；指纹 64 位十六进制且不出现在 get/list 响应。
- 错误密钥测试（既有 `field_crypto` 组断言）+ 本组迁移测试使用独立主密钥。
- 篡改密文：既有 `field_crypto` 断言 GCM 认证失败；本组 A2A 部分另证帧篡改被拒。
- Nonce 唯一性：既有 `field_crypto` 断言两次加密 nonce 不同。
- 历史迁移：无密钥库写入明文 → 挂载密钥 → `sealed >= 4`、五类行全部升级、
  旧令牌仍可按明文反查、重复执行返回 0（幂等）。
- 轮换/失效：Bot 令牌轮换后旧令牌查无、新令牌可查。
- 日志脱敏：已知密钥字面替换、`Bearer`/`sk-` 形状脱敏、JSON 整行不含密钥（第 5 节）。

**已知偏差（明示）**：已认证的管理 API 仍返回 `bot_token` / `webhook_secret` 明文
（旧控制台「复制令牌」与 Open API 行为依赖此契约），访客完整链接仍由管理员逐条查看。
即「静态存储加密 + 日志/错误脱敏 + 指纹查询」已达成，但「API 响应永不出现明文凭证」
未逐字满足——为满足更高优先级的「不允许破坏兼容性」而保留，特此披露。
后续如需彻底去掉，应作为破坏性版本变更（控制台改为「仅首次可见」）单独评审。

## 4. P0-04 身份认证与权限边界统一（已实施测试矩阵）

既有机制：管理面 `require_admin`、Open API `require_bot`（令牌决定 Bot 身份）、
访客门户 HMAC 链接、`CapabilityDispatcher` 逐工具验权（插件/编排/运行时）、
A2A 帧验签。本阶段补**跨身份矩阵**（第 36 组 `hardening:identity`）：

| 凭证 \ 入口 | 管理面 | Open API（own） | Open API（他人路径） | 访客门户 |
|---|---|---|---|---|
| 无凭证 | 401 ✅ | 401 ✅ | 401 ✅ | 拒绝页 ✅ |
| 管理令牌 | 200 ✅ | 401 ✅ | 401 ✅ | 拒绝页 ✅ |
| Bot 令牌（header/bearer） | 401 ✅ | 200 ✅ | 401 ✅ | — |
| 访客令牌（header/query/cookie） | 401 ✅ | — | — | 200 仅访客页 ✅ |
| 伪造/错误令牌 | 401 ✅ | 401 ✅ | — | 非 200 ✅ |

- Bot 面不回显 `bot_token`；访客页不泄露管理令牌；拒绝页不回显提交的令牌。
- Bot 面 401 文案不点名「管理令牌」（避免身份探测提示）。
- 任务书 P0-04 第 5/6/7 条（不得信任客户端 Bot ID/文件路径/Agent 身份）由
  `capability_scope`（102 条）、`governance`（91 条）、`security`（172 条）组既有断言
  持续覆盖；跨 Bot 访问由 Open API 令牌绑定主页路径强制（`/bot<token>/…`），
  矩阵中含「管理令牌嵌路径」拒绝断言。

## 5. 统一错误封套 + 结构化日志（P0 相关部分，已实施）

- 新增 `studio/app/errors.py`：`StudioError` → `{ok:false, error_code, error, description, request_id}`；
  `RequestValidationError` → 422 `invalid_request`，`problems` 只含 `loc`/`msg`（不回显原始输入）；
  未捕获异常 → 500 `internal`（无堆栈/异常正文，`request_id` 供关联）。
  既有 `HTTPException(detail={...})` 形状**刻意不动**（兼容旧前端）。
- 新增 `studio/app/logging_utils.py`：contextvars 携带 `request_id`/`trace_id`；
  `STUDIO_LOG_FORMAT=json` 输出单行 JSON（字段白名单）；统一 `scrub` 脱敏
  （已知密钥 + `Bearer`/`sk-`/KV 形状）；纯 ASGI 访问日志只记 method/path/状态/耗时，
  **不记查询串/请求头/请求体**；`X-Request-ID` 合法（8–96 安全字符）则沿用、否则替换
  `req_[0-9a-f]{16}` 并回写响应头；`request_id`/`trace_id` 写入 `scope["state"]`
  （错误处理器据此回填封套）。
- `cmd_serve` 启动时把管理令牌/Reasoner Key/Mac Node 令牌注册为已知密钥。

测试（已执行）：封套键集、422 稳定错误串、不回显输入、`request_id` 与响应头一致；
500 无异常正文/无堆栈；日志三项脱敏；访问日志只记 path、无查询串/令牌；
合法/非法 `X-Request-ID` 行为。

## 6. P0-05 A2A 通信安全（补强审计 + 测试）

既有 `a2a.py` 已实现 HMAC-SHA256 + 常量时间比较 + 时间窗/过期 + nonce 防重放 +
发送方/接收方双向校验。本阶段补：

- 认证失败的审计落账（`negotiation_audit`，stage=`a2a`）：覆盖签名错误、缺签名、
  过期、重放、冒名发送方；跨 Bot 接管尝试在攻击者名下留痕；
  审计 JSON **不含**原始帧、会话密钥、竞品密钥材料。
- 测试（已执行，固定时钟 + 真 `Negotiator` 状态机）：错误签名、缺失签名、过期帧、
  篡改帧体、首帧接受、重放被拒、冒名发送方被拒、跨 Bot 协商 `accepted=False`
  且攻击者名下零提案、协商结果不回显密钥。

## 7. 第 36 组断言分布（148 条）

| `t.section` 区块 | 条数（按调用点实测） | 覆盖 |
|---|---|---|
| `hardening:query-token` | 8 | P0-01 默认拒绝/兼容开关/弃用头/来源标注 |
| `hardening:csrf` | 40 | P0-02 Cookie 属性/Origin/Referer/双重提交/免 CSRF 策略/登出/GET 无副作用/WS 空面 |
| `hardening:secret-storage` | 23 | P0-03 五类加密落盘/指纹查询/响应剔除/轮换 |
| `hardening:legacy-migration` | 10 | P0-03 历史明文封存/反查/幂等 |
| `hardening:identity-boundary` | 18 | P0-04 跨身份矩阵 |
| `hardening:a2a-audit` | 20 | P0-05 失败审计 + 状态机 |
| `hardening:logging` | 19 | 脱敏/JSON 白名单/访问日志/request id |
| `hardening:errors` | 10 | 422/500 统一封套 |
| 合计 | **148** | 与门禁 `hardening 148 条` 一致 |

## 8. 变更文件

| 文件 | 说明 |
|---|---|
| `studio/app/main.py` | 凭证来源标注、查询串开关、CSRF、Cookie 会话/登出、安全头、弃用中间件、错误处理器/请求上下文装配 |
| `studio/app/config.py` | `STUDIO_ENV`/`STUDIO_ALLOW_QUERY_TOKEN`/`STUDIO_AUTH_FAILURE_LIMIT`/`STUDIO_LOG_FORMAT`、生产弱令牌拒绝启动 |
| `studio/app/database.py` | Schema v13/v14 迁移、五类凭证封存、指纹查询、幂等迁移 |
| `studio/app/field_crypto.py` | `derive_lookup_key` + `FieldCipher.fingerprint`（用途绑定 HMAC） |
| `studio/app/errors.py`（新） | 统一错误封套与异常处理器 |
| `studio/app/logging_utils.py`（新） | 结构化日志、脱敏、request/trace 上下文、访问日志中间件 |
| `studio/app/selftest_hardening.py`（新） | 第 36 组 148 条断言 |
| `studio/app/selftest.py` | 注册第 36 组；查询串旧断言改写为「默认拒绝 + 显式开关」；schema 期望推进到 14 |
| `studio/app/selftest_release.py`、`selftest_tooling.py` | schema 版本期望 13→14 |
| `.env.example` | 四个新开关的说明与默认值 |
| `.github/workflows/ci.yml`、`release.yml` | 计数门禁重钉 36/36、12318 |

## 9. 兼容性与迁移

- Schema v12→v14 均为**纯增量**：两条 `ALTER TABLE ADD COLUMN` + 索引/部分唯一索引，
  不删列不改列、不动旧数据；无密钥挂载的旧库保持明文行为（访客/测试路径不受影响）。
- 明文历史行在挂载密钥后自动封存（幂等）；解密失败的行保留原值不删除，
  读路径 fail-closed 并给出安全提示。
- 回退注意：一旦封存，移除密钥文件会令加密列不可读（设计如此）；升级前建议冷备
  `studio.db`（P3 将提供整库备份命令）。
- 查询串认证回退：`STUDIO_ALLOW_QUERY_TOKEN=1`（默认 0）。
- CSRF 只影响「Cookie 认证 + 状态修改」组合；控制台始终用请求头，不受影响。

## 10. 未执行 / BLOCKED（不得视为通过）

| 项 | 状态 | 原因 |
|---|---|---|
| 真浏览器 Cookie+CSRF 端到端 | 未执行 | 本阶段验证在 TestClient 内完成；无头浏览器走查在 Phase 5 统一做 |
| 真实 popopx-cli 进程联调 | BLOCKED | 本机无 `/usr/local/bin/popopx-cli` |
| A2A 真实网络对端互通 | 未执行 | 需另一实例；本组用真状态机 + 固定时钟离线验证 |
| Docker 构建 | BLOCKED | 本机无 Docker（Phase 2 处理） |
| CI 两腿（3.11/3.12）实跑 | 未执行 | 未推送；门禁字符串已按实测计数重钉，推送后以远端 run 为准 |
| 管理令牌/Open API 令牌过期 | 设计不适用 | 静态共享密钥；如需 TTL 需单独评审破坏性变更 |

## 11. 遗留与下一阶段衔接

- `STUDIO_AUTH_FAILURE_LIMIT` 配置项已随本阶段落地（校验 + 文档 + `.env.example`），
  **限流执行**在 Phase 3（P2-04 `rate_limit.py`）接入；本报告不声称限流已生效。
- Phase 2（P1）：Docker 非 root、ReDoS、Cron、文件路径、命令执行、SSRF、DB 备份、
  工具隔离、审批、访客门户矩阵 → `docs/audit/P1-REPORT.md`。
