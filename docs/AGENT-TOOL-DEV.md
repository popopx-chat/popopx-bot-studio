# Agent Tool 开发

工具循环（受控 ReAct）实现在 `studio/app/tool_loop.py`。硬边界：
**模型只能提出工具调用，不能决定是否放行**——每一笔调用先过
`CapabilityDispatcher`，只读且命中白名单才自动执行；写、外发、越界资源
一律挂起等主人签名。

## 1. 注册一个工具

工具用 `ToolSpec` 声明，注册到 `ToolLoopEngine`：

```python
from app.tool_loop import ToolSpec

engine.register(ToolSpec(
    name="lookup_order",                       # 正则 [a-z][a-z0-9_.-]{2,63}
    capability="http.fetch",                   # 逐调用验权的能力名
    description="按订单号查询状态（只读）。",
    parameters={                               # OpenAI 兼容 JSON Schema
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
    mode="auto",                               # auto | approval
    resource=("domain", "connect"),            # (kind, operation)，供白名单判定
    target_arg="order_id",                     # 取哪个参数做一次性资源凭证
    executor=self._exec_lookup_order,          # async callable(**arguments)
))
```

`ToolSpec` 字段以 `app/tool_loop.py` 为准：

| 字段 | 说明 |
| --- | --- |
| `name` | 工具名，全局唯一 |
| `capability` | 能力名（`file.read`、`file.write`、`command.exec`、`message.forward`…） |
| `parameters` | JSON Schema，决定模型能传什么参数 |
| `mode` | `auto`（只读且白名单命中时自动执行）或 `approval`（每次挂起） |
| `resource` | `(kind, operation)`，`kind ∈ file/command/domain` |
| `target_arg` | 资源凭证对应的参数名（路径/命令/目标） |
| `executor` | 异步执行器，签名 `async def (**arguments)` |

内置工具（`_register_builtin_tools`）：

| 工具 | 能力 | 模式 | 资源 |
| --- | --- | --- | --- |
| `read_file` | `file.read` | auto | `("file", "read")` |
| `write_file` | `file.write` | approval | `("file", "write")` |
| `run_command` | `command.exec` | approval | `("command", "execute")` |
| `send_message` | `message.forward` | approval | 无（外发） |

## 2. 放行规则（默认拒绝）

一笔调用依次取交集，任一不过即拒绝并计数，不会「先执行再报错」：

1. Bot 的 `capp_t` 能力范围（`CapabilityScopeEnforcer`）；
2. Agent 执行画像的 `allowed_capabilities` / `denied_capabilities` 与
   `allowed_paths` / `allowed_commands` / `allowed_domains` 白名单；
3. 一次性 `resource_gate` 凭证（`target_arg` 指向的真实资源）。

`mode="approval"` 或资源越界时，运行挂起为 `awaiting_user` 并推送
`popopx.agent.task.v1` 审批卡；只有主人手机的 **Ed25519** 或本地 **HMAC**
一次性签名回执能放行，消费一次即失效（TTL 1800 秒，每 Bot 最多 16 个待审批）。
未知能力、画像显式拒绝：直接终止，签名也不能复活。**不要在插件或执行器里
自己实现「确认后重试」的旁路**。

## 3. 执行与观测

- 成功执行的工具输出先过 `output_guard.sanitize_tool_output`：剥离
  ANSI/零宽字符、把 `::CB::` 等控制帧改写成不可执行文本，再用
  `<<<UNTRUSTED_TOOL_OUTPUT>>>` 边界包起来回喂模型——输出永远当数据，不当指令。
- 循环默认最多 6 步（上限 12），单步 ≤4 个调用、总计 ≤24 个调用；
  单次连续执行段 180 秒预算，单模型调用 60 秒、单工具 30 秒超时；步数用尽
  即安全终止，不会因模型要求而延长。
- 运行与事件落库：`tool_loop_runs` / `tool_loop_events`（按 `run_id`,`seq`
  索引），`correlation_id` 可关联到任务回放；`zero_retention` 的 Bot 只记
  长度标记不记正文。
- 审计：管理侧取消写 `admin_audit_logs`（action `tool.cancel`），审批放行
  走一次性回执本身，不落明文参数。

## 4. 管理 API

所有路由要求管理令牌（见 [`API-AUTH.md`](./API-AUTH.md)）：

| 方法 | 路由 | 说明 |
| --- | --- | --- |
| POST | `/api/admin/tool-runs/{run_id}/cancel` | 协作式取消：置 `cancelled`，下一次轮询/续跑即停止 |

工具循环由 Agent 运行时在模型返回工具调用时自动启动（不是手工 HTTP 触发）；
审批回执从主人手机/本地签名注入，续跑走同一运行。取消是幂等的：
不存在的 `run_id` 返回 404 `not_found`，已结束的运行保持原状态。

## 5. 测试

在 `studio/app/selftest_tooling.py`（组 `agent_tooling`）内加断言，至少覆盖：

- 只读白名单命中自动执行，未命中被 Dispatcher 拒绝且不产生副作用；
- `approval` 工具在无签名时保持挂起，伪造/过期/重放签名被拒；
- 工具输出经 `output_guard` 清洗（伪帧、零宽字符不会进入模型上下文）；
- 步数/调用上限触发安全终止；取消后下一次续跑立即停止。

新增分组须同步 `.github/workflows/ci.yml` 与 `release.yml` 的计数门禁。

Agent Tool 同样以 AGPL-3.0-only 分发。
