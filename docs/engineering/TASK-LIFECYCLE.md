# 统一任务生命周期（TASK-LIFECYCLE）

实现：`studio/app/task_lifecycle.py`。测试：`studio/app/selftest_tasks.py`（组名
`task_lifecycle`，63 条断言）。数据库：`SCHEMA_VERSION = 16`。

本模型是**内部控制面**：它编排跨产品的任务流，但绝不复写协议。外部传输一律经
`PAPNodeAdapter`（12 键 `field=value` 信封）或 `PAPSuiteAdapter`（9 键 Canonical JSON
信封）按原协议封装；两套信封与签名算法在代码层物理隔离，不共享任何签名字面量。

## 1. 状态机（16 态）

```
CREATED → VALIDATING → PENDING_APPROVAL → APPROVED → QUEUED → DISPATCHING
        → ACCEPTED → RUNNING → CALLBACK_PENDING → SUCCEEDED / FAILED
任意非终态 → CANCEL_REQUESTED → CANCELLED；CREATED/VALIDATING → EXPIRED / REJECTED；
PENDING_APPROVAL/APPROVED/QUEUED → REVOKED。
```

六终态：`SUCCEEDED`、`FAILED`、`REJECTED`、`CANCELLED`、`EXPIRED`、`REVOKED`。
**终态一律没有出边**（`TASK_TRANSITIONS` 中为空元组），由 `transition()` 显式拒绝
`unexpected_status`，历史不可被后续回调「复活」。

允许跃迁表（权威来源 `TASK_TRANSITIONS`）：

| 从 | 到 |
|----|----|
| CREATED | VALIDATING, CANCEL_REQUESTED, EXPIRED |
| VALIDATING | PENDING_APPROVAL, QUEUED, REJECTED, CANCEL_REQUESTED, EXPIRED |
| PENDING_APPROVAL | APPROVED, REJECTED, CANCEL_REQUESTED, EXPIRED, REVOKED |
| APPROVED | QUEUED, CANCEL_REQUESTED, EXPIRED, REVOKED |
| QUEUED | DISPATCHING, CANCEL_REQUESTED, EXPIRED, REVOKED |
| DISPATCHING | ACCEPTED, FAILED, CANCEL_REQUESTED |
| ACCEPTED | RUNNING, CALLBACK_PENDING, FAILED, CANCEL_REQUESTED |
| RUNNING | CALLBACK_PENDING, FAILED, CANCEL_REQUESTED |
| CALLBACK_PENDING | SUCCEEDED, FAILED |
| CANCEL_REQUESTED | CANCELLED |

`DISPATCHING` 没有通往 `QUEUED` 的回边：派发失败按 `FAILED` 记账（原因码随
`error_code` 落库），避免「发送结果未知」被静默重试成重复执行。

## 2. 审批：密码学绑定（ApprovalService）

- **算法**：Ed25519。签名域分离前缀 `APPROVAL_BINDING_DOMAIN = b"popopx.task-approval.v1\n"`，
  与控制面其余签名互不可替换。审批种子由 `derive_approval_seed` 从服务端主种子派生
  （`b"popopx.task-approval.seed.v1\n" + raw` 的 SHA-256），客户端不持有、不回显。
- **绑定内容**：`task_id`、`capability`、`owner_identity`、目标集指纹（每个目标的公钥
  指纹，排序后进签名体）、`expires_at`、一次性标记。批准即固定 scope；派发时按当前
  任务重新计算 scope 并比对，任一字段漂移 → `approval_scope_mismatch`。
- **校验顺序**（`_check_usable`，先拒绝后放行）：
  1. 审批已 `revoked` → `approval_revoked`
  2. 绑定签名验证（任何字段被改 → `approval_signature_invalid`）
  3. 已过期 → `approval_expired`
  4. 已消费（一次性）→ `approval_consumed`
  5. 能力不匹配 → `approval_capability_mismatch`
  6. owner 不匹配 → `approval_owner_mismatch`
  7. 目标指纹集不匹配 → `approval_scope_mismatch`（`None` 按空清单严格比对）
- **身份核对先于幂等短路**：对已 `APPROVED` 任务的重复批准会返回 `duplicate=true`，
  但**错误身份必须在幂等短路之前被 403 拒绝**——已批准的任务也不许把错误身份回执成成功。
- **一次性消费点**：只在 `DISPATCHING` 跃迁时 consume。派发前失败（目标未就绪等）
  不消耗审批，可修复后重派；已消费后再批准 → `approval_consumed`。
- 撤销/过期同样纳入 `_latest_granted` 的取数（`granted/consumed/revoked/expired`），
  让拒绝原因具名，而不是笼统的 `approval_missing`。

## 3. 幂等与去重

| 层 | 机制 |
|----|------|
| 任务创建 | `idempotency_key` 唯一。同键同请求 → 返回原任务（`duplicate`）；同键异请求 → `409 idempotency_conflict` |
| 机器回调 | `task_callback_seen(task_id, channel, dedupe_id)` 唯一。Node 用信封 `message_id`，Suite 用信封 `nonce`；重复回调 → `409`（`callback_replayed` / `replayed_nonce`），状态不变 |
| Suite nonce 持久化 | `task_nonces` 落库（跨重启有效），过期清扫；自检覆盖「重启后重放仍拒」 |
| 审批回执 | `::CB::ppxok_<task_id>` / `ppxno` 重放幂等（E3 章节） |

幂等键与 ID 的形状：`^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$`；能力
`^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){0,7}$`；请求体上限 12 MiB。

## 4. 事务 Outbox（EventOutbox）

- 状态写入与事件写入**同一事务**（`transition()` 内完成），离线不丢事件。
- `dedupe_key = task_id:event_type`；事件名见表 `EVENT_BY_STATE`（如 `task.approved`、
  `task.dispatched`、`task.succeeded`）。
- `EVENT_PAYLOAD_KEYS` 白名单：`task_id/channel/capability/status/target/owner/
  approval_required/scope/expires_at/error_code`——**正文与密钥没有入口**。
- 退避：`min(300, 2^attempts)` 秒；`max_attempts=10` 后置 `dead`。
- 投递：`POST /api/admin/tasks/outbox/drain` 把 due 事件交给宿主的 outbox sink；
  离线期间事件保持 pending，重新上线补发（自检覆盖断链→恢复补发）。

## 5. 零明文审计（AuditService）

`task_audit` 只落：`task_id`、状态迁移对、`verdict`（`AUDIT_VERDICTS` 十类：
transition/denied/approval_granted/approval_revoked/approval_expired/callback_accepted/
callback_duplicate/verify_ok/verify_failed/sweep）、原因码与 ≤128 字符摘要。
自检含**全库列零明文扫描**：以 canary（聊天正文、API key、审批种子）灌入请求，
扫描全部表全部列断言零命中（仅 `lifecycle_tasks.request_json` 承载任务请求本身，
属业务数据而非日志，且不出现在任何事件/审计/回调路径）。

## 6. 数据模型（schema v16 新增 9 表）

`lifecycle_tasks`（含 `request_json`、`scope_json`、`error_code`、`expires_at`）、
`task_approvals`（绑定签名、scope、状态）、`task_outbox`（事件、退避、dead）、
`task_audit`、`task_callback_seen`、`task_nonces`、`pap_nodes`、`pap_services`、
`pap_service_keys`。迁移由 `schema_migrations` 版本表守护，重复执行幂等（自检断言
v16 序列与二次 migrate 零差异）。

## 7. HTTP 面

管理路由（全部要求 `X-Studio-Token`；`{task_id}` 路由之前注册固定路径）：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/tasks` | 列表（public view，无请求正文） |
| POST | `/api/admin/tasks` | 创建；`PENDING_APPROVAL` 时随响应返回确认卡片 |
| GET | `/api/admin/tasks/stats` | 分状态计数 |
| GET | `/api/admin/tasks/{id}` | 详情：任务 + 审批 + 审计 |
| POST | `/api/admin/tasks/{id}/approve|reject|revoke` | 审批链（approve 需 `approver_identity` 与 owner 一致） |
| POST | `/api/admin/tasks/{id}/cancel|confirm-cancel` | 取消请求 / 确认取消 |
| POST | `/api/admin/tasks/{id}/dispatch` | APPROVED→QUEUED→DISPATCHING→ACCEPTED；失败 `FAILED` |
| GET/POST | `/api/admin/tasks/outbox`、`/outbox/drain` | Outbox 查看与投递 |
| POST | `/api/admin/tasks/sweep` | 过期清扫（EXPIRED） |

机器回调（签名自证，无管理令牌；限流按源）：`POST /api/pap/v1/tasks/node-callback`
（`CallbackVerifier`：验签 + 时间窗 + 钉扎 + 重放）、`POST /api/pap/v1/tasks/suite-callback`
（`PAPSuiteAdapter.verify_callback`：验签 + nonce + `pap.callback` 能力归一）。
两条回调都**先验签后记账**，验签失败返回 401 且状态不变。

## 8. 测试证据映射

`task_lifecycle` 组（63 条）覆盖：schema v16 与迁移幂等、非法跃迁、路径穿越/坏幂等键/
坏通道/缺 owner、幂等与冲突、审批全链（错误身份 403、异种子验签失败、scope 篡改、
目标集不符、一次性消费、过期、撤销）、happy path 至 SUCCEEDED、重复回调幂等、
失败回调、拒绝/吊销/取消链、Outbox 同事务与白名单与离线补发、全库零明文扫描、
nonce 重启持久、stats/list。HTTP 层由 TestClient 冒烟（28 项）在 Mock E2E 层复核。
矩阵见 [E1-E3-E2E-REPORT.md](E1-E3-E2E-REPORT.md)。
