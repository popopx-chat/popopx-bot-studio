# 独立开放 Agent 平台：Phase 0 审计与交付记录

日期：2026-12-12。基线：`main @ 7a4bb11`（Push CI `48811452179` 7/7，
自检 43 组 / 13578 条断言 / 0 失败，schema v16）。本审计在同一基线的特性分支
`feat/independent-agent-platform` 上完成，未改动 `main`、标签或 Release。

## 1. 目标与判定标准

「独立开放 Agent 平台」要满足三条硬约束：

1. **生态对等**：Bot Studio、Mac Node、Service Suite 是三个可独立运行的模块。
   Bot Studio 不得成为强制中央控制面；Chat / Mac Node / Service Suite 全部离线时，
   建单、编排、执行、取消、恢复必须仍然可用。
2. **单一事实源**：所有通道（本地、Open API、PAP、工作流节点）共用同一套任务
   状态机与派发边界；回执 ≠ 执行成功，取消是真实资源回收。
3. **诚实可观测**：Operations Center 的面板必须显示真实适配器可达性；Mock /
   协议级测试不得冒充真实跨产品 E2E。

## 2. 审计发现的缺口（实现前）

| # | 缺口 | 证据 |
| --- | --- | --- |
| A1 | 执行路径分散：编排器投影、工作流离线执行、运行时直发各有一套调用方式，没有统一的 `initialize/validate/execute/cancel/getStatus/recover/dispose` 契约 | `orchestrator_local.py`、`workflows.py`、`agent_runtime.py` 各自直连实现 |
| A2 | 跨进程/跨通道派发没有持久作业队列：无租约、无心跳、无指数退避、无 DLQ、崩溃后无恢复 | 仅有同步函数调用与内存态 |
| A3 | 远端派发（Mac Node / Service Suite）的回执语义没有收敛：协议无取消、无状态查询，旧代码容易把「已接收」当「已成功」 | PAP node 协议限制 |
| A4 | 工作流只有单份可执行图：无 Draft / 不可变 Published 版本 / 回滚，无运行级节点记录，无条件/循环/子流程，无 Cron/事件触发，无检查点续跑 | `workflows.py` 仅保存+离线执行 |
| A5 | 工具权限分散在 `ResourceGate`、`capability_scope`、`tool_loop` 三处，没有统一注册表（schema/风险级/权限/超时/版本），也没有每 Bot 的配额、速率与 Secret 封装 | 三套白名单各自为政 |
| A6 | 每 Bot 隔离只到目录与端口；运行期策略、配额、Secret 引用、文件作用域没有平台级强制点 | `bot_supervisor.py` 只隔离进程与数据目录 |
| A7 | PAP 通道没有独立于产品版本的协议版本常量，也没有可分别开关、如实展示可达性的适配器面板 | 协议代码与产品版本耦合在文档层 |
| A8 | 运维视图碎片化：没有六面板中心，也没有跨 `trace_id` / `task_id` / `correlation_id` 的端到端串联 | 各管理页互不引用 |
| A9 | 访客限流只存在内存：进程重启即失忆，nonce/重放保护不是持久化事实 | `guest_portal.py` 原 `_RateLimiter` |

## 3. 本轮的实现与实测

- 统一执行器：`AgentExecutor` 八方法契约 + 六种执行器（local / provider / mcp /
  plugin / remote_node / external_service）。远端执行器 `supports_cancel=False`，
  只有注入回调状态探针才等待真实结果，否则如实返回 `remote_result_unverified`。
- 任务事实源：`TaskRuntime` + `dispatch_jobs`/`dispatch_events`（schema v17），
  `TaskDispatchWorker` 提供租约 30 s、心跳、指数退避、`JOB_MAX_ATTEMPTS=5`、DLQ
  （`dead_letters()`）与 `recover()` 崩溃恢复；QUEUED 之外的重试停留在
  DISPATCHING（已过派发边界），终态由 16 态状态机与 Ed25519 审批共同锁定。
- 工作流 v2：Draft / 不可变 Published / 回滚、`workflow_run_records`、
  `workflow_run_nodes`（主键 `run_id,node_id,attempt`）、串行/并行/条件/有界循环/
  子流程/数据映射/Retry/Fallback/Catch、审批暂停与检查点续跑、Cron 与事件触发。
- 工具注册表：统一 `tool_id,name,description,input_schema,output_schema,provider,
  execution_target,permissions,timeout,risk_level,version`；每 Bot 授权、文件/域名
  作用域（fail-closed）、配额、滑动窗口限速、AES-GCM Secret Vault 引用与签名回执。
- 适配器：`PAP_PROTOCOL_VERSION="pap.v1"` 与产品版本解耦；Chat / Node / Service /
  External PAP 四条通道可分别启停，`status()` 不建 socket，只有显式 `probe()`
  发一次带超时的只读探测；断连/不兼容只影响该通道，本地执行路径不引用适配器。
- 运维中心：`/ops` 六面板（Bot Fleet / Workflow Monitor / Task Center /
  Integration Center / Security Center / Resource Center）与
  `/api/admin/ops/panels|trace|adapters|adapters/probe|adapters/toggle`。
- 持久化防护：`platform_rate_hits` 让访客/工具限流重启不清零；
  `guest_session_bindings` 提供可选的跨重启会话登记；PAP 入站 nonce 经
  `TaskOrchestrator.guard_nonce` 落库，重启后重复投递恒 409；存储不可读时
  fail-closed。

## 4. 新测试暴露并修复的真实缺陷

新组的断言打在真实装配栈（真实 FastAPI、真实 SQLite、真实状态机）上，抓出并修复：

| # | 缺陷 | 修复 |
| --- | --- | --- |
| D1 | 派发作业的载荷丢失：`_job_from_row` 把 `payload_json` 改名为 `payload` 后，`_execute` 仍读旧键，任务以空参数执行 | `_execute` 优先读 `job["payload"]`，旧键仅作回退（`task_runtime.py`） |
| D2 | 审批被消费两次：`_enqueue_approved` 与 DISPATCHING 跃迁各消费一次一次性审批，批准后派发报 `approval_consumed` | 入队只做不消费的复核；唯一消费点固定在不可回退的 DISPATCHING 跃迁 |
| D3 | DISPATCHING 授权未带任务目标：审批范围指纹按建单目标绑定，派发复核却传空目标集 | 派发跃迁传入 `task.target`（或 `executor_ref`）作为绑定目标 |
| D4 | 循环/并行节点幂等键冲突：同一 `(run,node)` 第二次迭代撞上第一次的幂等键，工作流以 `workflow_crashed` 终止 | 每次调用递增 `(run_id,node_id)` 序号，进幂等键/节点记录/`trace_id`，并捕获 `TaskError` 映射为工作流错误 |
| D5 | 检查点续跑的最终输出依赖 `steps` 键序：过 JSON 落库后键序不稳定，恢复可能取错步骤 | `_drive` 独立跟踪 `last_output`，无显式输出节点时取本次实际执行的最后一步 |
| D6 | 运维 API 一律 422：`from __future__ import annotations` 下，局部导入的 `Request` 注解无法在模块全局解析，被当成查询参数 | FastAPI 依赖移到模块顶层 |
| D7 | Bot Fleet 面板的 id 键错位，面板行与真实 Bot 对不上 | 按存储行的真实主键输出 |
| D8 | 工作流工具节点被拒时报 `workflow_crashed`，丢失 `tool_denied` 语义 | `ToolError → WorkflowError("tool_denied")` 收敛映射 |

D1–D5、D8 都会直接影响生产路径，不是测试夹具问题。修复后全部由新断言锁定。

## 5. 门禁与基线对照

| 指标 | 基线 `7a4bb11` | 本次交付 |
| --- | --- | --- |
| 自检组 | 43 | **47**（+`platform_runtime`、`workflow_engine_v2`、`tool_registry`、`ops_center`） |
| 断言 | 13578 | **13885**（+307，未删改任何旧断言） |
| 失败 | 0 | **0** |
| 门禁行 | `合计 13578 条断言，43/43 组，0 条失败` | `合计 13885 条断言，47/47 组，0 条失败` |
| schema | v16 | **v17**（新增 14 张表，全部增量迁移） |
| CI 计数锁 | `ci.yml` / `release.yml` 双 grep | 同提交重钉到新计数 |

原有 43 组的断言逐条保留；schema 版本 pin（v16→v17）与迁移链计数属于如实重钉，
不是放水。`docs/engineering/E1-E3-*` 的历史记录保持当时真实数字，不改写。

## 6. 已验证 / 未验证边界

**已验证（离线自检 + 本机可复现）**：统一执行器契约与 `LocalExecutor` 的真实执行；
远端执行器只在注入传输上验证协议语义（回执 ≠ 成功、`supports_cancel=False` 如实
上报）；provider / mcp / plugin 执行器是生产栈的真实注册实现，本轮未接真服务做
端到端验证。作业表租约/心跳/退避/DLQ/崩溃恢复；16 态主链路与取消回执；工作流
版本化/回滚/控制流/审批续跑/检查点/触发；工具注册表的授权、作用域、配额、限速与
跨 Bot 隔离；适配器状态与探测；六面板 API 与 trace 串联；访客限流/nonce 持久化；
数据库 v16→v17 升级与恢复演练；限流历史跨重启生效与 nonce 跨实例重放拒绝。

**BLOCKED（不得当作已完成）**：

- 与真实 Chat / Mac Node / Service Suite 进程的在线互通：本环境没有对端，
  适配器探测只证明「本端能发出并解析一次只读请求」；
- 真实 `popopx-cli` 进程在 16 态任务上的端到端回执（本仓用有状态替身验证协议）；
- `release.yml` 的「Release 已存在」幂等分支本轮未实跑（无标签动作）；
- 生产部署与真机 Safari/Firefox 走查。

## 7. 回滚策略

schema v17 只新增表与索引，不改写既有列。回滚 = 停服务 → 换回旧版本程序 →
用旧程序的 `--backup` 冷备份恢复（详见 `docs/BACKUP.md` §6）。新程序的
`--restore` 对高于自身支持版本的备份一律拒绝降级，不允许「反向降级」运行。
