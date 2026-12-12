# API 认证说明

Studio 只有一个管理凭证 `STUDIO_ADMIN_TOKEN`（见
[`ENVIRONMENT.md`](./ENVIRONMENT.md)）。没有用户注册、没有第二个角色；所有
`/api/admin/*` 路由都经过同一套校验。

## 1. 三种凭证来源

| 来源 | 用法 | 说明 |
| --- | --- | --- |
| 请求头 | `X-Studio-Token: <token>` | 控制台与官方脚本默认方式。 |
| Bearer | `Authorization: Bearer <token>` | 等价；按固定优先级在 `X-Studio-Token` 之后。 |
| 会话 Cookie | `POST /api/admin/session/cookie` 换取 | HttpOnly `studio_token`，`SameSite=Strict`，8 小时。 |
| 查询串 | `?token=<token>` | **默认拒绝**；仅 `STUDIO_ALLOW_QUERY_TOKEN=1` 的历史兼容模式接受并返回弃用告警头。 |

浏览器控制台先调用 `POST /api/admin/session/cookie`（需带请求头凭证），响应含
`csrf_token`、`expires_in`、`secure`、`same_site`，并设置两个 Cookie：
HttpOnly 的 `studio_token` 与可读的 `studio_csrf`。此后：

- 读请求（GET）只需 Cookie；
- 状态修改请求（POST/PUT/PATCH/DELETE）必须：
  1. `Origin`（或 `Referer`）与请求 `Host` 同源；
  2. 请求头 `X-CSRF-Token` 与 `studio_csrf` Cookie 完全一致。

  任一不满足返回 `csrf_failed`。退出登录：`DELETE /api/admin/session/cookie`。

两套浏览器控制台（玻璃与 `?classic=1`）都只在换取请求的 `X-Studio-Token` 头里携带令牌：
不写入 `localStorage`/`sessionStorage`/URL/DOM，唯一持久化的键是语言偏好 `popopx.locale`；
管理 API 基址固定为同源 `location.origin`，不读取任何外部 Base。`Secure` Cookie 仅在
请求经 HTTPS（或反代给出 `X-Forwarded-Proto: https`）时设置。

## 2. 失败响应

认证依赖层（FastAPI `HTTPException`）：

```json
{"detail": {"ok": false, "error_code": 401,
            "description": "缺少或错误的 STUDIO_ADMIN_TOKEN"}}
```

业务层错误（统一封套，`main.fail(...)` / `errors.py`）：

```json
{"ok": false, "error_code": 400, "error": "可选原因码",
 "description": "面向操作者的说明", "request_id": "req_..."}
```

- 每个响应都带 `X-Request-ID`；可在日志里按它定位。
- 校验错误不会回显请求体原文；堆栈只在服务端 `text` 日志里。
- 认证失败限流：每来源 IP 每窗口 20 次（可配），超限 `429` +

  ```http
  Retry-After: <秒，≥1>
  ```

  超限请求不会延长窗口。
- 限流计数为**进程内**滑动窗口：多 worker/多实例各自计数，不是分布式配额。

## 3. 其他入口的鉴权

| 入口 | 凭证 |
| --- | --- |
| Open API `/api/v1/*`（部分写操作） | 与管理员相同的令牌头；能力范围 `capp_t` 另行约束。 |
| PAP 管理路由 `/api/admin/pap/*`、`/api/admin/self-update/*` | 与管理令牌相同（Cookie 会话需 CSRF）；`self-update/apply` 额外要求 `confirm` 等于当前 `VERSION`，不一致返回 `409 confirm_mismatch`。 |
| 运维中心 `/ops`、`/api/admin/ops/panels`、`/api/admin/ops/trace`、`/api/admin/ops/adapters`、`/api/admin/ops/adapters/probe`、`/api/admin/ops/adapters/toggle` | 与管理令牌相同（Cookie 会话需 CSRF）；面板只读聚合，`probe` 发一次带超时的只读探测并记录在该适配器上。 |
| 签名更新 `/api/admin/ops/update/status`、`/api/admin/ops/update/check|drain|resume|apply|rollback` | 与管理令牌相同；`apply` 要求 `confirm` 等于当前 `VERSION`，`rollback` 的 `to` 必须等于 journal 的 `from_version`；每次动作以 `trace_id` 写审计，未配置更新器时返回 `503 update_unavailable`。见 [SELF-UPDATE](./SELF-UPDATE.md) §10。 |
| PAP 机器路由 `POST /api/pap/v1/bot/tasks`、`POST /api/pap/v1/node/callback` | **不读管理令牌**：信封 Ed25519 签名对钉钥自证（±120 s 时间窗、nonce 单次消费、结果白名单），另外每平台+IP 限流与 1 MiB 报文上限；信任模型见 [PAP-V1](./PAP-V1.md)。 |
| 入站 Webhook `/hooks/<bot_id>/<secret>` | 每插件独立共享密钥（URL 内的 secret），另有每平台+Bot+IP 限流；平台签名（Telegram secret token、WhatsApp `X-Hub-Signature-256`、企业微信 SHA1/AES-CBC）在插件内验。 |
| 访客预约 `/book/<token>` | 一次性令牌（HMAC 签名、可撤销、有次数预算）；不需要管理员令牌。 |
| 健康探针 | `/healthz`、`/health`、`/api/health`、`/ready` 无鉴权，但只返回最小状态，不含路径/Secret。 |

## 4. 凭证轮换

- 管理令牌通过环境变量/`.env` 替换后重启生效；旧令牌立即失效，没有内存残留。
- Bot 级令牌：`POST /api/admin/tokens/<bot_id>/rotate`、`.../revoke`（管理令牌），
  轮换/吊销记录进审计（只记动作与字段名），下一请求即生效。
- 会话 Cookie 只是管理令牌的载体：轮换管理令牌后，旧 Cookie 随之失效。

## 5. 调用示例

```bash
TOKEN="$(grep '^STUDIO_ADMIN_TOKEN=' .env | cut -d= -f2-)"
curl -s -H "X-Studio-Token: $TOKEN" http://127.0.0.1:8090/api/admin/status
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8090/api/admin/overview

# 浏览器会话（Cookie 写入 curl 的 cookie jar）
curl -s -c jar.txt -H "X-Studio-Token: $TOKEN" \
     -X POST http://127.0.0.1:8090/api/admin/session/cookie
CSRF="$(awk '$6=="studio_csrf"{print $7}' jar.txt)"
curl -s -b jar.txt -H "X-CSRF-Token: $CSRF" -H "Origin: http://127.0.0.1:8090" \
     -H 'Content-Type: application/json' -d '{}' \
     http://127.0.0.1:8090/api/admin/bots/<bot_id>/restart
```

## 6. 常见状态码

| 码 | 含义 |
| --- | --- |
| `401` | 缺少/错误令牌（含 Cookie 失效）。 |
| `403` | 已认证但缺能力（`capp_t`/画像白名单/审批未放行）。 |
| `409` | 状态冲突（工作流不在待审批态、审批已过期等）。 |
| `429` | 认证失败或 Webhook 限流；看 `Retry-After`。 |
| `503` | 关键依赖不可用（如 `/ready` 的数据库/schema 检查）。 |
