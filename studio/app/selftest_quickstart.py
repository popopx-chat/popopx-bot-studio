"""开箱即用自检分组：零配置引导、行业模板、3 步向导、连接二维码与 Playground。

全部断言走真实 ``FastAPI``/``SQLite``：空目录零配置冷启动 → 生成 0600 管理员
令牌与密钥 → 向导建 Bot → ``popopx://bot/...`` 连接串 → Live Playground 的
「内置回答 → 人工审批 → 交付回执」闭环。不连接任何外部模型、CLI 或网络。
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path
from typing import Any, Callable, Dict

from fastapi.testclient import TestClient

from . import quickstart
from .bootstrap import prepare_zero_config, read_admin_token
from .builtin_starter import BuiltinStarterExecutor
from .config import default_data_dir
from .db_schema import SCHEMA_VERSION
from .executors import ExecutionRequest, ExecutorError
from .quickstart import QuickstartError


def _expect_code(t: Any, label: str, code: str, fn: Callable[[], Any]) -> None:
    try:
        fn()
    except QuickstartError as exc:
        t.eq(label, exc.code, code)
        return
    except Exception as exc:  # noqa: BLE001 - 错误类型本身就是断言对象
        t.check(label, False, f"期望 {code}，收到 {type(exc).__name__}: {exc}")
        return
    t.check(label, False, f"期望 {code}，实际未拒绝")


async def _run_starter(executor: BuiltinStarterExecutor, request: ExecutionRequest) -> Any:
    handle = executor.start(request)
    return await executor.wait(handle, timeout=10.0)


def _mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return 0


def _bootstrap(t: Any, h: Any) -> None:
    fresh = h.root / "zero-config" / "var"
    first = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(fresh))
    info = prepare_zero_config(first)
    t.check("零配置：首次生成令牌", info["token_created"], str(info))
    t.eq("零配置：令牌来源 generated", info["admin_token_source"], "generated")
    t.check("零配置：令牌高熵", len(info["token"]) >= 40, f"len={len(info['token'])}")
    t.eq("零配置：令牌注回 settings", first.admin_token, info["token"])
    t.check("零配置：数据目录已创建", fresh.is_dir())
    t.eq("零配置：schema 迁移到最新版", info["schema_version"], SCHEMA_VERSION)
    t.check("零配置：数据库文件存在", first.db_file.is_file())
    t.eq("零配置：令牌文件 0600", _mode(first.admin_token_file), 0o600)
    t.eq("零配置：令牌落盘与内存一致", read_admin_token(first.admin_token_file), info["token"])
    t.eq("零配置：密钥文件齐全", sorted(info["keys_ready"]), ["eco.key", "field.key"])
    t.eq("零配置：字段密钥 0600", _mode(first.field_key_file), 0o600)
    t.eq("零配置：生态密钥 0600", _mode(first.eco_key_file), 0o600)

    second = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(fresh))
    info2 = prepare_zero_config(second)
    t.check("零配置幂等：不再生成", not info2["token_created"])
    t.eq("零配置幂等：来源 file", info2["admin_token_source"], "file")
    t.eq("零配置幂等：读回同一令牌", second.admin_token, info["token"])

    strict_dir = h.root / "strict-mode" / "var"
    strict = h.settings(
        STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(strict_dir),
        POPOPX_STUDIO_STRICT_SECRETS="1",
    )
    sinfo = prepare_zero_config(strict)
    t.check("严格模式：不生成令牌", not sinfo["token_created"] and not sinfo["token"])
    t.eq("严格模式：来源 missing", sinfo["admin_token_source"], "missing")
    t.check("严格模式：不落令牌文件", not strict.admin_token_file.exists())
    t.check("严格模式：不生成密钥", sinfo["keys_ready"] == [] and not strict.eco_key_file.exists())
    t.check(
        "严格模式：告警点名 STUDIO_ADMIN_TOKEN",
        any("STUDIO_ADMIN_TOKEN" in warning for warning in strict.startup_warnings),
        str(strict.startup_warnings),
    )

    provided = h.settings(
        STUDIO_DATA_DIR=str(h.root / "strict-provided" / "var"),
        POPOPX_STUDIO_STRICT_SECRETS="1", STUDIO_ADMIN_TOKEN="ops-managed-token-0123456789",
    )
    pinfo = prepare_zero_config(provided)
    t.eq("严格模式：外置令牌来源 env", pinfo["admin_token_source"], "env")
    t.check("严格模式：外置令牌不落盘", not provided.admin_token_file.exists())

    loose = h.root / "loose-token" / "var"
    loose.mkdir(parents=True)
    loose_token = "loose-token-" + "t" * 32
    (loose / "admin.token").write_text(loose_token, encoding="utf-8")
    os.chmod(loose / "admin.token", 0o644)
    loose_settings = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(loose))
    linfo = prepare_zero_config(loose_settings)
    t.eq("已有令牌：复用文件值", loose_settings.admin_token, loose_token)
    t.eq("已有令牌：来源 file", linfo["admin_token_source"], "file")
    t.check(
        "已有令牌：0600 权限告警",
        any("0600" in warning for warning in loose_settings.startup_warnings),
        str(loose_settings.startup_warnings),
    )

    saved = {key: os.environ.pop(key, None) for key in ("POPOPX_STUDIO_DATA_DIR", "STUDIO_DATA_DIR")}
    try:
        t.eq(
            "默认数据目录 ~/.popopx-studio",
            str(default_data_dir()),
            str((Path.home() / ".popopx-studio").resolve()),
        )
    finally:
        for key, value in saved.items():
            if value is not None:
                os.environ[key] = value
    prefer = h.settings(
        POPOPX_STUDIO_DATA_DIR=str(h.root / "preferred"), STUDIO_DATA_DIR=str(h.root / "other")
    )
    t.eq("POPOPX_STUDIO_DATA_DIR 优先", str(prefer.data_dir), str((h.root / "preferred").resolve()))


def _templates(t: Any) -> None:
    docs = quickstart.all_templates()
    t.eq("模板数量 5", len(docs), 5)
    t.eq(
        "模板按 order 排序",
        [doc["id"] for doc in docs],
        ["customer_support", "knowledge_qa", "workflow_assistant", "content_creator", "ops_monitor"],
    )
    for doc in docs:
        zh = quickstart.template_view(doc, "zh-Hans")
        en = quickstart.template_view(doc, "en")
        t.check(
            f"模板 {doc['id']} 中英文案完整",
            bool(zh["name"] and zh["summary"] and zh["persona"] and zh["greeting"])
            and bool(en["name"] and en["summary"] and en["persona"] and en["greeting"]),
            f"zh={zh['name']!r} en={en['name']!r}",
        )
        t.eq(
            f"模板 {doc['id']} 工具对",
            zh["tool_ids"],
            [f"starter.{doc['id']}.answer", f"starter.{doc['id']}.finalize"],
        )
    customer = docs[0]
    t.eq("中文模板名", quickstart.template_view(customer, "zh-Hans")["name"], "智能客服")
    t.eq("英文模板名", quickstart.template_view(customer, "en")["name"], "Customer Support")
    t.eq("模板知识片段数", quickstart.template_view(customer, "en")["knowledge_count"], 3)

    outcome = quickstart.match_template(customer, "我要查物流进度", "zh-Hans")
    t.eq("意图匹配：物流 → order_status", outcome["intent"], "order_status")
    t.eq("意图匹配：引用知识片段", [item["id"] for item in outcome["sources"]], ["shipping"])
    t.eq("意图匹配：需要审批", outcome["approval_required"], True)
    t.check("意图匹配：回答为中文", "24 小时" in outcome["answer"])
    fallback = quickstart.match_template(customer, "zzz qqq", "en")
    t.eq("意图匹配：兜底", fallback["intent"], "fallback")
    t.check("兜底文案可读", "known topic" in fallback["answer"])

    _expect_code(t, "未知模板 → template_missing", "template_missing",
                 lambda: quickstart.load_template("no_such_template"))
    _expect_code(t, "非法模板 id → template_invalid", "template_invalid",
                 lambda: quickstart.load_template("../escape"))
    _expect_code(t, "二维码超容量 → qr_capacity", "qr_capacity",
                 lambda: quickstart.qr_matrix("x" * 3000))


def _routes(t: Any, h: Any) -> None:
    from .main import build_stack, create_app

    fresh = h.root / "e2e-cold-start" / "var"
    settings = h.settings(STUDIO_ADMIN_TOKEN=None, STUDIO_DATA_DIR=str(fresh))
    info = prepare_zero_config(settings)
    stack = build_stack(settings)
    h._stacks.append(stack)
    client = TestClient(create_app(stack=stack, managed=False))
    h._clients.append(client)
    auth = {"X-Studio-Token": info["token"]}
    t.check("冷启动：生成的令牌即管理员凭证", len(info["token"]) >= 40)

    unauth = client.get("/api/admin/quickstart")
    t.eq("管理面未带令牌 401", unauth.status_code, 401)

    status = client.get("/api/admin/quickstart", headers=auth)
    t.eq("向导状态 200", status.status_code, 200)
    overview = status.json()
    t.eq("空目录 bot_count=0", overview["bot_count"], 0)
    t.eq("模板目录暴露 5 套", len(overview["templates"]), 5)
    t.eq("零配置摘要：内置执行器", overview["zero_config"]["builtin_executor"], "builtin_starter")
    t.eq("零配置摘要：令牌文件", overview["zero_config"]["admin_token_file"],
         str(settings.admin_token_file))

    _expect_code(
        t, "未知模板创建 → template_missing", "template_missing",
        lambda: _json(client.post("/api/admin/quickstart/bots", headers=auth,
                                  json={"template": "no_such", "name": "qs-x1"})),
    )
    _expect_code(
        t, "非法名称 → name_invalid", "name_invalid",
        lambda: _json(client.post("/api/admin/quickstart/bots", headers=auth,
                                  json={"template": "customer_support", "name": "Bad Name!"})),
    )
    _expect_code(
        t, "未知语种 → locale_invalid", "locale_invalid",
        lambda: _json(client.post("/api/admin/quickstart/bots", headers=auth,
                                  json={"template": "customer_support", "name": "qs-x2", "locale": "xx"})),
    )
    wrong_type = client.post(
        "/api/admin/quickstart/bots", headers={**auth, "Content-Type": "text/plain"},
        content="template=customer_support",
    )
    t.eq("非 JSON 请求 415", wrong_type.status_code, 415)

    created = client.post("/api/admin/quickstart/bots", headers=auth, json={
        "template": "customer_support", "name": "qs-demo", "locale": "zh-Hans",
    })
    t.eq("向导建 Bot 200", created.status_code, 200)
    data = created.json()
    bot = data["bot"]
    bot_id = str(bot["id"])
    t.eq("Bot 名称", bot["name"], "qs-demo")
    t.eq("默认显示名来自模板", bot["display_name"], "智能客服")
    t.eq("工作流已发布 v1", data["workflow"]["version"], 1)
    t.eq("工作流 id 前缀", data["workflow"]["workflow_id"], f"seed_customer_support_{bot_id}")
    t.eq(
        "工具最小白名单",
        data["tools"],
        ["starter.customer_support.answer", "starter.customer_support.finalize"],
    )
    connect = data["connect"]
    t.check(
        "连接 URI 形状 popopx://bot/…",
        re.match(
            r"^popopx://bot/" + re.escape(bot_id)
            + r"\?fp=sha256:[0-9a-f]{32}&pap=http://127\.0\.0\.1:8090/api/pap/v1/bot/tasks$",
            connect["uri"],
        ) is not None,
        connect["uri"],
    )
    t.eq("指纹来自域分离派生", connect["fingerprint"], quickstart.bot_identity(settings, bot_id)[1])
    qr = connect["qr"]
    t.check("二维码方形矩阵", qr["size"] == len(qr["rows"]) and qr["size"] >= 21, f"size={qr['size']}")
    t.check(
        "二维码仅含 0/1",
        all(cell in (0, 1) for row in qr["rows"] for cell in row),
    )

    overview = client.get("/api/admin/quickstart", headers=auth).json()
    t.eq("建后 bot_count=1", overview["bot_count"], 1)
    t.eq(
        "种子 Bot 列表",
        [(row["bot_id"], row["template_id"], row["locale"]) for row in overview["seed_bots"]],
        [(bot_id, "customer_support", "zh-Hans")],
    )

    again = client.get(f"/api/admin/quickstart/bots/{bot_id}/connect", headers=auth)
    t.eq("连接信息复用 200", again.status_code, 200)
    t.eq("连接信息 URI 一致", again.json()["uri"], connect["uri"])
    _expect_code(
        t, "未知 Bot 连接 → not_seed_bot", "not_seed_bot",
        lambda: _json(client.get("/api/admin/quickstart/bots/bot_nope/connect", headers=auth)),
    )

    plain = h.async_run(stack.supervisor.create_bot, "plain-bot", start=False)
    plain_id = str(plain["id"])
    _expect_code(
        t, "非模板 Bot 连接 → not_seed_bot", "not_seed_bot",
        lambda: _json(client.get(f"/api/admin/quickstart/bots/{plain_id}/connect", headers=auth)),
    )
    _expect_code(
        t, "非模板 Bot 对话 → not_seed_bot", "not_seed_bot",
        lambda: _json(client.post("/api/admin/quickstart/playground", headers=auth,
                                  json={"bot_id": plain_id, "message": "hi"})),
    )
    _expect_code(
        t, "重名创建 → bot_create_failed", "bot_create_failed",
        lambda: _json(client.post("/api/admin/quickstart/bots", headers=auth,
                                  json={"template": "customer_support", "name": "qs-demo"})),
    )

    stack.workflows.save_draft(
        "plainflow", name="Plain", bot_id=plain_id,
        graph={"start": "go", "nodes": [{"id": "go", "kind": "noop", "config": {}}]},
    )
    stack.workflows.publish("plainflow")
    plain_run = h.async_run(stack.workflows.start, "plainflow", bot_id=plain_id)
    t.eq("非种子工作流运行完成", plain_run["status"], "succeeded")
    denied = client.get(f"/api/admin/quickstart/playground/{plain_run['run_id']}", headers=auth)
    t.eq("非种子运行只读 403", denied.status_code, 403)
    _expect_code(
        t, "未知运行 → run_missing", "run_missing",
        lambda: _json(client.get("/api/admin/quickstart/playground/run-nope", headers=auth)),
    )

    run = client.post("/api/admin/quickstart/playground", headers=auth,
                      json={"bot_id": bot_id, "message": "物流到哪了"})
    t.eq("Playground 首次对话 200", run.status_code, 200)
    view = run.json()
    t.eq("回答后停在人工审批", view["status"], "awaiting_approval")
    t.eq("Playground 意图", view["answer"]["intent"], "order_status")
    t.check("Playground 回答含事实", "24 小时" in view["answer"]["text"], view["answer"]["text"])
    t.eq("来源片段引用", [item["id"] for item in view["answer"]["sources"]], ["shipping"])
    t.check("审批任务已绑定", view["approval"]["task_id"].startswith("task-"), str(view["approval"]))
    t.eq("审批节点 id", view["approval"]["node_id"], "approval")

    nodes = stack.workflows.run_nodes(view["run_id"])
    answer_rows = [row for row in nodes if row["node_id"] == "answer"]
    t.check("回答节点已记账", bool(answer_rows), str(nodes))
    if answer_rows:
        t.eq("回答节点执行器 builtin_starter", answer_rows[0]["executor"], "builtin_starter")
        t.eq("回答节点成功", answer_rows[0]["status"], "succeeded")
    grant = stack.tools.grant_of(bot_id, "starter.customer_support.answer")
    t.eq("最小授权 permission", grant["permissions"], ["tool.invoke"])
    t.eq(
        "工具执行目标",
        stack.tools.get("starter.customer_support.finalize")["execution_target"],
        "builtin_starter",
    )

    fetched = client.get(f"/api/admin/quickstart/playground/{view['run_id']}", headers=auth)
    t.eq("运行查询 200", fetched.status_code, 200)
    t.eq("运行查询状态一致", fetched.json()["status"], "awaiting_approval")

    resolved = client.post(f"/api/admin/quickstart/playground/{view['run_id']}/resolve",
                           headers=auth, json={"decision": "approve"})
    t.eq("审批放行 200", resolved.status_code, 200)
    done = resolved.json()
    t.eq("放行后运行成功", done["status"], "succeeded")
    t.eq("放行回执", done["decided"], "approved")
    t.check("审批通过后无待决项", done["approval"] is None)
    t.eq("交付回执保留回答", done["answer"]["intent"], "order_status")
    rejected = client.post(f"/api/admin/quickstart/playground/{view['run_id']}/resolve",
                           headers=auth, json={"decision": "approve"})
    t.eq("重复审批 409", rejected.status_code, 409)

    run2 = client.post("/api/admin/quickstart/playground", headers=auth,
                       json={"bot_id": bot_id, "message": "退款怎么退"})
    t.eq("第二轮对话 200", run2.status_code, 200)
    view2 = run2.json()
    t.eq("第二轮意图", view2["answer"]["intent"], "refund")
    _expect_code(
        t, "非法决议 → decision_invalid", "decision_invalid",
        lambda: _json(client.post(f"/api/admin/quickstart/playground/{view2['run_id']}/resolve",
                                  headers=auth, json={"decision": "maybe"})),
    )
    rejected2 = client.post(f"/api/admin/quickstart/playground/{view2['run_id']}/resolve",
                            headers=auth, json={"decision": "reject", "reason": "不发送"})
    t.eq("驳回 200", rejected2.status_code, 200)
    t.eq("驳回后取消", rejected2.json()["status"], "cancelled")
    t.eq("驳回错误码", rejected2.json()["error_code"], "approval_rejected")
    t.eq("驳回回执", rejected2.json()["decided"], "rejected")

    empty = client.post("/api/admin/quickstart/playground", headers=auth,
                        json={"bot_id": bot_id, "message": "   "})
    t.eq("空消息 400", empty.status_code, 400)

    executor = BuiltinStarterExecutor(stack.db)
    executor.initialize()
    answer_request = ExecutionRequest(
        task_id="task-unit-answer", bot_id=bot_id,
        executor_ref="starter.customer_support.answer",
        payload={"input": {"message": "营业时间"}}, timeout_seconds=10.0,
    )
    result = h.async_run(_run_starter, executor, answer_request)
    t.eq("执行器 answer 成功", result.status, "succeeded")
    t.eq("执行器 answer 意图", result.output["result"]["intent"], "business_hours")
    t.eq("执行器 answer 标记 builtin", result.output["result"]["builtin"], True)
    finalize_request = ExecutionRequest(
        task_id="task-unit-finalize", bot_id=bot_id,
        executor_ref="starter.customer_support.finalize",
        payload={"input": {"message": "营业时间", "answer": result.output, "approved": True}},
        timeout_seconds=10.0,
    )
    receipt = h.async_run(_run_starter, executor, finalize_request)
    t.eq("执行器 finalize 成功", receipt.status, "succeeded")
    t.eq("执行器 finalize 交付", receipt.output["result"]["delivered"], True)
    t.eq("执行器 finalize 模板", receipt.output["result"]["template"], "customer_support")
    bad_phase = ExecutionRequest(
        task_id="task-unit-bad", bot_id=bot_id,
        executor_ref="starter.customer_support.unknown",
        payload={"input": {}}, timeout_seconds=10.0,
    )
    t.raises("非法阶段直接拒绝", ExecutorError, h.async_run, _run_starter, executor, bad_phase)
    missing = h.async_run(_run_starter, executor, ExecutionRequest(
        task_id="task-unit-noseed", bot_id=plain_id,
        executor_ref="starter.customer_support.answer",
        payload={"input": {"message": "hi"}}, timeout_seconds=10.0,
    ))
    t.eq("无模板绑定 → 失败态", missing.status, "failed")
    t.eq("无模板绑定错误码", missing.error_code, "seed_binding_missing")
    t.raises(
        "缺 bot_id 直接拒绝", ExecutorError, h.async_run, _run_starter, executor,
        ExecutionRequest(task_id="task-unit-nobot", bot_id="",
                         executor_ref="starter.customer_support.answer",
                         payload={"input": {}}, timeout_seconds=10.0),
    )


def _json(response: Any) -> Dict[str, Any]:
    """把非 200 响应当作异常抛给 :func:`_expect_code` 的调用方。"""
    body = response.json()
    if response.status_code != 200 or not body.get("ok"):
        error = QuickstartError(
            str(body.get("error") or "http_error"),
            str(body.get("detail") or ""),
            int(response.status_code),
        )
        raise error
    return body


def group_quickstart(t: Any, h: Any) -> None:
    _bootstrap(t, h)
    _templates(t)
    _routes(t, h)


GROUPS = {"quickstart": group_quickstart}
