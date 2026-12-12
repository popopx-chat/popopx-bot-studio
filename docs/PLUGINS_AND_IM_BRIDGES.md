# 插件与官方 IM 桥 Runbook

本文覆盖两类“默认关闭、启用后会产生外部副作用”的能力：

1. 六个**内置消息总线插件**：`welcome_guide` / `personal_agent` /
   `webhook_relay` / `auto_reply` / `msg_router` / `llm_bridge`；
2. 三个**官方 IM 桥**：Telegram / WhatsApp / 企业微信（WeCom）。

它们都遵循同一原则：**能力默认拒绝，启用是显式动作，外发要人审，凭据不落日志**。
插件不是任意代码加载器；本仓只注册内置插件，第三方 Python 包不会自动执行。

## 1. 插件的启用模型

| 项 | 事实 |
| --- | --- |
| 注册 | 启动时从 `studio/plugins/*.py` 装载内置插件；每个进程一份实例 |
| 配置 | 按 `(bot_id, plugin_id)` 存 `plugin_configs`；JSON 配置可被 AES-GCM 字段加密 |
| 开关 | `PATCH /api/admin/plugins/{plugin_id}`，body 含 `bot_id`、`enabled`、可选 `config` |
| 读取 | `GET /api/admin/plugins` 返回健康与计数；控制台插件页同一数据源 |
| 审计 | `plugin.config.update` / `execution_profile.update` 只记字段名，不记值 |
| 版本 | 改插件配置会为 Bot 生成 Agent 版本快照，可回滚 |
| 优先级 | 数字越小越先处理：welcome_guide 20 → personal_agent 30 → webhook_relay 40 → auto_reply 60 → msg_router 65 → llm_bridge 80 |
| 失败 | 单个插件异常不应拖垮总线；错误进日志/审计，消息继续走后续插件或核心规则 |

```bash
# 查看插件健康
curl -sS -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "$STUDIO_BASE_URL/api/admin/plugins"

# 只启停，不改配置
curl -sS -X PATCH -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"bot_id":"<bot_id>","enabled":true}' \
  "$STUDIO_BASE_URL/api/admin/plugins/auto_reply"

# 改配置（示例：关闭主动公告）
curl -sS -X PATCH -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"bot_id":"<bot_id>","enabled":true,"config":{"announce_enabled":false}}' \
  "$STUDIO_BASE_URL/api/admin/plugins/auto_reply"
```

## 2. 六个内置插件

### 2.0 Persona 口径（事实核对）

- **每个 Bot 恰好一个 persona**：名称、简介、开场白随 Bot 记录落库；quickstart
  向导与 `builtin_starter` 都按单 persona 工作。
- **一个 Bot 可以接多个 IM 平台**（Telegram + WhatsApp + WeCom 各自独立的凭据与
  审批队列），但这是渠道复数，不是 persona 复数。
- **按渠道/按阶段的多 persona 路由未实现**：任何文档、卡片或控制台文案都不得写成
  “已支持多 persona”；需要多角色时，应建多个 Bot 并在编排层路由。

### 2.1 `welcome_guide`（priority 20，预设专用）

- **用途**：首触 21 语种选择卡片；三条离线路径：专属邀请码、10 秒阅后即焚演示、
  无手机号隐私图解。零 LLM Key。
- **启用**：默认 `enabled=false`；只由 `welcome_guide_bot` 预设在新建 Bot 时启用。
  手工启用前先确认 Bot 的永久链接/联系人地址已就绪。
- **关键配置**：`locale`、`ttl_seconds`（5–60）、`welcome_once`、`invite_enabled`、
  `menu_ttl_seconds`（60–86400）。
- **数据边界**：启用时该 Bot 的消息正文按 `zero_retention` 记录（只留长度/状态），
  不落正文；卡片回调走 `::CB::` 与 Ed25519 回执。
- **失败**：语种非法回退 Bot 默认语种；邀请码生成失败不阻断其他两条路径；
  重复首触在 `welcome_once=true` 时不重复推送。

### 2.2 `personal_agent`（priority 30）

- **用途**：24/7 替身。Needle 3 本地抽取意图 → 偏好/空档过滤 → 提案 +
  `::POPOPX_ECO::` 卡片；确认后写日历/发邀请；日程协商走双边加密 A2A。
- **关键配置**：`enabled`、`owner_chat`（审批卡片接收会话）、`min_confidence`、
  `max_slots`、`send_invite`、`handle_a2a`、`handle_schedule`。
- **失败**：无 `owner_chat` 时不产生外发；抽取置信度不足按规则回退；
  `handle_*` 关闭时只处理本地消息。
- **边界**：模型不能自己批准；写日历仍走 `ExecutionProfile`/审批闸；任务终态清理
  只碰 Bot 目录下的 `task-scratch`。

### 2.3 `webhook_relay`（priority 40）

- **用途**：外部监控 `POST /api/v1/hooks/<bot>/<secret>` 进来，按级别去重/限流后
  推送到群组/联系人；可选出站回调 Bot 的 `webhook_url`。
- **关键配置**：`hook_secret`、`hook_targets`、`min_severity`、
  `dedup_window_seconds`、`max_alerts_per_hour`、`title_prefix`、`notify_inbound`、
  `notify_filters`、`skip_ticket_notices`、`outbound_timeout_seconds`、`queue_size`。
- **安全**：`hook_secret` 是 URL 路径的一段，按 Secret 对待；出站 webhook 过
  URL 策略与 `ResourceGate`，失败不静默重试到无限。
- **失败**：低于 `min_severity` 丢弃；同内容在去重窗口内抑制；超过小时上限丢弃
  并计数；目标为空/不可达只记错误，不影响其他目标。

### 2.4 `auto_reply`（priority 60）

- **用途**：关键词/指令自动回复、多级 `/menu` 指令树、定时公告。
- **关键配置**：`help_text`、`start_text`、`menu_header`、`commands`、`keywords`、
  `match_whole_message`、`min_keyword_chars`、`max_replies_per_chat`、
  `window_seconds`、`announce_enabled`、`announce_text`、
  `announce_interval_minutes`、`announce_targets`、`announce_startup_grace_seconds`。
- **失败**：`defer_to_core=true` 时先让零代码规则处理，避免抢答；单会话超限后不再
  自动回复；`announce_targets` 为空时只使用历史已知群组；公告发送失败逐目标记账。

### 2.5 `msg_router`（priority 65）

- **用途**：客户单聊按关键词建工单转群；群内以工单号回帖自动转回客户。
- **关键配置**：`routes`（`name`/`keywords`/`mode`/`source`/`targets`/`template`/
  `receipt`）、`ticket_prefix`、`ticket_ttl_hours`、`max_tickets`、
  `route_group_replies`、`ack_in_group`。
- **失败**：工单号前缀避开核心 `#T…` 形状；无目标的规则不派发；TTL 过期工单
  不再接受群内回帖；跨会话转发仍受目标会话与能力闸约束。

### 2.6 `llm_bridge`（priority 80）

- **用途**：OpenAI 兼容 `/chat/completions` 桥接；自定义 Base URL / Key / Model /
  System Prompt 与会话上下文。
- **关键配置**：`base_url`、`api_key`、`model`、`system_prompt`、`temperature`、
  `max_context_messages`、`max_input_chars`、`timeout_seconds`、
  `require_api_key`、`loopback_only`、`only_direct`、`defer_to_core`、`on_error`、
  `error_notice`。
- **安全**：`api_key` 是 Secret，接口与日志只回掩码；`loopback_only` 可强制只连
  本机（例如 Ollama）；请求输入有字符上限与超时；输出经统一清洗后才发送。
- **失败**：`require_api_key=true` 且 key 为空时拒绝调用；上游非 2xx/超时按
  `on_error` 处理（默认 `pass`，交给后续插件/核心），不把上游错误原文发给用户。

## 3. 官方 IM 桥（Telegram / WhatsApp / 企业微信）

### 3.1 共同边界

- **完全可选、自备凭据**：消息从你的服务器直连平台官方 API，不经过 POPOPX 云；
  Studio 不提供托管凭据。
- **只允许官方地址**：Telegram `api.telegram.org`、WhatsApp
  `graph.facebook.com`、WeCom `qyapi.weixin.qq.com`；必须 HTTPS/443，拒绝
  userinfo、fragment 与任意自由 URL。
- **凭据存储**：`<agent_dir>/im_bridge.json`，`0600`；`token`、`app_secret`、
  `verify_token`、`encoding_aes_key`、`webhook_secret` 用 AES-GCM 字段加密；
  管理接口只返回掩码。
- **入站不可信**：平台文本先消毒并包在 `<untrusted_external_im>` 边界内，
  模型/插件只能把它当数据；伪造帧、零宽字符、ANSI 等在进入总线前处理。
- **出站必须人审**：每次发送都登记 `ResourceGate`（空白名单 → `awaiting_user`），
  只有带 Ed25519/HMAC 签名的一次性回执才能放行一次；无签名 `::CB::` 永远不发送。
  发送前还会核对内容摘要与配置指纹，配置变更/内容变化会拒发。
- **限流**：Webhook 默认 300 次 / 60 秒 /（平台 + Bot + IP），可用
  `STUDIO_WEBHOOK_RATE_LIMIT` 与 `STUDIO_WEBHOOK_RATE_WINDOW` 调整；超限 429 +
  `Retry-After`。正文上限 1200 字符（WeCom 另有 2048 字节限制），Webhook 报文
  上限 64 KiB。

### 3.2 各平台配置

| 平台 | 模式 | 必填字段 | 入站校验 | 出站目标 |
| --- | --- | --- | --- | --- |
| Telegram | `webhook`（默认）/ `polling` | `token`；webhook 模式还需 `webhook_secret` | `X-Telegram-Bot-Api-Secret-Token` 与配置一致；polling 走 `getUpdates` | `sendMessage` |
| WhatsApp | `webhook` | `token`、`app_secret`（32 hex）、`verify_token`、`phone_number_id` | GET 验证回显 `hub.challenge`；POST 校验 `X-Hub-Signature-256` = HMAC-SHA256(app_secret, raw_body) | Graph API `v21.0` messages |
| 企业微信 | `app` / `kf` | `token`、`encoding_aes_key`、`app_secret`、`corp_id`；app 需 `agent_id`，kf 需 `open_kfid` | URL 签名/`msg_signature`、AES-CBC 解密、`timestamp` ±900 s、receive_id/AgentID/open_kfid 一致 | 应用消息 / 客服消息 |

Webhook URL 固定为：

```text
https://<你的反代域名>/api/im/webhook/{platform}/{bot_id}
```

反向代理必须保留原始 body（签名/解密依赖原始字节）、只允许 HTTPS（平台要求），
并把请求只转发给一个 Studio 实例。

### 3.3 配置与审批命令

```bash
# 查看某 Bot 的三平台配置（Secret 已掩码）
curl -sS -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "$STUDIO_BASE_URL/api/admin/bots/<bot_id>/im"

# 配置 Telegram（示例；不要把真实 token 写进 shell 历史）
curl -sS -X PUT -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"platform":"telegram","enabled":true,"mode":"webhook",
       "token":"<BOT_TOKEN>","webhook_secret":"<RANDOM_SECRET>"}' \
  "$STUDIO_BASE_URL/api/admin/bots/<bot_id>/im"

# 查看待审批出站
curl -sS -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "$STUDIO_BASE_URL/api/admin/im/pending?bot_id=<bot_id>"

# 批准/拒绝一次（后台会校验 ResourceGate 记录与 Bot 归属）
curl -sS -X POST -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"bot_id":"<bot_id>","request_id":"rq_…","decision":"approve"}' \
  "$STUDIO_BASE_URL/api/admin/im/approve"
```

Cookie 会话调用管理接口时还必须带 `X-CSRF-Token`；自动化请用 Header Token。
Platform 字段不可在 PUT 中改写（`platform` 固定）；未知字段直接拒绝。

### 3.4 拒绝码与处置

| 码 | HTTP | 含义 | 处置 |
| --- | --- | --- | --- |
| `disabled` | 403 | 该平台未启用 | 先 PUT `enabled=true` 并补齐必填字段 |
| `bad_config` | 400 | 模式/字段/形状不合法 | 按 §3.2 修正；不要绕过校验 |
| `bad_signature` | 403 | Telegram secret / WhatsApp HMAC / WeCom 签名不符 | 核对平台侧配置与原始 body；检查反代是否改写 |
| `bad_payload` | 400 | 报文形状/编码/挑战值不合法 | 用平台重试或官方示例核对；不要放宽解析 |
| `too_large` | 413 | 超过 64 KiB | 平台侧限制消息体；不要调大上限来“先收下” |
| `bad_method` | 405 | GET/POST 用错 | 按平台验证流程调用 |
| `rate_limited` | 429 | 超过 Webhook 窗口 | 看 `Retry-After`；不要关闭限流 |
| `not_found`（404） | 404 | bot_id 不存在 | 确认 Bot 与 URL 一致 |

出站另外可能返回：`too_long`、`no_owner`、`no_secret`、`gate_error`、
`gate_denied`、`config_changed`、`bad_platform`、`invalid`。其中
`config_changed` 表示审批期间凭据/模式变了，必须重新发起审批；`no_owner` 表示
Bot 没有主人会话可发审批卡，需先配置 `personal_agent.owner_chat` 或等效入口。

### 3.5 启用检查清单

- [ ] 平台开发者账号与凭据由你方持有，未写入仓库、未发到聊天；
- [ ] 反向代理 HTTPS、保留原始 body、只转发一个 Studio 实例；
- [ ] Telegram 设置 `setWebhook` 的 `secret_token` 与 `webhook_secret` 相同；
- [ ] WhatsApp Webhook 验证 URL 与 `verify_token` 一致，App Secret 为 32 hex；
- [ ] WeCom 回调 URL 的 Token/AESKey 与配置一致，可信 IP 已按平台要求配置；
- [ ] 先发一条测试消息，确认入站进日志、出站停在 `awaiting_user`；
- [ ] 用签名回执批准一次，确认只发送一次；重复点击不重复发送；
- [ ] 关闭时同时撤平台 Webhook（或停用配置），避免平台重试堆积；
- [ ] 出站失败只记录平台错误码，不把用户正文写入审计。

## 4. 与统一任务/审批的关系

- IM 出站审批是**进程内** `ResourceGate` + outbox：重启后未发送的条目不会自动
  补发，必须重新触发；旧 `request_id` 不能跨重启使用。
- 统一 16 态任务账本里的审批（若走任务通道）是**持久化**的，消费一次即失效；
  两者不要混用同一个 `request_id`。
- 所有外发都受能力闸与 `ResourceGate` 约束；插件不能凭优先级或模型置信度绕过。
- 生产排障先看 `/api/admin/audit-logs?action=...` 与 Operations Center Security
  Center；不要把正文、路径、域名或命令补进审计。

## 5. 不要做的事

- 不要为“先跑通”把 `hook_secret`、`webhook_secret` 设为空或写入 README/示例；
- 不要用第三方中转域名替换官方 API 主机；
- 不要让反代重编码 JSON 或丢掉 `X-Hub-Signature-256` 的原始 body；
- 不要在审批卡里直接点无签名 `::CB::` 文本并期待发送；
- 不要把插件配置导出到公共 issue；导出前按 Secret 处理并脱敏。
