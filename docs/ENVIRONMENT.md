# 环境变量说明

配置只有一个入口：进程环境变量，或仓库根 `.env`（`cp .env.example .env &&
chmod 600 .env`）。解析顺序：真实环境变量优先，其次 `.env`；`STUDIO_ENV_FILE`
可显式指定其它文件。启动时 `--check` 会打印最终生效值（不打印 Secret）与权限告警。

约定：`STUDIO_*` 是控制面配置；`BOT_*`/`CLI_*` 影响下发给 `popopx-cli` 的参数；
`AGENT_*`/`GUEST_*`/`MAC_NODE_*`/`REASONER_*`/`NEEDLE3_*` 是可选能力。
取值 `1/true/yes/on`（不区分大小写）视为真；整数/浮点越界或不可解析会**直接拒绝启动**。

## 1. 网络与鉴权

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `STUDIO_HOST` | `127.0.0.1` | 监听地址。非回环地址且未设 `STUDIO_ALLOW_LAN=1` 时拒绝启动。 |
| `STUDIO_PORT` | `8090` | 管理后台/Open API 端口（1–65535）。 |
| `STUDIO_ALLOW_LAN` | `0` | 唯一允许非回环监听的显式开关。 |
| `STUDIO_ADMIN_TOKEN` | 空 | 唯一管理凭证。空 = 管理路由全部 401。`STUDIO_ENV=production` 时必须是 ≥16 字符的非弱值。 |
| `STUDIO_ENV` | `development` | `development` / `test` / `production`。production 强制弱令牌校验。 |
| `STUDIO_ALLOW_QUERY_TOKEN` | `0` | 历史兼容开关：为 1 时接受 `?token=`（带弃用告警头）。默认只认请求头/Cookie。 |
| `STUDIO_AUTH_FAILURE_LIMIT` | `20` | 认证失败限流上限（每来源 IP / 窗口）；`0` 关闭。 |
| `STUDIO_AUTH_FAILURE_WINDOW` | `300` | 认证失败窗口（秒，正整数）。 |
| `STUDIO_WEBHOOK_RATE_LIMIT` | `300` | 入站 IM Webhook 限流（每平台+Bot+IP）；`0` 关闭。 |
| `STUDIO_WEBHOOK_RATE_WINDOW` | `60` | Webhook 窗口（秒，正整数）。 |
| `STUDIO_ENV_FILE` | 空 | 显式 `.env` 路径；不设时从 `studio/app` 向上查找仓库根，其次 cwd。 |

浏览器会话没有独立开关：`POST /api/admin/session/cookie` 换取的是 8 小时有效的
HttpOnly `studio_token`（`SameSite=Strict`）与可读 `studio_csrf`，有效期是代码常量
（`COOKIE_SESSION_MAX_AGE`），不读环境变量；`Secure` 由请求协议（或反代
`X-Forwarded-Proto`）决定。详见 [`API-AUTH.md`](./API-AUTH.md)。

## 2. 数据、日志与备份

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `STUDIO_DATA_DIR` | `<repo>/var/studio` | 数据根：`studio.db`、`studio.state.json`、`studio.key`、`backups/`、`bots/`。权限应为 `0700`。 |
| `STUDIO_LOG_FORMAT` | `text` | `text` 可读；`json` 单行结构化（含 request_id/trace_id、白名单字段）。 |
| `STUDIO_BACKUP_KEEP` | `20` | `--backup` 后只保留最新 N 份 `backup-*.db`；`0` 停用清理；绝不删除 `*.pre-restore-*`。 |
| `STUDIO_LOCALE` | `en` | 控制台默认语种；不在 21 语种列表内时回退并告警。 |

## 3. popopx-cli 与 Bot 端口

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `CLI_BIN_PATH` | `/usr/local/bin/popopx-cli` | CLI 路径；缺失时离线降级并告警。仓库/镜像不含二进制。 |
| `BOT_WS_PORT_BASE` | `5230` | 每个 Bot 的本地控制 WebSocket 端口起点。 |
| `BOT_WS_PORT_MAX` | `5299` | 端口上限；必须 ≥ 起点，超出即「端口耗尽」。 |
| `BOT_SMP_SERVERS` | 空 | 覆写 SMP 中继集群（空格/逗号分隔）；空 = 继承 CLI 内置集群。 |

## 4. 替身机器人 / Needle 3

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `AGENT_ENABLED` | `1` | 意图路由总开关；关闭时完全退回规则/插件链路。 |
| `NEEDLE3_ASSET_DIR` | 空 | 内置权重目录（默认 `studio/assets/models`，随仓库内置）。 |
| `NEEDLE3_TIMEOUT_SECONDS` | `2.0` | 单次意图抽取上限（0.05–120 秒），超时走确定性回退。 |

## 5. 大模型 Provider

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `REASONER_ENABLED` | `0` | 话术生成开关；关闭或失败时使用模板文案。 |
| `REASONER_BASE_URL` | 空 | OpenAI 兼容端点。明文 http 只允许回环；远端必须 https。 |
| `REASONER_MODEL` | 空 | 模型名。 |
| `REASONER_API_KEY` | 空 | 只从环境/`.env` 读取，不写账本、日志或 API 回显。 |
| `REASONER_TIMEOUT_SECONDS` | `20.0` | 请求超时（0.5–300 秒）。 |
| `STUDIO_PROVIDER_PROBE_DOMAINS` | 空 | 允许探测的远端域名后缀（逗号分隔）；空 = 只允许回环。远端必须 https。 |

## 6. Mac Node 桥与 A2A

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `MAC_NODE_ENABLED` | `0` | 日历落地开关；关闭时只生成待确认卡片。 |
| `MAC_NODE_URL` | `http://127.0.0.1:18920` | 只允许回环 http(s)；指向非回环等于外送令牌，拒绝启动。 |
| `MAC_NODE_TOKEN` | 空 | 桥接令牌，只随回环请求发送。 |
| `MAC_NODE_TIMEOUT_SECONDS` | `8.0` | 桥接超时（0.2–120 秒）。 |
| `AGENT_A2A_SECRET` | 空 | A2A 掩码密钥；空 = 首次使用在 `<data_dir>/a2a.key` 自动生成（0600）。 |

## 7. 访客预约门户

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `GUEST_ENABLED` | `1` | 一次性访客链接开关。 |
| `GUEST_SECRET` | 空 | 访客 HMAC 密钥；空 = 自动生成 `<data_dir>/guest.key`（0600）。 |
| `GUEST_PUBLIC_BASE_URL` | 空 | 仅用于拼接可复制的访客链接；不改变监听边界。 |
| `GUEST_DEFAULT_TTL_HOURS` | `72` | 新建访客链接默认有效期（小时）。 |
| `AGENT_MEETING_BASE_URL` | 空 | 写入 `.ics` 的会议室链接前缀；空 = 无会议室字段。 |

## 8. 仅供安装脚本 / Compose 使用（应用进程忽略）

| 变量 | 说明 |
| --- | --- |
| `POPOPX_UID` / `POPOPX_GID` | Compose 构建参数：容器内非 Root 用户 UID/GID。 |
| `POPOPX_CLI_REPO` / `POPOPX_CLI_VERSION` / `POPOPX_CLI_SHA256` | 安装脚本下载 CLI 的来源与校验值（不写入镜像）。 |
| `STUDIO_HOST_PORT` | Compose 宿主侧发布端口（容器内固定 8090）。 |
| `GITHUB_TOKEN` | 仅 CI/私有下载使用；不要写进 `.env`。 |

## 9. 校验与失败行为

- 非法整数/浮点/枚举、负限流、`BOT_WS_PORT_MAX < BASE`、非回环 `STUDIO_HOST`、
  `MAC_NODE_URL` 非回环、`REASONER_BASE_URL` 明文远端 → `ConfigError`，退出码非 0。
- `STUDIO_ENV=production`：缺令牌、弱令牌（`changeme` 等示例值、<16 字符）→ 拒绝启动。
- 权限过宽（`.env`、状态/密钥文件非 `0600`，数据目录非 `0700`）→ 启动告警并给出
  `chmod` 命令；不静默修改。
- 所有键的最终生效值可用 `python -m app.main --check` 查看（Secret 只显示是否配置）。
