#!/usr/bin/env python3
"""P2-07 性能基线：沿真实代码路径测量，不进入 CI 硬门禁。

用法（在 studio/ 下）：

    env -u ALL_PROXY ../.venv/bin/python tests/perf_baseline.py [--json out.json]

测量项与任务书 P2-07 对齐：SQLite 查询、API 响应、Bot 启动（替身 CLI）、
WebSocket 编解码、Agent 工具循环、Workflow 执行、插件加载。所有场景都用
项目自己的替身（tests/fake_popopx_cli.py）与本进程内组件，不访问外网。

输出每个场景的 n / median / p95 / max（毫秒）；时间门禁不随 CI 跑，
数字记录在 docs/audit/PERF-BASELINE.md 与 P2-REPORT.md。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.selftest import Harness, SelfTest  # noqa: E402
from app.selftest_tooling import _bind, _engine, _reply, _replies  # noqa: E402
from app.selftest_workflow import _allowed_profile, _chain_graph  # noqa: E402
from app.plugin_manager import load_plugin_module  # noqa: E402
from app.ws_protocol import build_frame, decode_frame  # noqa: E402
from app.workflows import WorkflowEngine  # noqa: E402


def _p95(samples: List[float]) -> float:
    ordered = sorted(samples)
    index = max(0, min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1)))))
    return ordered[index]


def measure(fn: Callable[[], Any], *, n: int) -> Dict[str, float]:
    samples: List[float] = []
    for _ in range(n):
        started = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - started) * 1000.0)
    return {
        "n": n,
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(_p95(samples), 3),
        "max_ms": round(max(samples), 3),
    }


def scenario_sqlite(h: Harness) -> Dict[str, Any]:
    db = h.database("perf-sqlite")
    bots = [db.create_bot(f"perf_{index:02d}", 5600 + index) for index in range(20)]
    bot_id = str(bots[0]["id"])
    db.log_message(bot_id, "in", text="hello", status="ok", plugin_id="perf")
    return {
        "list_bots_20": measure(db.list_bots, n=300),
        "get_bot": measure(lambda: db.get_bot(bot_id), n=300),
        "list_reply_rules": measure(lambda: db.list_reply_rules(bot_id), n=300),
        "message_stats": measure(lambda: db.message_stats(bot_id), n=300),
        "log_message_write": measure(
            lambda: db.log_message(bot_id, "out", text="ok", status="ok", plugin_id="perf"),
            n=300,
        ),
    }


def scenario_api(h: Harness, db: Any) -> Dict[str, Any]:
    stack = h.stack("perf-api", db=db)
    client, _built = h.client(stack)
    auth = h.auth()
    client.get("/api/i18n")
    client.get("/api/admin/status", headers=auth)
    client.get("/api/admin/bots", headers=auth)
    return {
        "i18n_public": measure(lambda: client.get("/api/i18n"), n=100),
        "admin_status": measure(lambda: client.get("/api/admin/status", headers=auth), n=100),
        "admin_bots_list": measure(lambda: client.get("/api/admin/bots", headers=auth), n=100),
    }


def scenario_ws_codec() -> Dict[str, Any]:
    response = json.dumps({"corrId": "corr-perf", "resp": {"type": "success"}})
    return {
        "build_frame_cmd": measure(
            lambda: build_frame("corr-perf", '{"method":"sendMessage","text":"ping"}'), n=3000
        ),
        "decode_frame_resp": measure(lambda: decode_frame(response), n=3000),
    }


def scenario_agent(h: Harness) -> Dict[str, Any]:
    conf = h.settings()
    db = h.database("perf-agent")
    bot = db.create_bot("perf_agent", 5630)
    bot_id = str(bot["id"])

    async def one_run(index: int) -> None:
        engine, registry = _engine(db, conf, _replies(_reply("完成")))
        _bind(registry, bot_id, f"perf-provider-{index}")
        await engine.run(bot_id, "你好", correlation_id=f"perf-{index}")

    # 绑定 provider 是每个 Bot 的一次性动作，分离测量：先建引擎/绑定，
    # 再重复 run；每次 run 内部只会有一次 provider 调用 + 账本写入。
    engine, registry = _engine(db, conf, _replies(*[_reply("完成")] * 120))
    _bind(registry, bot_id, "perf-provider")
    counter = {"value": 0}

    def run_once() -> Any:
        counter["value"] += 1
        return h.async_run(engine.run, bot_id, "你好", correlation_id=f"perf-{counter['value']}")

    return {"tool_loop_run": measure(run_once, n=100)}


def scenario_workflow(h: Harness) -> Dict[str, Any]:
    graph = _chain_graph()
    profile = _allowed_profile()

    def expert(request: Dict[str, Any]) -> str:
        return "整理后的纪要"

    def tool(request: Dict[str, Any]) -> str:
        return "抓取结果"

    engine = WorkflowEngine(
        expert_executor=expert,
        tool_executor=tool,
        approver=lambda request: True,
    )

    def run_once() -> Any:
        return h.async_run(engine.execute, graph, profile=profile, inputs={"message": "/meet 任意"})

    result = run_once()
    assert result.get("status") == "succeeded", result
    return {"chain_5_nodes": measure(run_once, n=100)}


def scenario_plugin() -> Dict[str, Any]:
    path = ROOT / "plugins" / "personal_agent.py"
    load_plugin_module(path)
    return {"personal_agent_load": measure(lambda: load_plugin_module(path), n=30)}


def scenario_bot_start(h: Harness) -> Dict[str, Any]:
    stack = h.stack("perf-bot")
    supervisor = stack.supervisor

    async def lifecycle(index: int) -> float:
        detail = await supervisor.create_bot(f"perfbot_{index}", start=False)
        bot_id = str(detail["id"])
        started = time.perf_counter()
        await supervisor.start_bot(bot_id)
        elapsed = (time.perf_counter() - started) * 1000.0
        await supervisor.stop_bot(bot_id)
        return elapsed

    samples = [h.async_run(lifecycle, index) for index in range(3)]
    return {
        "start_to_ready": {
            "n": len(samples),
            "median_ms": round(statistics.median(samples), 3),
            "p95_ms": round(_p95(samples), 3),
            "max_ms": round(max(samples), 3),
        }
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="POPOPX Bot Studio P2-07 performance baseline")
    parser.add_argument("--json", default="", help="write raw results to this path")
    args = parser.parse_args(argv)

    report: Dict[str, Any] = {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "scenarios": {},
    }

    test = SelfTest(only=["perf"])
    h = Harness(test)
    try:
        report["scenarios"]["sqlite"] = scenario_sqlite(h)
        report["scenarios"]["api"] = scenario_api(h, h.database("perf-api-db"))
        report["scenarios"]["ws_codec"] = scenario_ws_codec()
        report["scenarios"]["agent_tool_loop"] = scenario_agent(h)
        report["scenarios"]["workflow"] = scenario_workflow(h)
        report["scenarios"]["plugin"] = scenario_plugin()
        report["scenarios"]["bot_start"] = scenario_bot_start(h)
    finally:
        h.close()

    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
