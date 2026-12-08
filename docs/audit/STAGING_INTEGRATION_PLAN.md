# 分层外部集成测试计划（P2-08）

- 仓库：`popopx-chat/popopx-bot-studio`，基线 `hardening/post-v1.2.0`
- 日期：2026-12-08
- 状态：**NOT CONFIGURED** —— 本仓库无 staging 凭据、无真实 IM/模型授权、
  无第三方回调地址，因此本计划只定义「拿到什么条件后怎么测」，不冒充已验证。

本计划对应 `docs/audit/POST-V1.2.0-RELEASE-READINESS.md` §3 的未验证面：
真实 `popopx-cli` 启停、真实 IM 平台（Telegram / WhatsApp / 企业微信）、在线模型
Provider、两端口 SMP 互通。离线替身与自检组已覆盖协议形状（31/1126/12996 等门禁），
**不得**用它们替代本计划的实测结论。

## 1. 前置条件（缺一即 BLOCKED，不降级为替身）

| 条件 | 用途 | 谁提供 |
| --- | --- | --- |
| 一套隔离 staging 环境（独立主机或容器，**非生产数据目录**） | 全部集成项 | 运维 |
| 真实 `popopx-cli` 二进制（宿主安装，SHA-256 记录）及两个测试 Bot 身份 | CLI 启停 / SMP 配对 | 用户 |
| Telegram 测试 Bot Token + 可公网回调的测试 Webhook 地址 | IM 桥接 | 用户 |
| WhatsApp Business 测试号（含 App Secret）与回调 URL | 签名校验 | 用户 |
| 企业微信测试企业（CorpID / AgentID / Secret / 回调 AES Key） | 三通道 | 用户 |
| 至少一个在线模型 Provider 的**限额测试 Key**（OpenAI 兼容端点） | Provider 探测/故障转移 | 用户 |
| TLS 反代（覆盖 `X-Forwarded-Proto`，见 `DEPLOYMENT.md` §5） | Cookie `Secure` 与会话 | 运维 |

账号统一使用专用测试身份，禁止绑定任何真实客户/生产 Bot；密钥只写入 staging
的 `.env`（0600）与 CI 的受保护 Secret，不进入仓库、日志、截图。

## 2. 隔离与取证规则

- staging 使用独立 `STUDIO_DATA_DIR`；测试前取 `--backup` 冷备，测试后整个目录销毁。
- 单实例：同一数据目录只允许一个进程（`studio-runtime.lock`）；集成期间不横向扩容。
- 测试 Bot 名称带 `staging-` 前缀与日期；IM 回调只指向 staging 反代域名。
- 取证：每条用例记录请求/响应码、脱敏后的时间线、`X-Request-ID`、
  服务器审计日志行号；截图必须隐去令牌与密钥（掩码后四位）。
- 外部调用设置硬超时（≤30 s）与费用上限；在线模型用例限制单次 ≤ N tokens。

## 3. 用例矩阵

### 3.1 CLI 启动 / 停止 / 重启（真实进程）

| 用例 | 步骤 | 通过判据 |
| --- | --- | --- |
| S-CLI-1 创建并启动 | `POST /api/admin/bots`（`start:true`）→ 轮询 `/api/admin/bots` | Bot 进入 running；控制端口在 `5230..5299` 且只监听回环；进程 PID 与账本一致 |
| S-CLI-2 停止 | `POST /api/admin/bots/{id}/stop` | 进程退出、端口释放；重复 stop 幂等 |
| S-CLI-3 重启 | `POST /api/admin/bots/{id}/restart` | 新 PID、端口不变、会话重连 |
| S-CLI-4 崩溃恢复 | `kill -9` CLI 进程后等待 supervisor | 状态转 error/restarting 并自动拉起（按现有 supervisor 语义）；审计有记录 |
| S-CLI-5 双实例保护 | 同数据目录再起一个 Studio | 第二个进程退出码 75，stderr 报持有者 |

### 3.2 两端口 SMP 配对（真实 CLI）

| 用例 | 步骤 | 通过判据 |
| --- | --- | --- |
| S-SMP-1 地址形态 | 用 `https://smp1.<domain>/a#...?c=...` 形式（禁止裸域） | CLI 侧 `Agent connected`；连接日志无 TLS 告警 |
| S-SMP-2 互相发送 | Bot A ↔ Bot B 各发一条文本与一条带附件消息 | 双方收件箱各 2 条；账本 `incoming/outgoing` 同步增长 |
| S-SMP-3 断线重连 | 断开一方网络 30 s 后恢复 | 自动重连并在审计中记 reconnect 计数 |
| S-SMP-4 密钥指纹 | 比对两端显示的密钥指纹/地址 | 一致；错误密钥负控制被拒 |

### 3.3 IM 平台桥接（真实平台）

| 用例 | 平台 | 通过判据 |
| --- | --- | --- |
| S-IM-TG-1 入站 | Telegram | Webhook 收到更新 → 消毒后进入路由/自动回复；`<untrusted_external_im>` 边界保留 |
| S-IM-TG-2 出站审批 | Telegram | `ResourceGate` 卡片出现；无签名 `::CB::` 不发送；篡改/重放被拒；签名后单次放行 |
| S-IM-WA-1 签名 | WhatsApp | `X-Hub-Signature-256` 校验通过；篡改 body 负控制 403 |
| S-IM-WC-1 三通道 | 企业微信 | 回调 SHA1/AES-CBC 解密正确；`kf` 通道可达；错误 AES Key 负控制失败关闭 |
| S-IM-* 重放/超时 | 全部 | 重复回调不产生二次副作用；平台重试窗口内幂等 |

### 3.4 在线模型 Provider

| 用例 | 步骤 | 通过判据 |
| --- | --- | --- |
| S-LLM-1 探测 | 配置测试 Key → 触发探测 | 状态 healthy；`/api/admin/bots/{id}/binding` 返回探测结果 |
| S-LLM-2 正常推理 | 一条受限 prompt | 返回内容非空；审计只记模型/用量，不记正文 |
| S-LLM-3 故障转移 | 将主 Provider 指向不可达端点 | 自动切备用；告警可读；不阻塞其他 Bot |
| S-LLM-4 密钥错误 | 错误 Key 负控制 | 探测失败且计错误指标；不出现 500 或密钥回显 |

### 3.5 回滚演练（staging）

1. 在 staging 完成 3.1–3.4 后，取 `--backup` 并记录 schema 版本；
2. 部署目标版本（RC）→ 冒烟（Cookie 登录、一次带 CSRF 的写操作、一次 CLI 启停）；
3. 回滚：停止服务 → 重新部署 `v1.2.0`（`093ec62`）→ 启动；
   本变更集不改 schema（v15），数据库无需回退；若期间已升 schema，按
   `docs/BACKUP.md` §6：停止 → 旧程序 → 恢复升级前冷备（新程序拒绝降级恢复）；
4. 复核：`GET /ready` 200 且 schema 一致；测试 Bot 列表与消息计数恢复到备份点。

## 4. 验收与证据归档

- 每条用例给出：执行时间、环境指纹（版本/SHA/schema）、请求与响应要点、
  脱敏日志摘录、结论 PASS/FAIL/BLOCKED。
- 全部完成后在 `POST-V1.2.0-TEST-RESULTS.md` 新增章节记录真实数字与 Run/日志链接；
  未执行项继续标 NOT CONFIGURED。
- **禁止**把本计划中的任何用例预先标为 PASS；平台侧不可达时就是 BLOCKED。

## 5. 停止条件

遇到以下情况立即停止并报告，不继续：

- 需要把测试凭据/回调暴露到生产或共享环境；
- 平台要求真实用户授权（WhatsApp 商业验证等）且无测试号可用；
- 回滚验证发现数据不可恢复；
- 需要修改已发布 Tag 或生产部署。
