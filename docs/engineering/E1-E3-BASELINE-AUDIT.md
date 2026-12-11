# E1–E3 基线审计（Phase 0）

审计日期：2026-12-11。基线提交：`bf4d8f448422678bcb59285ad51c783e270d8d62`（`main`）。
本轮全部改动叠加在该提交之上、尚未提交；工作区三个受保护未跟踪文件
（`prompt.md`、`1207upprompt.md`、`docs/readme-liquid-glass-draft.md`）保持原样。

## 1. 审计范围与方法

只读审计了八个模块与 `docs/PAP-V1.md`，逐项核对协议事实（信封键集、签名算法、
防重放与时间窗、地址策略、回调校验），再对照 Phase 1–4 的需求找出缺口。
所有结论均可由引用的源码位置复核；数字均为本机实测，命令随文给出。

| # | 模块 | 审计结论（协议事实） | 与本轮的关系 |
|---|------|----------------------|--------------|
| 1 | `studio/app/pap_node.py` | 12 键任务信封（`pap_version/message_id/task_id/sender/sender_key/target_node/capability/issued_at/callback_url/payload/payload_sha256/signature`）；`field=value` 文本签名；`message_id` 防重放；±120 s 时间窗（`REPLAY_WINDOW_SECONDS`）；`NODE_CAPABILITIES` 三能力闭集；`PAYLOAD_FIELDS` 四字段闭集；8 MiB 载荷上限；`X-PPX-Token`；`validate_node_url` SSRF 策略（回环默认放行、私网需 `allow_private` + 钉扎公钥、域名仅私网 IP 字面量、https 或回环 http） | **原样复用**，未改一个字节 |
| 2 | `studio/app/pap_suite.py` | 9 键信封；Canonical JSON Ed25519 签名；`nonce` 单次消费；±5 min 时钟偏移；64 KiB 载荷、12 层嵌套上限；`SUITE_PRODUCTS` 四产品；`INBOUND_CAPABILITY="bot-studio.status.read"`、`CALLBACK_CAPABILITY="pap.callback"` | **原样复用**，未改一个字节 |
| 3 | `studio/app/eco_dispatcher.py` | 既有直连派发路径（无统一任务账本）：调用即发，不落库、不可审批、不可重放取证 | 保留；新任务通道旁路复用其 suite client 工厂 |
| 4 | `studio/app/eco_admin.py` | 既有 `/api/admin/pap/*`、`/api/admin/self-update/*`、legacy `POST /api/pap/v1/node-callback`；全部管理路由要求 `X-Studio-Token` | 在其上增补 tasks/nodes/services 路由与两条任务回调，legacy 路由不动 |
| 5 | `studio/app/eco_cards.py` | ECO 卡片构造/解析，`::CB::` 回执通道 | 复用 `::CB::ppxok/ppxno` 通道语义 |
| 6 | `studio/app/task_lifecycle.py` | 既有 Agent 任务生命周期（含状态/审批/审计/outbox 概念），无跨通道统一模型 | 扩展为 16 态统一编排器（下文 §3） |
| 7 | `studio/app/db_schema.py` / `database.py` | SQLite WAL、`schema_migrations` 版本化迁移 | 迁移到 **SCHEMA_VERSION=16**，新增 9 张表 |
| 8 | `studio/app/main.py` / `config.py` | `build_stack` 装配；`Settings` 带 `eco_*` 字段；`require_admin/token_ok` | 装配任务栈（适配器为可选项，缺配置即不装配） |
| 9 | `docs/PAP-V1.md` | 两套 PAP v1 通道的权威描述（信封/签名/校验/发现/HTTP 面/已验证与未验证清单） | 追加任务集成面（§5），原有内容不动 |

## 2. 审计发现的缺口（Phase 1–4 的需求来源）

1. **无跨通道统一任务模型**：Node 与 Suite 各有协议模块，但「创建 → 审批 → 派发 →
   回调 → 终态」没有一份落库的账本；回调验签与任务状态之间没有绑定。
2. **审批无密码学绑定**：既有审批是应用层状态，无法证明「批的就是这条任务、这批目标」。
3. **无事务 Outbox**：事件（状态变更通知）与状态写入不在同一事务，离线期间事件丢失。
4. **审计可能落明文**：需要把「正文/密钥永不入库」变成结构性约束，而不是约定。
5. **节点注册无信任生命周期**：mDNS 发现即用会引入冒名节点；需要指纹钉扎与 6 态。
6. **服务侧无密钥轮换/吊销**：Hub 公钥一次性信任，无法轮换、无法吊销。
7. **Suite 出站无数据最小化**：`object_refs/params` 直传会把正文/密钥带到 Hub。
8. **Chat 侧无版本化确认卡片**：审批卡片与任务绑定、幂等回执、状态原位更新均缺。

## 3. 本轮交付的架构落点

- **16 态任务状态机**（`TASK_TRANSITIONS`，六终态无出边），唯一写入口
  `TaskOrchestrator.transition`；详情见 [TASK-LIFECYCLE.md](TASK-LIFECYCLE.md)。
- **审批密码学绑定**：Ed25519、域分离前缀 `b"popopx.task-approval.v1\n"`、种子经
  `derive_approval_seed` 派生；审批 scope（能力/owner/目标指纹/有效期）进签名体。
- **事务 Outbox**：`dedupe_key = task_id:event_type`，事件载荷字段白名单
  `EVENT_PAYLOAD_KEYS`（无正文入口），指数退避 `min(300, 2^attempts)`，10 次进 dead。
- **零明文审计**：`task_audit` 只存状态、原因码与 ≤128 字符摘要；自检含全库列 canary 扫描。
- **E1**：`MacNodeRegistry`（6 态 + mDNS 仅候选 + 指纹钉扎）+ `PAPNodeAdapter` +
  `CallbackVerifier`；详见 [E1-MAC-NODE.md](E1-MAC-NODE.md)。
- **E2**：`ServiceRegistry`（trusted/rotated/revoked，双钥窗口）+ `sanitize_suite_payload`
  四类字段 + `PAPSuiteAdapter`；详见 [E2-SERVICE-SUITE.md](E2-SERVICE-SUITE.md)。
- **E3**：`chat_task_cards`（`popopx.taskcard.v1`、`ppxtk1_<digest>` 稳定卡号、
  7 字段 2 动作、`ppxok/ppxno` 幂等回执）；详见 [E3-CHAT-INTEGRATION.md](E3-CHAT-INTEGRATION.md)。
- **协议双轨不动**：PAP Node 与 PAP Suite 的信封/签名代码零改动；内部统一模型只做
  编排，出站仍分别经 `PAPNodeAdapter` / `PAPSuiteAdapter` 按原协议封装。

## 4. 基线测量（全部本机实测）

| 仪器 | 命令 | 结果 |
|------|------|------|
| 自检（Phase 0 起点） | `cd studio && ../.venv/bin/python -m app.main --self-test` | **41 组 / 13444 断言 / 0 失败 / exit 0 / ~30.6 s** |
| 自检（本轮交付） | 同上 | **43 组 / 13578 断言 / 0 失败 / exit 0 / 34.1 s**（新增 `task_lifecycle` 63、`eco_adapters` 71） |
| 安全回归 | `cd studio && ../.venv/bin/python tests/security_regression.py` | **82 条断言，SEC_EXIT=0** |
| 数据库升级演练 | `cd studio && ../.venv/bin/python tests/db_upgrade_drill.py` | **65 条断言，DRILL_EXIT=0** |
| 控制台 Vitest | `cd console && npm test -- --run` | **5 文件 / 31 测试全过，npm exit 0** |
| HTTP 全链冒烟 | 仓外一次性 harness（FastAPI `TestClient` + 假 transport，未入库） | **28 项断言全 PASS** |

计数钉说明：`ci.yml` / `release.yml` / `README.md` / `README.zh-CN.md` / `docs/DEPLOYMENT.md` /
`CONTRIBUTING.md` 中的 43/13578 已随本轮同步重钉；`CHANGELOG.md:118` 是历史发行记录，
按惯例不改。

## 5. 真实联调环境取证（BLOCKED 判定依据）

任务书允许的阶段目标是自托管控制面本身；E1/E2/E3 的 Real E2E 需要外部进程/设备参与，
本机取证如下（2026-12-11）：

1. `lsof -nP -iTCP:8766 -sTCP:LISTEN` → `Python 85016 … TCP 127.0.0.1:8766 (LISTEN)`；
   `curl -s http://127.0.0.1:8766/` → `hello`。**该监听是一个返回 `hello` 的无关服务，
   不是 Mac Node worker**（PAP Node 不接受无签名的裸 GET）。
2. `ls .env` → 不存在。仓库没有任何 `.env`，`ECO_NODE_URL` / `ECO_SUITE_URL` /
   `ECO_SUITE_TOKEN` 均未配置；`build_stack` 在缺少这些配置时不装配对应适配器。
3. 本机没有运行中的 POPOPX Chat 客户端/真机，也没有 Service Suite hub 实例。

结论：**E1 Real E2E、E2 Real E2E、E3 真客户端渲染与回执均为 `BLOCKED`**，原因行为
「无真实对端进程/设备参与」，符合任务书「外部进程/设备未参与真实联调的环节必须如实标注」
的要求。不以 Mock 冒烟替代；`Mock E2E` 列只记录 TestClient 假 transport 层的结果。
四列矩阵与逐项状态见 [E1-E3-E2E-REPORT.md](E1-E3-E2E-REPORT.md)。
