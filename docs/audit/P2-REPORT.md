# Popopx Bot Studio — Phase 3（P2）工程化加固报告

- 日期：2026-12-08（P2-07 基线测量于 2026-12-07）
- 基线提交：`a34264b`（P1 提交）；更早基线 `4b857d4`（tag `v1.1.0`）、P0 `657df91`
- 工作区：`main`；本阶段改动**尚未提交、未推送**。未跟踪文件 `prompt.md`、
  `1207upprompt.md`、`docs/readme-liquid-glass-draft.md` 属用户，未改动。
- 依据：`1207upprompt.md` P2-01 … P2-08
- 约束遵循：不推倒重写、不删除既有能力/数据/测试、不降低断言强度、不伪造测试结果。
  P2-02/P2-03 在本仓已有完整实现，本轮做**现状审计并补契约定型**，没有为凑任务重写；
  P2-01 用 Facade 先行的小步切片，P2-04 … P2-08 在真实代码路径上新增实现与回归断言。
- 环境：macOS（darwin arm64）、Python 3.11.18、Node（Vite 7.3.8 / TypeScript）。

**结论摘要**：P2-01 至 P2-08 八项全部落地——P2-01/04/05/06/08 为本阶段新增实现或改造，
P2-02/03/07 为审计、基线与契约定型（P2-07 依证据**不新增任何缓存**）。新增第 38 组自检
`p2_engineering`（173 条断言，含 P2-08 契约测试 27 条）。全量门禁
`38/38 组、12745 条断言、0 失败、退出码 0`。`.github/workflows/ci.yml` 与
`release.yml` 的精确计数 grep 已**同提交重钉**为 38/12745，未放宽任何检查。
本阶段未发现需要 BLOCKED 的 P2 项；边界与未验证项逐项列在 §9。

## 0. 门禁（已执行）

```
cd studio && env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test
# 第 1 次：合计 12745 条断言，38/38 组，0 条失败，用时 26.0s / 退出码 0
# 第 2 次：合计 12745 条断言，38/38 组，0 条失败，用时 26.1s / 退出码 0
（两次输出的两条门禁行均被 ci.yml / release.yml 的精确 grep 命中）
```

- 新增第 38 组 `p2_engineering`（`studio/app/selftest_p2.py`，798 行、173 条断言）：
  - `p2:rate-limit`：限流器单元（注入假时钟不睡眠）、配置拒绝、管理面/Open API/
    访客门户/Webhook 四条 429 真实路径；
  - `p2:tool-reliability`：截断、trace、Provider/工具/运行预算超时、调用上限、
    取消与回执竞态、上下文整组裁剪与封顶；
  - `p2:workflow-reliability`：节点/总超时、取消、同步执行器、幂等键、取消后审批拒绝、
    超长输入拒绝；
  - `p2:api-contract`：前端类型文件解析、非 2xx 抛错、detail 信封解包、三个只读端点
    字段集与 `types.ts` 双向一致、401/fail 信封、OpenAPI 关键路由、产物分发；
  - `p2:module-facades`：5 个叶子的同一对象身份 + 全新解释器逐个验证「叶子不导入自己的父模块」。
- 单独运行：`python -m app.main --self-test --group p2_engineering` →
  `断言 173 条，失败 0 条`。
- 计数门禁重钉（同一提交）：

```
.github/workflows/ci.yml:49-50        grep -Fq '合计 12745 条断言，38/38 组，0 条失败'
                                      grep -Fq '自检分组 38/38 组，断言 12745 条，失败 0 条'
.github/workflows/release.yml:43-44   同上
```

## 0.1 本阶段改动清单（与 `a34264b` 的工作区差异）

| 文件 | 性质 | 归属 |
|---|---|---|
| `studio/app/i18n_catalog.py`（新增 3896 行） | 三套 21 语种目录数据 | P2-01 |
| `studio/app/db_schema.py`（新增 679 行） | `SCHEMA_VERSION` + 14 步迁移 DDL | P2-01 |
| `studio/app/guest_tokens.py`（新增 178 行） | 访客令牌编解码/错误原语 | P2-01 |
| `studio/app/im_codecs.py`（新增 467 行） | IM 凭据清洗、企业微信加解密、入站解析 | P2-01 |
| `studio/app/agent_types.py`（新增 162 行） | `ExecutionProfile`/`SlotResult`/`Peer`/`wire_identity` | P2-01 |
| `studio/app/{i18n,database,guest_portal,im_bridge,agent_runtime}.py` | 改为 Facade re-export，行为零变化 | P2-01 |
| `studio/app/rate_limit.py`（新增 155 行） | 进程内滑动窗口限流器与键函数 | P2-04 |
| `studio/app/config.py` / `.env.example` | 认证失败窗口、Webhook 限流四项配置与校验 | P2-04 |
| `studio/app/main.py` / `open_api.py` / `agent_admin.py` / `im_bridge.py` | 管理面、Bot Token、访客、Webhook 四处限流接线 | P2-04 |
| `studio/app/tool_loop.py`（+146/−13） | Provider/工具/运行预算超时、调用上限、trace、上下文预算、取消检查、回复截断 | P2-05 |
| `studio/app/workflows.py`（+65/−5） | 节点/总超时、取消检查、同步执行器 `to_thread`、输入上限、cancelled 状态 | P2-06 |
| `studio/app/workflow_admin.py`（+91/−6） | 幂等运行 id、取消/查询/审批路由、取消运行接线 | P2-06 |
| `studio/tests/perf_baseline.py`（新增 214 行） / `docs/audit/PERF-BASELINE.md` | 可复跑性能基线 | P2-07 |
| `console/src/types.ts`（新增 102 行） | 后端响应形状的前端镜像 | P2-08 |
| `console/src/{App,Overview,StatusCapsule,Orchestration,Security,api}.tsx/ts` | 类型化、detail 信封解包、空值收窄 | P2-08 |
| `studio/static/liquid/lg-console.js`（入库产物） | 重新构建（673,958 B） | P2-08 |
| `studio/app/selftest_p2.py`（新增 798 行） / `selftest.py`（+1 组） | 第 38 组自检 | 全部 |
| `docs/audit/ARCHITECTURE.md`（新增） | P2-01 拆分规则、依赖方向与验证命令 | P2-01 |
| `.github/workflows/ci.yml` / `release.yml` | 计数门禁重钉 38/12745 | 全部 |

## 1. P2-01 拆分过大的核心模块（已执行）

五刀切片，全部满足「旧 import 路径是稳定契约」：

| 父模块 | 叶子模块 | 迁移内容 |
|---|---|---|
| `i18n.py`（4271→396 行） | `i18n_catalog.py` | `_ADMIN`/`_ADMIN_WORKFLOW`/`_SITE` 目录与合并循环 |
| `database.py`（3540 行） | `db_schema.py` | `SCHEMA_VERSION` 与 `MIGRATIONS` 14 步 DDL |
| `guest_portal.py`（2576 行） | `guest_tokens.py` | 令牌编解码原语与 `GuestError` |
| `im_bridge.py`（1887 行） | `im_codecs.py` | 凭据掩码、企业微信加解密、三平台入站解析 |
| `agent_runtime.py`（3373 行） | `agent_types.py` | 执行档案/槽位/Peer 类型与 `wire_identity` |

- 父模块以显式 re-export 维持名字的**同一对象身份**（`p2:module-facades` 逐一断言
  `父.名字 is 叶子.名字`，共 15 条）；`im_bridge.__all__`、`i18n.CATALOGS`、
  `database.SCHEMA_VERSION` 等对外形状不变。
- 防循环依赖：每个叶子在**全新解释器**中导入后断言其父模块不在 `sys.modules`
  （5 条子进程断言）；`agent_types → orchestrator → database` 属既有正常依赖，不误伤。
- 规则、依赖方向、行数与后续切片清单见 `docs/audit/ARCHITECTURE.md`。
- 偏差（相对任务书「建议方向」）：采用平铺叶子模块（`db_schema` 等）而非
  `database/schema.py` 包子包结构——小步提交、一次一类内聚内容，避免为目录形态
  引入包级导出层；运行类（`GuestPortal`、`ImBridge`、`AgentRuntime`、工作流引擎路由）
  **未迁移**，按同一规则留待后续切片（已列清单）。
- 行为零变化，由 i18n / database / guest_portal / im_bridge / agent_engine 既有回归组
  与全量门禁背书。

## 2. P2-02 统一错误处理（已执行：审计 + 契约定型）

`studio/app/errors.py`（P0 阶段引入，本轮审计确认满足全部 7 条要求，未重写）：

- 异常体系覆盖任务书建议的 9 类：`AuthenticationError`、`AuthorizationError`、
  `ValidationError`、`ResourceNotFoundError`、`RateLimitError`、`ToolExecutionError`、
  `WorkflowExecutionError`、`ExternalServiceError`、`DatabaseError`（外加基类
  `StudioError`）。`RateLimitError` 额外携带 `retry_after`，处理器统一输出
  `Retry-After` 头。
- 对外稳定结构：`{"ok": false, "error_code": <int>, "error": <str>,
  "description": <str>, "request_id": <str>}`；不返回堆栈或内部路径。
- 既有 `HTTPException` 的 `detail` 形状被刻意保留（管理路由与既有客户端依赖它），
  只补 `X-Request-ID`；`RequestValidationError` 只回显字段路径与原因，**不回显原始
  输入**，避免凭据进响应/日志。
- 内部日志保留完整异常与 Request ID（`log.exception`），与对外脱敏分离。
- 回归证据（既有）：`selftest.py:2520/4849`（401 走错误封套）、`selftest.py:5115`
  （404 走错误封套）、`selftest_hardening.py:112-113`（request_id 与响应头一致）。
- 本轮新增契约断言（P2-08）：401 的 `detail` 包裹信封、`fail()` 顶层信封、
  `schema_version` 同源、`request_id` 非空。前端曾把 `detail` 对象展示成
  `[object Object]` 的缺陷在 P2-08 一并修复。
- 未执行：无（本轮无新增异常类——现有集合已覆盖建议清单，新增类只会是死代码）。

## 3. P2-03 结构化日志（已执行：审计 + 补断言）

`studio/app/logging_utils.py`（既有实现，本轮审计确认）：

- 字段齐备：`ts`（Timestamp）、`level`、`request_id`、`trace_id`、`component`、
  `bot_id`、`workflow_id`、`agent_id`、`operation`、`result`、`duration_ms`，
  另有 `method/path/status/client` 供访问日志使用；JSON 模式按白名单抽取，
  **未知字段不进日志**。
- `STUDIO_LOG_FORMAT=json` 输出单行 JSON；默认 `text` 保留本地可读模式；
  异常堆栈只进 text 模式，JSON 只留异常类型与首行，避免行长失控。
- 脱敏：消息与字符串字段统一过 `redact_text`（Bearer/`sk-`/`key=` 等形状）+
  调用方注册的字面密钥替换；HTTP 中间件只记 path（不含查询串）、状态码与耗时，
  不记请求头/请求体。
- 回归证据：`selftest_hardening.py:450-489`（形状脱敏、JSON 含 request/trace id、
  白名单外字段不落日志、非法 request id 被替换、访问日志存在）。
- 未执行：无代码改动（现有实现已满足 7 条要求）；边界见 §9。

## 4. P2-04 Rate Limiting（已执行）

- 新增 `studio/app/rate_limit.py`：滑动窗口 `SlidingWindowLimiter`（可注入时钟、
  线程锁、`max_keys` 上限防止随机键撑爆内存、`check` 只读 / `record` 写入 /
  成功清零）；`configure()` 由 `create_app` 用 settings 注入。
- 覆盖面与任务书的对应（真实接线，不是清单口号）：

| 任务书表面 | 实现 |
|---|---|
| 登录 / Token 验证 | `require_admin`（管理面）与 `require_bot`（Open API）在 401 路径计数、成功清零、超限 429 |
| Guest Portal | 访客令牌验签失败（malformed/bad_signature/unknown_token/expired/revoked）按来源 IP 计数，429 渲染限流页并带 `Retry-After` |
| 外部 Webhook | `im_bridge` 入站按 `(平台, Bot, 来源 IP)` 计数，429 纯文本 `rate_limited`，不同 Bot 独立计数 |
| Workflow Trigger / Plugin API | 均挂在 `require_admin` 之后，与管理面共用认证失败限流；Workflow 另有幂等键与总超时（P2-06） |
| WebSocket 握手 | **不适用**：本进程没有入站 WS 路由；WS 帧是发往本机 CLI 子进程的受监督客户端（每 Bot 单连接 + 指数退避），无对外握手面 |
| A2A 请求 | **不适用**：无入站 HTTP 端点；A2A 卡片随 SMP 消息经外部 CLI 传输，不在本进程鉴权面 |
| 并发限制 | 出站队列 `MAX_OUTBOX=512`、Webhook 去重 `SEEN_LIMIT=1024`、审批挂起 `MAX_PENDING_PER_BOT=16`、工具循环调用上限；Workflow 串行执行（并发=1） |

- 配置：`STUDIO_AUTH_FAILURE_LIMIT/WINDOW`、`STUDIO_WEBHOOK_RATE_LIMIT/WINDOW`，
  `load_settings` 拒绝负上限与零窗口；`.env.example` 同步说明。
- 标准错误：429 统一 `error_code=429`、`error="rate_limited"`、`request_id`、
  `Retry-After`（向上取整 ≥1s），Open API 额外在体内给 `retry_after`。
- **一致性边界（如实告知）**：计数只在本进程内。多 worker/多实例部署时进程内计数
  ≠ 全局限流，需要换用共享存储（Redis/DB）——已写入 `rate_limit.py` 模块文档与
  `.env.example` 注释。本仓默认单进程托管，因此未实现分布式版本（见 §9）。
- 回归：`p2:rate-limit` 覆盖单元语义、配置拒绝与四条真实 429 路径（含封禁期内正确
  令牌同样 429、`clear` 后恢复）。

## 5. P2-05 Agent 执行可靠性（已执行）

`tool_loop.py` 新增/加固（每条对应任务书一项）：

1. 统一执行上下文：沿用 P1 的 `ExecutionProfile` + `CapabilityDispatcher` 逐工具验权。
2. 统一执行超时：`provider_timeout`（60s）、`tool_timeout`（30s）、
   `run_timeout`（180s，按连续执行段计，审批等待不计入）。
3. 统一取消：`cancel(run_id)` 置 `cancelled`，挂起请求作废；循环入口、模型返回后、
   工具执行前均可观察取消；取消与回执竞态时拒绝续跑（`run_cancelled`）。
4. 统一错误处理：超时/上限统一折叠为稳定错误码（`provider_timeout`、`timeout`、
   `run_timeout`、`max_calls`、`max_steps`），不抛堆栈。
5. 最大工具调用次数：`MAX_TOTAL_CALLS=24`（每步 4 次、最多 12 步双保险）。
6. 最大执行时间：`MAX_RUN_SECONDS=180`（见上）。
7. 上下文长度：`MAX_CONTEXT_CHARS=60000` 按「assistant + 其 tool 结果」整组裁剪，
   绝不留下孤儿 tool 消息；`MAX_CONTEXT_MESSAGES=96` 条数封顶并保留头部。
8. 返回内容大小：`MAX_REPLY_CHARS=8000` 截断结论，回喂上下文同样截断。
9. 防无限循环：调用次数与步数双上限，达限安全终止并留事件。
10. Trace ID：`trace_id` 取连接 id、缺失时退化为运行 id，落库并在结果中返回。
- 回归：`p2:tool-reliability` 覆盖上述全部路径（含注入假时钟的执行预算，不睡眠）。

## 6. P2-06 Workflow Engine 加固（已执行）

对 `workflows.py` / `workflow_admin.py` 的 14 条要求逐项核对（既有能力保留并补测）：

| 要求 | 状态 |
|---|---|
| DAG 校验 / 环路检测 | 既有 `validate_workflow` + `_find_cycle`（环路返回 `cycle_detected` 与环上节点） |
| 节点输入输出 Schema 校验 | 既有（节点类型、边引用、资源配置校验） |
| 节点权限校验 | 既有（保存/执行双过三级白名单 + `ExecutionProfile`） |
| 节点执行超时 | **新增** `node_timeout`（默认 30s），协程与线程执行器统一 `asyncio.wait_for` |
| 节点并发限制 | 串行拓扑执行（并发=1，天然上限） |
| Workflow 总执行超时 | **新增** `total_timeout`（默认 120s），每节点开始前检查，保留已有轨迹 |
| 失败恢复机制 | 既有审批挂起/恢复；**新增**同步执行器超时后丢弃结果不杀线程，失败状态可续查 |
| 幂等执行机制 | **新增** `Idempotency-Key`（8-128 字符）→ 确定性运行 id（`wr_` + 16 位）；同键重放返回原运行 |
| 执行状态持久化 | 既有（运行/轨迹/交付物落库，含 cancelled 终态） |
| 取消运行中 Workflow | **新增** `/runs/{run_id}/cancel` + `cancel_check`，取消后审批返回 409、错误码 `cancelled_by_user` |
| 防止重复触发 | **新增**（同一幂等键第二次触发 `idempotent: true`，不改状态） |
| 防重复执行敏感 Tool | 既有审批闸（审批节点挂起，敏感工具不在恢复前执行） |
| 可追踪执行记录 | 既有 trace 列表 + **新增**超时/取消错误里的 `node_id` 与取消原因落库 |
| 防止阻塞事件循环 | 同步执行器改 `asyncio.to_thread`（P2-06 顺带修复 P2-07 的阻塞项） |

- 回归：`p2:workflow-reliability` 以真实 `WorkflowEngine` 与 TestClient 覆盖超时、
  取消、幂等、重复取消、取消后审批拒绝、超长输入 400（`input_too_large`）。

## 7. P2-07 性能优化（已执行：测量优先）

- 基线脚本：`studio/tests/perf_baseline.py`（可复跑，不进入 CI 硬门禁）。
- 实测（详见 `docs/audit/PERF-BASELINE.md`）：SQLite 查询 2–60 µs；API 进程内
  <1 ms；WS 帧编解码 ~1 µs；工具循环一轮 0.47 ms；Workflow 5 节点 0.66 ms；
  插件加载 0.04 ms；Bot 启动到 ready ~259 ms（外部 CLI 进程 + 握手主导）。
- 结论：
  1. 先基准后决策——**热点不在存储层，本项不新增任何缓存**（避免以缓存换一致性）；
  2. 未发现 N+1（`/api/admin/bots` = 列表 1 次 + 状态 1 次，其余为内存对象）；
  3. 配置每进程只读一次（`build_stack`），路由经 `request.app.state.stack.settings`
     复用，`open_api._bootstrap` 为进程级缓存；
  4. 无 `time.sleep`/同步网络库阻塞事件循环；Workflow 同步执行器改 `to_thread`；
  5. 后台任务唯一周期项为监督器 tick；队列/去重/限流键/会话绑定均有上限；
  6. 关键路径基线已建档，比较看 median/p95 倍数，不把单次 max 当回归信号。

## 8. P2-08 前后端类型与接口契约（已执行）

- `console/src/types.ts`（新增）：镜像后端 `overview/status/bots/scope` 形状；
  `RuntimeState` 与 `BotSupervisor.runtime.as_dict()` 逐字段对齐。
- `console/src/api.ts`：非 2xx 一律 `throw new ApiFailure`；**解包两种错误形状**
  （路由 `fail()` 顶层 `description` 与 FastAPI `HTTPException` 的
  `detail.description`）；401 派发 `lg-console-unauthorized` 重新打开凭证门；
  非 JSON 响应体置 `payload=null` 不崩溃。
- 类型化调用：`App.tsx` 的 `api<OverviewResponse>` 等泛型、`BotRow[]`、`ScopeResponse`
  映射；`Overview/StatusCapsule/Orchestration/Security` props 全部来自 `types.ts`。
- 空值与错误状态：`StatusCapsule` 在 `overview && status` 都就绪前只渲染
  “Connecting…”；`Overview` 对空列表渲染 `Empty`；刷新失败经 toast 展示稳定错误串。
- 前端不推断权限：控制台只渲染后端 `/scope` 返回的 `scoped`/`grants`/`error`
  （Default-deny 徽标来自后端 `scoped=false`），所有执行面权限由后端
  `CapabilityDispatcher`/capp_t 强制。
- 构建：`tsc --noEmit && vite build` 通过，产物 `studio/static/liquid/lg-console.js`
  673,958 B 入库；门禁内用 TestClient 断言该产物以 `text/javascript` 分发。
- 契约测试（`p2:api-contract`，27 条断言）：从 `types.ts` 解析字段表，与真实
  `/api/admin/overview`、`/status`、`/bots` 响应**双向比对**；`BotRow`/`ScopeResponse`
  必填字段逐项核在；`schema_version` 与 `db_schema.SCHEMA_VERSION` 同源；
  401 `detail` 信封与 `fail()` 顶层信封并存；OpenAPI 登记五个关键路由
  （含 `/api/admin/workflows/{workflow_id}/run`、`/api/v1/tasks`）。
- 本轮修掉的真实漂移：`Overview.tsx` 把 `runtime.bots` 从 `unknown` 收窄为
  `RuntimeState[]`；`StatusCapsule` 的 `Boolean()` 不能做类型收窄（改用
  `overview && status` 直接收窄）；删除 `BotRow.runtime` 假字段（后端列表行不含
  runtime，运行时状态在 `BotsResponse.runtime`）——契约测试抓出并修复。
- 偏差：三个只读端点的字段集是**严格双向相等**——后端新增字段而前端 `types.ts`
  未同步时门禁会红，这是刻意设计（避免后端改了前端静默失败）。

## 9. 未执行 / BLOCKED / 边界

- **BLOCKED：无**（P2 范围内无被阻断项；Docker 实机属 P3-01，仍为 BLOCKED——本机无 Docker）。
- 未执行（有意的后续切片，已记录在 `ARCHITECTURE.md` §5）：
  - `guest_portal` 的 `render_page`/`GuestPortal` 会话态；
  - `im_bridge` 的 `BridgeConfig`/`ImConfigStore`/`ImBridge` 运行类与路由；
  - `agent_runtime` 的 `AgentRuntime` 运行类；
  - `workflows.py`/`workflow_admin.py`/`tool_loop.py` 的引擎与路由分离（需先立 Facade
    与契约测试）。
- 边界：
  - 限流计数为**进程内**，多 worker/多实例需换共享存储（模块文档与 `.env.example` 已写明）。
  - WebSocket 握手 / A2A 请求在本架构没有入站 HTTP 面（见 §4 表），限流不适用；
    发往本机 CLI 的 WS 客户端由监督器单连接 + 退避约束。
  - P2-07 的 API 数字含 TestClient 进程内开销；真实 uvicorn 网络栈未测量。
  - P2-08 未做真浏览器点检（本轮只改类型与错误解包，未改 UI 结构；`tsc`+`vite`
    + 产物分发断言在门禁内）。玻璃控制台的真浏览器走查见 v1.1.1 草稿的遗留项。
  - 结构化日志的 `bot_id/workflow_id/agent_id` 只在相应业务事件上出现（不是每条
    访问日志都带三个 id）——按需附加，JSON 白名单保证不落未知字段。

## 10. 复跑

```
cd studio
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test          # 全量 38/12745
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group p2_engineering
env -u ALL_PROXY ../.venv/bin/python tests/perf_baseline.py --json /tmp/perf.json
cd ../console && npm run build                                        # tsc --noEmit && vite build
```
