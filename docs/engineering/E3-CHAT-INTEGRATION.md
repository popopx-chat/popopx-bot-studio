# E3：POPOPX Chat 集成（确认卡片 / 回执 / 状态推送）

实现：`studio/app/chat_task_cards.py`（卡片构造、回执桥、状态帧）。卡片的传输外壳
复用既有 ECO 卡片通道（`eco_cards.build_card` / `frame_service_card` /
`parse_callback`）。测试：`selftest_tasks.py` 组 `eco_adapters` 中的卡片部分。

## 1. 权威边界（不可逾越）

- **身份、私密通信与最终审批权归 POPOPX Chat**。Studio 不发消息、不代用户点击、
  不伪造回执；它只生成卡片与状态帧，由宿主桥接层送达客户端，客户端回执由
  Chat 端到端会话决定审批人身份。
- 卡片里**没有任务正文**：字段只有任务元数据（见 §2），请求内容不出现在卡片、
  回执或状态帧中。
- 回执的身份不是按钮自带的：`handle_approval_callback(text, approver_identity=...)`
  要求调用方（Chat 桥）传入**已验证的审批人身份**；缺失 → 401
  `approver_identity_required`；与 owner 不符 → 403 `approval_owner_mismatch`。

## 2. 确认卡片（`popopx.taskcard.v1`）

`task_confirmation_card` 仅在任务处于 `PENDING_APPROVAL` 时可构造（否则
`task_not_pending` 409）。结构：

| 部件 | 内容 |
|------|------|
| `card_id` | `ppxtk1_<digest>`——由 `task_id` 稳定映射，同一任务永远同一张卡（状态推送原位更新） |
| 标题/正文 | 「任务授权确认」/ `popopx.taskcard.v1 · 风险 <level>` |
| 字段（7 项） | 任务 ID（mono）、来源（通道 · owner）、目标、能力（含 tier）、权限范围（files/network/write 摘要）、风险等级、授权有效期 |
| 动作（2 项） | `approve`（primary）/ `decline`（secondary），`kind=callback`，payload 为 `::CB::ppxok_<task_id>` / `::CB::ppxno_<task_id>` |
| 过期 | `expires_at_ms` = 任务过期时间（未设则 `card_ttl_seconds` 默认 900 s） |
| 绑定 | `binding` = `SHA-256(b"popopx.task-approval.v1\n" + canonical_json(展示摘要))`（schema/task/channel/capability/target/scope/targets_sha256/owner），用于展示对账；**不进入回执**——回执只带 task_id，绑定校验在服务端 审批 scope 上完成 |

整条消息文本由 `frame_service_card` 生成 ECO 帧；`visible_text` 默认
「任务 <task_id> 待授权」，不含正文。

## 3. 回执（`::CB::ppxok/ppxno`）

`TaskChatBridge.handle_approval_callback`：

1. `parse_callback` 解析；非 `::CB::ppxok/ppxno` → `{"handled": false}`（交还上层）。
2. ref 不以 `task-` 开头 → `{"handled": false, "kind": ..., "ref": ...}`（不吞别人的回执）。
3. `ppxok_<task_id>` → `approve(task_id, approver_identity)`；`ppxno` →
   `reject(..., reason="owner_declined")`。
4. 结果：成功 `{"handled": true, "ok": true, "status": ..., "duplicate": bool}`；
   失败（如 `approval_owner_mismatch`、`approval_consumed`、`approval_expired`、
   终态 `unexpected_status`）→ `{"handled": true, "ok": false, "error": <code>}`。
5. **幂等**：重复点击 ppxok → `duplicate=true`，状态不变；拒绝后批准 → 409。

## 4. 状态推送与 Outbox 补发

- `status_frame(task_id)`：把当前状态渲染为**同一 `card_id`** 的原位更新帧
  （`update=true`），终态卡片去掉按钮、`style=receipt`，错误码进正文。
- `outbox_sink(event)` 订阅 Outbox 事件 → 状态帧。投递由宿主驱动
  （`POST /api/admin/tasks/outbox/drain`）；离线期间事件 pending，上线补发，
  客户端按 `card_id` 幂等刷新即可。
- **取消**：`POST /api/admin/tasks/{id}/cancel` → `CANCEL_REQUESTED` 事件
  （`task.cancel_requested`）→ 状态帧下发；确认执行方停止后 `confirm-cancel`
  → `CANCELLED`。客户端对 `CANCEL_REQUESTED` 的呈现约定为「已请求取消，等待执行方确认」。

## 5. 客户端消费规范（iOS / Android / macOS）

| 职责 | 要求 |
|------|------|
| 渲染 | 只渲染卡片 `fields/actions`；不解析、不展示任务请求正文（卡片根本没有） |
| 按钮 | `action.kind=callback` 时，点击把 payload 原文作为回执消息回传；端上不得改写 ref |
| 身份 | 回执随 Chat 会话上行，审批人身份由 Chat 端到端层给出；客户端不得在 payload 里自报身份 |
| 幂等 | 按 `card_id` 原位更新；重复帧、乱序帧无害（服务端回执去重 + 状态机拒绝回退） |
| 过期 | `expires_at_ms` 到点后禁用按钮；服务端同样会以 `approval_expired` 拒绝迟到的批准 |
| 安全 | 不缓存审批决策为「本地已批」；一切以服务端回执结果为准（按钮状态变化 ≠ 审批通过） |

## 6. 真实联调状态：BLOCKED（附取证）

本机没有运行中的 POPOPX Chat 客户端或真机；无法验证真客户端对 `popopx.taskcard.v1`
的渲染、`::CB::ppxok/ppxno` 真机回传与离线补发的端到端体验。**Real E2E = BLOCKED**。

已覆盖的替代证据：单元/宿主层 = 卡片 7 字段/2 动作/`ppxok_` 绑定/ECO 帧/无正文、
`ppxok` 幂等/错身份 403/`ppxno → REJECTED`/非任务回执交还/状态帧同卡；Mock E2E =
TestClient 冒烟中 create 返回卡片、approve/reject 链与 Outbox/stats 路由全 PASS。
真客户端渲染与真机回执**不作任何已完成声明**，见 [E1-E3-E2E-REPORT.md](E1-E3-E2E-REPORT.md)。
