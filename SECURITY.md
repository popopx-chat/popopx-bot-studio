# 安全模型与漏洞报告

POPOPX Bot Studio 是一个**单操作者、本机优先**的控制面：一个 Python 进程管理任意多个
`popopx-cli` Bot，控制台与 Open API 默认只监听 `127.0.0.1`。本文描述真实实现里的
信任边界、鉴权、密钥卫生与审计保留方式；未实现的能力不会写在这里。

## 1. 信任边界

| 边界 | 事实 |
| --- | --- |
| 网络 | 默认 `STUDIO_HOST=127.0.0.1`。非回环地址必须显式 `STUDIO_ALLOW_LAN=1`，否则 `config.py` 拒绝启动；项目不含 TLS 与多用户模型，对外暴露前请自加反向代理与防火墙。 |
| 进程 | Studio 通过 `ws://127.0.0.1:<port>` 控制外部 `popopx-cli`；仓库与镜像不含任何 CLI 二进制（零二进制捆绑）。 |
| 凭证 | 唯一管理凭证是 `STUDIO_ADMIN_TOKEN`。没有用户数据库，也没有第二套口令体系。 |
| 容器 | 镜像以非 Root 用户 `popopx`（默认 UID/GID 10001）运行，Compose 额外启用 `cap_drop: ALL`、`no-new-privileges`，端口只发布到宿主机回环。 |
| 外部输入 | 入站 IM Webhook、访客预约页与插件 Hook 都被视为不可信：先验签/限流，再消毒，最后才进入消息管线。 |

## 2. 鉴权

- 管理接口：`X-Studio-Token: <token>` 或 `Authorization: Bearer <token>`。
- 浏览器会话：`POST /api/admin/session/cookie` 用当前令牌换取 HttpOnly `studio_token`
  Cookie（`SameSite=Strict`，8 小时），同时返回双重提交 CSRF Token。
  状态修改请求（POST/PUT/PATCH/DELETE）必须带 `X-CSRF-Token` 且与 `studio_csrf`
  Cookie 一致，并带同源 `Origin`/`Referer`；否则 `csrf_failed`。
- 两套控制台（玻璃与 `?classic=1`）的令牌只用于这一次换取：不进入
  `localStorage`/`sessionStorage`/URL/DOM，唯一写入的存储键是语言偏好 `popopx.locale`；
  历史遗留键（`popopx.adminToken` / `popopx.apiBase`）只在启动时清除。管理 API 基址
  固定为同源（`location.origin`），不读取外部 Base，会话 Cookie 不会被带去其他 Origin。
- 查询串凭证 `?token=` **默认关闭**（P0-01）。只有显式 `STUDIO_ALLOW_QUERY_TOKEN=1`
  才接受，且每次使用都会返回弃用告警头；凭证会进入浏览器历史与访问日志，不建议开启。
- 失败响应统一为 `{"ok":false,"error_code":401,"description":"缺少或错误的 STUDIO_ADMIN_TOKEN"}`
  （FastAPI 依赖层为 `{"detail":{...}}`），不区分「令牌缺失」与「令牌错误」的细节。
- 认证失败限流：每来源 IP 每 300 秒 20 次（`STUDIO_AUTH_FAILURE_LIMIT` /
  `STUDIO_AUTH_FAILURE_WINDOW`），超限返回 `429` + `Retry-After` ≥ 1 秒。
  计数为进程内滑动窗口；多 worker/多实例部署各自计数。
- 入站 Webhook 限流：每（平台, Bot, 来源 IP）每 60 秒 300 次
  （`STUDIO_WEBHOOK_RATE_LIMIT` / `STUDIO_WEBHOOK_RATE_WINDOW`）。
- 机器路由不读管理令牌，凭**签名自证**：`/api/pap/v1/bot/tasks`（可信来源表）、
  `/api/pap/v1/node/callback` 与 `/api/pap/v1/tasks/node-callback`（钉扎公钥 +
  ±120 s 时间窗 + `message_id` 持久化重放表）、`/api/pap/v1/tasks/suite-callback`
  （登记键验签 + nonce 持久化重放表 + `pap.callback` 能力归一）。全部按来源限流，
  验签失败返回 401 且不改变任何任务状态。

## 3. 敏感配置与密钥卫生

- Secret 只从环境变量 / `.env` 读取；`.env` 必须 `0600`，`STUDIO_DATA_DIR` 必须 `0700`。
  `--check` 与启动都会检查权限并给出 `chmod` 命令，不做静默修复。
- 生产环境（`STUDIO_ENV=production`）拒绝启动当管理令牌为空、短于 16 字符或是示例占位
  （`changeme` 等）——**不允许默认弱密钥**。
- 管理 API 不返回任何 Secret：`/api/admin/config` 的 `token_masked` 固定为 `********`，
  不泄露前缀、后缀或长度；Provider/Bot 令牌只落密文或掩码。
- 字段加密：SQLite 里的 Bot 令牌、Provider `api_key` 等用 AES-256-GCM 加密，
  主密钥在 `<data_dir>/field.key`（0600，首次使用自动生成，不经管理 API 传输）。
- 访客链接与 A2A 协商各用独立 HMAC 密钥文件（`guest.key` / `a2a.key`，0600）；
  轮换其中一个不会让另一条通道的历史签名失效。
- 日志：`STUDIO_LOG_FORMAT=json` 时只输出白名单字段；访问日志只记 path（不含查询串）、
  状态码与耗时；已知密钥（管理令牌、推理/桥接令牌）在落日志前做字面替换。
- Docker/Compose 中 `STUDIO_ADMIN_TOKEN` 默认取空值 → 所有管理路由 401（fail-closed），
  仅静态壳与 `/healthz` 可访问；切勿把真实令牌写进版本库。

## 4. 能力闸与执行画像（capp_t）

- 每个 Bot 可声明 `capp_t` 能力范围；未声明 = **默认拒绝**全部特权能力。
  非法声明（未知域/动作、相对路径、`..`、shell 元字符、超长/超条数）直接拒绝启动。
- 插件声明的 `capabilities` 在执行前由 `CapabilityDispatcher` 逐工具验权；
  写与敏感操作默认挂起，等待**单次** HMAC 或 Ed25519 回执放行（TOFU 记录公钥）。
- `ExecutionProfile` 的文件/命令/域名三级白名单与 `resource_gate` 一次性放行
  不能复活 `capp_t` 范围之外的调用（取交集语义）。
- 工具输出进入消息管线前剥离零宽/ANSI/双向覆盖字符，并中和伪造的
  `::POPOPX_SYS::` / `::POPOPX_AGENT::` / `::CB::` 帧。
- 统一任务账本（E1–E3）：审批是 Ed25519 **密码学绑定**（域前缀
  `b"popopx.task-approval.v1\n"`，绑定 task/capability/owner/目标公钥指纹/有效期），
  scope 任一字段漂移即 `approval_scope_mismatch`；一次性审批只在 `DISPATCHING`
  消费。审批种子由服务端主种子派生，不经 API、不出现在任何响应。
- Mac Node：mDNS 只产生候选，信任必须经管理路由以指纹钉扎；每次派发前重跑
  `validate_node_url`（私网需显式放行 + 钉扎公钥，域名仅私网 IP 字面量）；
  回调验签使用**钉扎公钥**而非信封自称的 `sender_key`。
- Service Suite：出站载荷唯一构造入口 `sanitize_suite_payload`——正文类键名直接
  拒收（不是掩码），密钥类键名值替换为 `***`，仅接受标量、总量 ≤64 KiB；
  服务密钥支持轮换（双钥窗口）与吊销，吊销对入站/回调立即生效。
- Chat 卡片：`popopx.taskcard.v1` 不含任务正文；`::CB::ppxok/ppxno` 回执的审批人
  身份由 Chat 端到端会话给出，桥接层不信任按钮自报；错身份 403、重放幂等。

## 5. 审计与保留策略

审计分三层，全部只记「动作/对象/字段名/结果/时间」，**不记明文 Secret 与聊天正文**：

1. `admin_audit_logs`（管理操作）：动作取值固定白名单（Bot 创建/更新/删除、插件配置、
   工作流创建/更新/删除/取消/**审批通过/拒绝**、令牌轮换/吊销、Provider 变更、
   能力范围更新、工具循环管理员取消、越界调用等）。每行含
   `actor` = 管理令牌的 SHA-256 指纹前缀（`admin-sha256:<12 hex>`），
   轮换令牌后新旧操作可区分，但无法反推令牌。
2. `negotiation_audit`（访客/A2A/日程协商）：按 `bot_id`、`stage`、`event` 记录
   验签失败、提案、撤销、卡片投递等，载荷为零泄漏投影。
3. `tool_loop_events`（敏感工具执行）：`decision` / `approval` / `tool_result`
   只落能力名、目标摘要与 SHA-256，不落文件内容或命令输出原文。
4. `task_audit`（统一任务账本）：只落状态迁移对、十类 `verdict`、原因码与
   ≤128 字符摘要；Outbox 事件载荷走 `EVENT_PAYLOAD_KEYS` 白名单（无正文字段）。
   自检含全库列 canary 扫描：聊天正文、API key、审批种子注入后断言零命中
   （仅 `lifecycle_tasks.request_json` 承载任务请求本身，属业务数据）。

登录成功/失败、就绪探针失败走结构化安全日志（logger `popopx.security`），
**不写业务审计表**：失败请求没有可归属的操作者。

保留策略（明确、非自动删除）：

- 管理 API 与自检都不提供「删除审计行」的入口，审计表对普通业务操作只追加；
  唯一能整体替换账本的路径是 `--restore`（离线恢复，且要求服务已停止）。
- SQLite 文件本身 `0600`、数据目录 `0700`，由操作系统权限隔离本机其他用户。
- 审计导出：`GET /api/admin/audit-logs/export?format=csv|json`（只读、全量分页）。
  需要长期归档时请定期导出到独立介质，并随数据库一起做 `--backup`；
  程序不会自动清理审计行，避免「攻击者等保留期到期」的窗口。
- CLI 备份的保留份数由 `STUDIO_BACKUP_KEEP`（默认 20）控制，只清理
  `backup-*.db`，绝不触碰 `*.pre-restore-*` 回滚副本。

## 6. 漏洞报告

- 请**不要**在公开 Issue 中粘贴可复现的密钥、真实会话地址或个人数据。
- 优先使用代码托管平台（GitHub）的私有 Security Advisory 通道报告：
  描述影响版本（以仓库根 `VERSION` 为准）、复现步骤、最小 PoC 与建议修复。
- 我们会先在受控环境复现，再用小步提交修复并补充自检断言；
  修复发布前不会公开细节。请给维护者合理的响应时间。
- 本项目以 AGPL-3.0-only 发布，不提供漏洞赏金计划。
