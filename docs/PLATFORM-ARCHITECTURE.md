# 独立开放 Agent 平台：架构、协议与数据模型

适用版本：schema v17 / 自检 48 组 14265 条断言。Phase 0 审计与缺陷台账见
[`INDEPENDENT-PLATFORM-AUDIT.md`](INDEPENDENT-PLATFORM-AUDIT.md)。

## 1. 总体原则

1. **本地优先**：执行、编排、审批、取消、恢复全部在本进程 + 本机 SQLite 内闭环；
   任何外部通道（Chat / Mac Node / Service Suite / 外部 PAP）离线都不会阻塞本地运行。
2. **单一事实源**：任务状态只由 `TaskOrchestrator` 的 16 态状态机改写；派发作业
   只由 `TaskDispatchWorker` 认领；`dispatch_jobs` 是唯一的待派发事实。
3. **回执 ≠ 成功**：远端通道只证明「对端接收」，只有状态查询/回调验证过的结果
   才算成功；取消同样要回执，不支持取消就如实标注 `supported=False`。

```
浏览器控制台 / Open API / PAP 通道 / 工作流触发
        │
┌───────▼─────────────────────────────────────────────────────────────┐
│ TaskRuntime（唯一派发入口）                                          │
│  submit → 校验 → TaskOrchestrator 16 态 → dispatch_jobs(事务)        │
├─────────────────────────────────────────────────────────────────────┤
│ TaskDispatchWorker（租约 30 s / 心跳 / 退避 / DLQ / recover）        │
│  QUEUED → DISPATCHING（审批唯一消费点）→ ExecutorRegistry            │
├───────────────┬───────────────┬────────────────┬────────────────────┤
│ local         │ provider/mcp  │ plugin         │ remote_node /      │
│ 进程内执行     │ 供应商/MCP 通道│ 插件总线        │ external_service   │
└───────────────┴───────────────┴────────────────┴────────────────────┘
        │                                        │
   SQLite WAL（v17）                     PAP v1（pap.v1，可选）
   dispatch_jobs / dispatch_events        Chat / Node / Service /
   workflow_* / tool_registry /           External PAP 四条独立适配器
   bot_* 隔离表 / guest_* / rate_hits     断连只影响该通道
```

## 2. 模块地图

| 模块 | 职责 |
| --- | --- |
| `executors.py` | `AgentExecutor` 八方法契约；`ExecutionRequest/Handle/Result/CancelReceipt`；六种执行器与 `ExecutorRegistry` |
| `task_runtime.py` | `TaskRuntime`（submit/approve/cancel/get）与 `TaskDispatchWorker`（租约、心跳、退避、DLQ、恢复） |
| `task_lifecycle.py` | 既有 16 态 `TaskOrchestrator`、审批绑定、事务 Outbox（本平台复用，不改语义） |
| `workflow_runtime.py` | 工作流 v2：Draft / Published / Run、控制流、审批暂停/续跑、触发、检查点 |
| `tool_registry.py` | 统一工具注册表、每 Bot 授权/策略/配额/限速、Secret Vault、签名回执 |
| `platform_adapters.py` | PAP v1 四条可选适配器与 `AdapterHub`（状态只读、探测显式） |
| `operations_center.py` | 六面板运维中心 + `/api/admin/ops/*` |
| `persistent_state.py` | `RateHitStore` 等持久化计数（访客限流 fail-closed） |

## 3. 执行器契约

所有执行器实现同一组方法：`initialize()` / `validate(request)` / `start(request)`
/ `wait(handle, timeout=)` / `cancel(handle)` / `get_status(handle)` /
`recover(handle)` / `dispose()`。执行器不写任务状态、不写审计、不决定审批。

| kind | 目标 | 取消 | 语义要点 |
| --- | --- | --- | --- |
| `local` | 进程内函数 | 支持 | 取消会取消内部任务、等待退出并执行清理钩子 |
| `provider` | Loopback/https 供应商 | 支持 | 只走白名单探测策略，密钥不过审计 |
| `mcp` | MCP 风格工具服务 | 支持 | 请求/响应过输入输出 schema |
| `plugin` | 插件总线 | 支持 | 复用插件隔离与脱敏 |
| `remote_node` | Mac Node（PAP） | **不支持** | 协议无取消/无查询；只有注入回调状态探针才等待真实结果，否则 `remote_result_unverified` |
| `external_service` | Service Suite（PAP） | **不支持** | 同上；派发回执只代表接收 |

`ExecutorRegistry` 未注册时抛 `executor_unknown`，注册但未启用时抛
`executor_disabled`；不会静默退化成本地执行。

## 4. 任务状态与派发

- 状态机：16 态 `CREATED / VALIDATING / PENDING_APPROVAL / APPROVED / REJECTED /
  QUEUED / DISPATCHING / ACCEPTED / RUNNING / CALLBACK_PENDING / SUCCEEDED /
  FAILED / CANCEL_REQUESTED / CANCELLED / EXPIRED / REVOKED`。主链
  `CREATED → VALIDATING → QUEUED → DISPATCHING → ACCEPTED → RUNNING → SUCCEEDED`；
  终态 `SUCCEEDED / FAILED / REJECTED / CANCELLED / EXPIRED / REVOKED` 无出边。
- 建单时目标集合生成 `scope.targets_sha256`；Ed25519 审批绑定该指纹。
  **一次性审批的唯一消费点**是不可回退的 `DISPATCHING` 跃迁；入队复核
  `consume=False`，避免批准后派发报 `approval_consumed`。
- 作业表：`dispatch_jobs`（状态、优先级、`next_attempt_at`、`lease_owner`、
  `lease_expires_at`、`heartbeat_at`、`max_attempts`）与 `dispatch_events`
  （每次认领/完成/失败的零明文事件）。
- Worker：`run_once()` = `recover()` + `claim()` + `process()`；租约 30 s，处理中
  持续心跳；失败按指数退避重排，`JOB_MAX_ATTEMPTS=5` 之后进 DLQ
  （`dead_letters()` 可查）。崩溃后 `recover()` 把过期租约的作业退回队列，并把
  已过派发边界的任务按超时/取消回执收敛。
- 取消：`TaskRuntime.cancel` 对支持取消的执行器发真实取消并等待清理，回执包含
  `supported/confirmed` 与原因；迟到的执行结果经 `_complete_task` 与取消请求对账，
  不覆盖终态。远端执行器只把 `CANCEL_REQUESTED` 记为请求，不伪造确认。

## 5. 工作流引擎 v2

- **版本化**：`save_draft()` 校验并暂存；`publish()` 冻结为不可变版本；
  `rollback(workflow_id, version)` 以旧版本发布新版本（审计记录来源版本）。
  运行记录 `version`，发布后的图不可被原地修改。
- **节点类型**：`trigger / expert / tool / output / condition / parallel / loop /
  subworkflow / approval / noop`；图上限 64 节点，循环 ≤50 次，子流程深度 ≤3，
  条件表达式只用 AST 白名单函数（`len/str/int/float/bool/min/max/abs/sorted/round`）。
- **运行记录**：`workflow_run_records`（版本、输入/输出、检查点、`trace_id`、
  `correlation_id`、6 种状态）；`workflow_run_nodes` 以
  `(run_id, node_id, attempt)` 为主键记录输入/输出、执行器、错误码、耗时。
  每次节点调用有独立序号，循环/并行/续跑不会撞幂等键。
- **控制流**：condition（then/else）、parallel（多分支顺序汇合）、loop（有界）、
  subworkflow、`input_map` 数据映射；节点级 `retry.attempts(1–5)` + 退避、
  `fallback`、`catch`。
- **审批暂停/续跑**：approval 节点把运行置为 `awaiting_approval` 并落检查点；
  `resume()` 校验 Ed25519 绑定后从检查点续跑。检查点上限 256 KiB，超出即失败关闭。
- **触发**：Cron（`fire_due()` 按桶去重，`workflow_trigger_state` 记账）与
  `trigger_event()` 事件触发；同一触发键不会重复起跑。
- 工具节点经 `ToolRegistry.authorize` 逐次验权，拒绝收敛为 `tool_denied`。

## 6. 工具注册表与每 Bot 隔离

字段：`tool_id, name, description, input_schema, output_schema, provider,
execution_target, permissions, timeout, risk_level, version, enabled`。

`authorize(bot_id, tool_id, ...)` 的检查顺序（任一失败即拒绝，fail-closed）：

1. bot 存在 → 工具存在且启用；
2. 该 Bot 的 grant 存在且启用 → 请求权限 ⊆ 声明权限 ⊆ 授予权限；
3. 文件作用域：`file.read/file.write` 必须命中 `bot_runtime_policies.file_roots`
   且目标路径解析后仍在根内；
4. 域名作用域：network 类目标必须命中 `allowed_domains`；
5. 配额：`consume_quota`（`bot_usage_counters`）超限即 `quota_exceeded`；
6. 速率：`platform_rate_hits` 滑动窗口超限即 `rate_limited`。

Secret Vault：`bot_secrets` 每 Bot 独立命名空间，AES-256-GCM 信封落库，
`resolve_secret_refs` 只解析本 Bot 的引用；跨 Bot 读取返回
`secret_unavailable/secret_not_found`，不区分「不存在」与「无权」。回执用
`signed_receipt()` 生成 Ed25519 签名，`verify_receipt()` 可离线复核。

## 7. 适配器与 PAP 兼容性

- 协议版本常量 `PAP_PROTOCOL_VERSION = "pap.v1"`，与产品 `VERSION` 解耦：
  升级产品版本不改变协议承诺。
- 四条通道 `ChatAdapter / NodeAdapter / ServiceAdapter / ExternalPAPAdapter`
  各自 `enable/disable`，互不依赖。
- `status()` 纯读内存态，不建 socket；`probe()` 才发一次 ≤5 s 的只读探测，
  失败只记录在本适配器（`reachable=failed` + 错误码），不抛出、不阻塞。
- `reachable` 取值：`not_configured / unknown / ok / failed / skipped`。
  Integration Center 直接展示该字段；断连/不兼容只影响该通道，本地执行不受影响。
- 与既有 PAP 信封/签名（Service Suite 9 键信封、Mac Node 12 键信封）完全兼容：
  适配器是传输与状态层，不改任何签名字节。

## 8. 运维中心（Operations Center）

| 面板 | 内容 |
| --- | --- |
| Bot Fleet | 每 Bot 状态、端口、运行策略与 grant 摘要 |
| Workflow Monitor | 草稿/发布版本、最近运行、awaiting_approval 与失败原因 |
| Task Center | 16 态分布、DLQ、最近作业与取消回执 |
| Integration Center | 四条适配器的 enabled/configured/reachable/last_error |
| Security Center | 审批绑定、拒绝审计、Secret 元数据（无明文） |
| Resource Center | 配额、速率窗口、存储与 schema 版本 |

路由（管理令牌；Cookie 会话需 `X-CSRF-Token`）：`GET /ops`、
`GET /api/admin/ops/panels`、`GET /api/admin/ops/trace?trace_id=`、
`GET /api/admin/ops/adapters`、`POST /api/admin/ops/adapters/probe`、
`POST /api/admin/ops/adapters/toggle`。`trace` 接受
`trace_id / task_id / correlation_id / job_id / run_id`（至少一个），返回跨任务、
作业、工作流与审计的串联。

## 9. 数据模型（schema v17）

新增 14 张表，全部为增量迁移，不改写既有列：

`dispatch_jobs`（+3 索引）、`dispatch_events`、`workflow_drafts`、
`workflow_versions_v2`、`workflow_run_records`、`workflow_run_nodes`、
`workflow_trigger_state`、`tool_registry`、`bot_tool_grants`、
`bot_runtime_policies`、`bot_secrets`、`bot_usage_counters`、
`platform_rate_hits`、`guest_session_bindings`。

**迁移**：启动时 `migrate()` 逐版本事务执行；v16→v17 只有 `CREATE TABLE/INDEX`，
可重复执行（幂等）。升级前用旧程序做冷备份；`/ready` 返回 200 且报告 v17 即成功。

**回滚**：停下 → 换回旧程序 → 用旧程序的 `--restore` 恢复升级前备份。新程序
拒绝恢复高于自身版本的备份（`拒绝降级恢复`）。演练见 `docs/BACKUP.md` §6。

## 10. 安全与失败关闭

- 无审批不派发；审批绑定目标指纹、一次性、可撤销、可过期。
- 工具调用逐次验权；未知工具/未知 Bot/未配置策略一律拒绝，没有隐式继承。
- 外部输入（PAP 回调、Webhook、访客链接）在边界验签/验 nonce；重放表持久化。
- 审计只落字段名、错误码与哈希；不落 Secret、聊天正文或文件内容。
- 适配器、Provider、远端通道故障都收敛为稳定错误码，不把异常栈带出进程。

## 11. 验证边界

离线自检 48 组 / 14265 条断言覆盖：执行器契约与 `LocalExecutor` 的真实执行、
远端执行器在注入传输上的协议语义（回执 ≠ 成功、不可取消如实上报）、任务状态机
与派发 Worker、工作流 v2、工具注册表与每 Bot 隔离、适配器状态/探测、六面板与
trace、限流历史跨重启与 PAP nonce 跨实例重放拒绝。**未验证**：provider / mcp / plugin 执行器接真实
服务、与真实 Chat / Mac Node / Service Suite 进程的在线互通、真实 `popopx-cli`
端到端回执、生产部署与真机浏览器。这些边界在 README 与 PAP-V1 中同样标注为
BLOCKED。
