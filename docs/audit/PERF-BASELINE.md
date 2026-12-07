# PERF-BASELINE — P2-07 性能基线（2026-12-07）

- 测量脚本：`studio/tests/perf_baseline.py`（可重复运行，不进入 CI 硬门禁）
- 命令：`cd studio && env -u ALL_PROXY ../.venv/bin/python tests/perf_baseline.py --json /tmp/perf.json`
- 环境：Python 3.11.18 · macOS 27.0.1 arm64 · 16 CPU · 全进程内 / 替身 CLI（`tests/fake_popopx_cli.py`），无外网

## 实测数字（毫秒）

| 场景 | n | median | p95 | max |
| --- | --- | --- | --- | --- |
| SQLite `list_bots`（20 Bots） | 300 | 0.060 | 0.066 | 0.095 |
| SQLite `get_bot` | 300 | 0.006 | 0.006 | 0.013 |
| SQLite `list_reply_rules` | 300 | 0.002 | 0.002 | 0.038 |
| SQLite `message_stats` | 300 | 0.007 | 0.007 | 0.054 |
| SQLite `log_message`（写） | 300 | 0.020 | 0.028 | 1.167 |
| API `GET /api/i18n` | 100 | 0.537 | 0.638 | 0.773 |
| API `GET /api/admin/status` | 100 | 0.675 | 0.762 | 0.812 |
| API `GET /api/admin/bots` | 100 | 0.690 | 0.797 | 1.063 |
| WS 帧 `build_frame` | 3000 | 0.001 | 0.001 | 0.012 |
| WS 帧 `decode_frame` | 3000 | 0.001 | 0.001 | 0.017 |
| Agent 工具循环一轮（替身 Provider） | 100 | 0.472 | 0.639 | 1.762 |
| Workflow 5 节点链（同步执行器经 to_thread） | 100 | 0.657 | 0.715 | 0.927 |
| 插件 `personal_agent` 加载 | 30 | 0.044 | 0.099 | 0.123 |
| Bot 启动到 ready（替身 CLI 进程 + 握手） | 3 | 258.807 | 261.582 | 261.582 |

API 数字含 TestClient 进程内开销；真实 uvicorn 下网络栈会叠加固定毫秒级成本，
但控制面自身的处理成本以本表为准。

## 任务书 8 条要求的逐条结论

1. **先基准测试**：本表即为基线；脚本可随时复跑对比。
2. **无证据不加缓存**：SQLite 单查询 2–60 µs、API 进程内 <1 ms，热点不在存储层，
   **本项不新增任何缓存**（避免以缓存换一致性）。
3. **N+1 查询**：`GET /api/admin/bots` = `list_bots()` 1 次 + `supervisor.status()`
   的 `bot_summary()` 1 次，其余为内存对象（`invite_link` 是纯计算）；`detail()` 的
   三次查询只服务单个 Bot 端点；`schedule_tick` 的逐 Bot `tick()` 是业务语义所需。
   未发现按行回查的列表接口。
4. **重复读取配置**：`load_settings()` 在 `build_stack` 每次启动 1 次，路由经
   `request.app.state.stack.settings` 复用；`open_api._bootstrap` 是进程级缓存；
   `AgentRuntime` 构造时可注入 settings。无每请求重读。
5. **阻塞 Async Event Loop**：仓内无 `time.sleep` / 同步网络库调用；SQLite 为 µs 级
   且由 `def` 路由（线程池）或短临界区承担；长操作均已移出：Provider HTTP `await`、
   Workflow 同步执行器 `asyncio.to_thread`（P2-06）、CLI 进程 `asyncio.subprocess`。
6. **后台任务数量**：唯一的周期任务为监督器 tick（默认 5 s，测试注入）；出站队列
   `MAX_OUTBOX=512`、Webhook 去重 `SEEN_LIMIT=1024` 均有上限。
7. **内存增长**：限流键表 2048、会话绑定 4096、认领账本 4096、工具循环消息 96 条 /
   上下文 4096 字符下限、回复 8000 字符——均已有界（P2-04/P2-05 落地）。
8. **关键路径基线**：Bot 启动（~259 ms，进程 + 握手主导）是唯一毫秒级偏大的路径，
   由外部 CLI 进程决定；控制面自身路径全部在 1 ms 量级。

## 复跑与判读

- 单次运行约 15–20 s（含 3 次真实替身进程启动）；数字随机器负载浮动，比较时看
  median 与 p95 的倍数关系，不要把单次 max 当回归信号。
- 本文件不设时间门禁；结构性问题（如新增同步阻塞调用、N+1）由代码评审与
  既有自检组（限流/可靠性/契约）拦截。
