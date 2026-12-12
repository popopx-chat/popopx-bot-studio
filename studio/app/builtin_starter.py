"""``BuiltinStarterExecutor``：零外部依赖的开箱即用回答执行器。

模板绑定（``studio.seed_template`` 插件配置）里记录了模板 id 与语言；
执行器据此加载仓库内置的 ``seed_templates/*.json``，做关键词意图匹配并返回
知识片段引用。finalize 阶段把「已审批」落成交付回执。整个过程不发网络请求，
不需要外部模型、CLI 或 Mac Node。
"""

from __future__ import annotations

import time
from typing import Any, Dict, Mapping

from .executors import BaseExecutor, ExecutionHandle, ExecutionRequest, ExecutionResult, ExecutorError


class BuiltinStarterExecutor(BaseExecutor):
    kind = "builtin_starter"

    def __init__(self, db: Any, *, clock: Any = time.time) -> None:
        super().__init__(clock=clock)
        self.db = db

    def validate(self, request: ExecutionRequest) -> None:
        super().validate(request)
        if not str(request.bot_id or "").strip():
            raise ExecutorError("bot_id_missing", "内置执行器需要 bot_id")
        ref = str(request.executor_ref or "")
        if not ref.endswith(".answer") and not ref.endswith(".finalize"):
            raise ExecutorError(
                "starter_phase_invalid", f"executor_ref 必须以 .answer 或 .finalize 结尾：{ref!r}"
            )

    async def _execute(self, request: ExecutionRequest, handle: ExecutionHandle) -> ExecutionResult:
        from . import quickstart  # 延迟导入：模块级互相引用会成环

        binding = quickstart.seed_binding(self.db, request.bot_id)
        if binding is None:
            raise ExecutorError("seed_binding_missing", "该 Bot 没有开箱即用模板绑定")
        template = quickstart.load_template(str(binding.get("template_id") or ""))
        locale = str(binding.get("locale") or "en")
        payload = request.payload.get("input") if isinstance(request.payload.get("input"), Mapping) else request.payload
        message = str(payload.get("message") or "")
        persona = str(binding.get("persona") or "")
        if str(request.executor_ref).endswith(".answer"):
            outcome = quickstart.match_template(template, message, locale)
            outcome["persona"] = persona
            outcome["builtin"] = True
            return ExecutionResult(status="succeeded", output={"result": outcome})
        answer = payload.get("answer") if isinstance(payload.get("answer"), Mapping) else {}
        found = quickstart._find_answer(answer) or {}
        return ExecutionResult(
            status="succeeded",
            output={"result": {
                "delivered": True,
                "template": str(template["id"]),
                "intent": str(found.get("intent") or ""),
                "answer": str(found.get("answer") or ""),
                "sources": list(found.get("sources") or []),
                "approval": "recorded",
                "builtin": True,
            }},
        )


__all__ = ("BuiltinStarterExecutor",)
