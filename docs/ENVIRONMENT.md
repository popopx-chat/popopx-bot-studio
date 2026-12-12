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
| `STUDIO_DATA_DIR` | `~/.popopx-studio` | 数据根：`studio.db`、`studio.state.json`、`studio.key`、`admin.token`、`backups/`、`bots/`。权限应为 `0700`。 |
| `POPOPX_STUDIO_DATA_DIR` | 空 | 同义覆盖，优先于 `STUDIO_DATA_DIR`（容器/多实例按名区分）。 |
| `POPOPX_STUDIO_STRICT_SECRETS` | `0` | 为 `1` 时关闭零配置自动生成（管理员令牌/密钥文件必须显式提供；production 始终如此）。 |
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

## 7. PAP v1 生态调用

两条通道共用 `ECO_*` 前缀但协议不同：Service Suite 是九键 canonical-JSON 信封，
Mac Node 是 12 键 field=value 文本签名信封。**不做桥接**，调用方显式选择通道。

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `ECO_ENABLED` | `0` | 生态调用启用标记；反映在 `/api/admin/pap/status` 的 `enabled` 字段。通道是否可调用由 URL/凭据是否配置决定（未配置时调用返回 `503 not_configured`）。 |
| `ECO_AGENT_ID` | `bot-studio` | hub 注册 id / 派发 sender（`^[a-z0-9][a-z0-9._-]{0,63}$`）。 |
| `ECO_SUITE_URL` | 空 | hub 基址；远端必须 https/443，回环允许 http。 |
| `ECO_SUITE_TOKEN` | 空 | hub 管理凭证；只走环境变量，绝不入账本。 |
| `ECO_CALLBACK_BASE_URL` | 空 | 本端对外回调基址；远端 https，回环/私网 http。 |
| `ECO_TRUSTED_SOURCES` | 空 | JSON 对象：来源产品 → Ed25519 公钥；入站只认这张表。 |
| `ECO_NODE_URL` | 空 | Mac Node 基址；默认只允许回环，私网需另两项。 |
| `ECO_NODE_TOKEN` | 空 | 节点 `X-PPX-Token`；只随回环/已钉扎私网请求发送。 |
| `ECO_NODE_PUBKEY` | 空 | 节点回调签名公钥；私网连接的强制前置。 |
| `ECO_NODE_ID` | 空 | 节点标识（定向派发）；空 = 任意 worker。 |
| `ECO_NODE_MDNS` | `1` | 允许一次 2 秒 mDNS 发现查询（只给候选，不自动连接）。 |
| `ECO_NODE_ALLOW_PRIVATE` | `0` | 允许 http/私网 IP 节点；仍要求 `ECO_NODE_PUBKEY`。 |
| `ECO_EXTERNAL_PAP_URL` | 空 | 可选的外部 PAP 对端基址；只用于 Integration Center 的 ExternalPAP 适配器探测，配置后适配器才启用。 |
| `ECO_EXTERNAL_PAP_TOKEN` | 空 | 外部 PAP 对端的 Bearer 凭证；只走环境变量，不入账本、不回显，探测失败只记录在该适配器上。 |

四个平台适配器（Chat / Node / Service / External PAP）互相独立：Chat、Node、Service
适配器随各自既有配置启用，External PAP 由 `ECO_EXTERNAL_PAP_URL` 启用。任一通道未配置
或断连只影响它自己的 `status()`，本地 Agent 执行路径不引用适配器。

服务端两张表共用 `ECO_NODE_ALLOW_PRIVATE` 的语义：回环永远允许；私网 IP 字面量必须
同时满足“开关为 1 + 公钥已钉扎”；link-local/multicast/unspecified 永远拒绝。

## 8. 自更新（签名发行资产）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `UPDATE_ENABLED` | `0` | 检查/应用总开关；关闭时接口与 CLI 均拒绝。 |
| `UPDATE_PUBKEY` | 空 | 发行签名公钥（base64url，逗号分隔可轮换）。 |
| `UPDATE_CHECK_INTERVAL_HOURS` | `0` | 周期检查间隔；0 = 只手动。周期只检查，不自动替换。 |
| `UPDATE_INSTALL_DIR` | 空 | 被替换的运行目录（绝对路径；空 = 仓库根）。 |
| `UPDATE_RESTART_COMMAND` | 空 | JSON 字符串数组（不经 shell）；30 秒内退出且返回 0。 |

签名链：`UPDATE_PUBKEY` 验证 `SHA256SUMS.txt`（以及存在时的 `<归档>.sig`）→ 清单只允许
归档与 `BUILD-MANIFEST.json` 两项 → 归档 SHA-256 必须匹配 → 解包拒绝链接/设备/绝对
路径/`..`/setuid。任何一步失败都保留旧目录。

### 8.1 签名原子在线更新（`popopx-studio update`）

在 8 的基础上增加 `release-manifest.json` 校验与双目录原子切换。策略只决定
「是否允许自动应用」，任何策略都会先过 Ed25519 验签与 SHA-256。

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `POPOPX_STUDIO_AUTO_UPDATE` | `manual` | `manual` / `security_only` / `auto`。 |
| `POPOPX_STUDIO_UPDATE_PUBKEY` | 空 | 签名公钥；空 = 回退 `UPDATE_PUBKEY`，再空 = 内置公钥。 |
| `POPOPX_STUDIO_UPDATE_INSTALL_DIR` | 空 | 布局根（绝对路径）；空 = 回退 `UPDATE_INSTALL_DIR`。 |
| `POPOPX_STUDIO_UPDATE_STOP_COMMAND` | 空 | JSON 字符串数组（不经 shell）；apply 前停旧版。 |
| `POPOPX_STUDIO_UPDATE_START_COMMAND` | 空 | JSON 字符串数组；切换后启动新版并探测健康。 |
| `POPOPX_STUDIO_UPDATE_RESTART_COMMAND` | 空 | 单命令重启；空 = 回退 `UPDATE_RESTART_COMMAND`。 |
| `POPOPX_STUDIO_UPDATE_HEALTH_URL` | 空 | `/healthz` 地址；只允许回环（如 `http://127.0.0.1:8090/healthz`）。 |
| `POPOPX_STUDIO_UPDATE_HEALTH_TIMEOUT` | `60` | 健康探测超时（秒，5–600）。 |
| `POPOPX_STUDIO_UPDATE_POLL_INTERVAL` | `1` | 探测轮询间隔（秒，0.05–30）。 |
| `POPOPX_STUDIO_UPDATE_GRACE_SECONDS` | `30` | 租约排空宽限（秒，0–600）；超时拒绝切换并写审计。 |

切换流程：排空 Worker 租约（活跃工作流未结束时拒绝）→ 物理备份
`<db>.pre-update-<version>.bak`（0600 + `integrity_check`）→ `release-manifest.json`
Ed25519 验签 + 归档 SHA-256 → 符号链接原子切到 `<install>.releases/<version>` →
启动并探测 `/healthz`（回环、`ok` 且版本一致）；任一步失败自动切回旧版并还原数据库。
journal 落在 `<install>.update-journal.json`（0600），`update rollback` 据此恢复。
运营中心 `GET /api/admin/ops/update/status`、`POST .../check|drain|resume|apply|rollback`，
每次动作以 `trace_id` 写 `admin_audit_logs`。CLI：`popopx-studio update
status|check|apply --yes [--offline]|rollback --yes|resume`。

## 9. 访客预约门户

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `GUEST_ENABLED` | `1` | 一次性访客链接开关。 |
| `GUEST_SECRET` | 空 | 访客 HMAC 密钥；空 = 自动生成 `<data_dir>/guest.key`（0600）。 |
| `GUEST_PUBLIC_BASE_URL` | 空 | 仅用于拼接可复制的访客链接；不改变监听边界。 |
| `GUEST_DEFAULT_TTL_HOURS` | `72` | 新建访客链接默认有效期（小时）。 |
| `AGENT_MEETING_BASE_URL` | 空 | 写入 `.ics` 的会议室链接前缀；空 = 无会议室字段。 |

## 10. 仅供安装脚本 / Compose 使用（应用进程忽略）

| 变量 | 说明 |
| --- | --- |
| `POPOPX_UID` / `POPOPX_GID` | Compose 构建参数：容器内非 Root 用户 UID/GID。 |
| `POPOPX_CLI_REPO` / `POPOPX_CLI_VERSION` / `POPOPX_CLI_SHA256` | 安装脚本下载 CLI 的来源与校验值（不写入镜像）。 |
| `STUDIO_HOST_PORT` | Compose 宿主侧发布端口（容器内固定 8090）。 |
| `GITHUB_TOKEN` | 仅 CI/私有下载使用；不要写进 `.env`。 |

## 11. 校验与失败行为

- 非法整数/浮点/枚举、负限流、`BOT_WS_PORT_MAX < BASE`、非回环 `STUDIO_HOST`、
  `MAC_NODE_URL` 非回环、`REASONER_BASE_URL` 明文远端 → `ConfigError`，退出码非 0。
- `STUDIO_ENV=production`：缺令牌、弱令牌（`changeme` 等示例值、<16 字符）→ 拒绝启动。
- 权限过宽（`.env`、状态/密钥文件非 `0600`，数据目录非 `0700`）→ 启动告警并给出
  `chmod` 命令；不静默修改。
- 所有键的最终生效值可用 `python -m app.main --check` 查看（Secret 只显示是否配置）。
