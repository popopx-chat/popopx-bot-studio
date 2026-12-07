# ARCHITECTURE — 模块拆分与 Facade 约定（P2-01）

- 日期：2026-12-07
- 范围：`studio/app` 控制面（FastAPI + SQLite 账本）的第一批「Facade 先行」拆分
- 依据：`1207upprompt.md` P2-01（不允许一次性全部搬迁；优先建立兼容 Facade；保留旧 import 路径；避免循环依赖；明确模块职责；补齐单元测试；更新架构文档）

## 1. 规则

1. **旧导入路径是稳定契约。** 拆分后，`from app.<父模块> import <名字>` 必须继续可用；
   父模块通过显式 re-export（`from .<叶子> import ...`）维持该名字的同一对象身份。
2. **叶子模块只向内依赖。** 叶子不得导入自己的父模块；`app/selftest_p2.py` 的
   `p2:module-facades` 分组用**全新解释器**逐个验证「导入叶子 → 父模块不在
   `sys.modules`」，并断言 `父.名字 is 叶子.名字`。
3. **小步提交。** 每次只搬一类内聚内容（纯数据 / 纯函数 / 类型），父模块的其余部分
   不动；`guest_portal`、`im_bridge`、`agent_runtime` 的运行时类留待后续切片。
4. **行为零变化。** 拆分不触碰 HTTP 形状、审计记录、加密格式与 `__all__`；
   自检组（i18n / database / guest_portal / im_bridge / agent_engine）是回归闸门。

## 2. 本批拆分

| 父模块 | 叶子模块 | 迁移内容 | 叶子依赖 |
| --- | --- | --- | --- |
| `app/i18n.py` | `app/i18n_catalog.py` | `_ADMIN` / `_ADMIN_WORKFLOW` / `_SITE` 三套 21 语种目录与「工作流目录并入后台目录」的合并循环（`ADMIN_CATALOG` / `ADMIN_WORKFLOW_CATALOG` / `SITE_CATALOG`） | 仅标准库 |
| `app/database.py` | `app/db_schema.py` | `SCHEMA_VERSION` 与 14 步迁移 DDL（`MIGRATIONS`） | 仅标准库 |
| `app/guest_portal.py` | `app/guest_tokens.py` | `GuestError` / `GUEST_ERRORS` / `REASONS`、令牌常量与 `sign_token` / `verify_token` / `token_mask` 等编解码原语 | 仅标准库 |
| `app/im_bridge.py` | `app/im_codecs.py` | 凭据掩码与字段清洗、企业微信 AES/SHA1 报文加解密、Telegram / WhatsApp / 企业微信入站负载解析、消毒边界包装 | `output_guard` |
| `app/agent_runtime.py` | `app/agent_types.py` | `ExecutionProfile` / `SlotResult` / `Peer`、`wire_identity`、`PEER_REF_MAX` | `orchestrator`、`a2a` |

拆分后的行数（`wc -l`，2026-12-07）：

```
 396 app/i18n.py            3896 app/i18n_catalog.py
3540 app/database.py         679 app/db_schema.py
2576 app/guest_portal.py     178 app/guest_tokens.py
1887 app/im_bridge.py        467 app/im_codecs.py
3373 app/agent_runtime.py    162 app/agent_types.py
```

## 3. 依赖方向

```
i18n ────────→ i18n_catalog          （数据）
database ────→ db_schema             （数据）
guest_portal → guest_tokens          （原语）
im_bridge ───→ im_codecs → output_guard
agent_runtime → agent_types → orchestrator → database
                            → a2a → (database, eco_cards)
```

- 叶子之间没有相互导入；`agent_types → orchestrator → database` 是既有正常依赖，
  禁止的边只有「叶子 → 自己的父模块」。
- `agent_runtime.A2A_ID_CHARS` 这个纯转发别名随 `wire_identity` 一并移除（仓内无外部使用者）；
  `im_bridge.__all__`、`i18n.CATALOGS`、`database.SCHEMA_VERSION` 等对外形状不变。

## 4. 验证

```
cd studio
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group i18n
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group database
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group guest_portal
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group im_bridge
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group agent_engine
env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test --group p2_engineering   # p2:module-facades
```

`p2:module-facades` 的断言：三套目录别名同源、schema 版本/迁移表同源、`GuestError`
与令牌函数同类型/同函数、`ImBridgeError` 与入站解析同源、四类 Agent 类型同源，
以及五个叶子模块各自的「父模块零加载」纯度检查。

## 5. 后续切片（本批未做，按同一规则逐批进行）

- `guest_portal`：`render_page` / 文案与 `GuestPortal` 会话状态（依赖 i18n、eco_cards）。
- `im_bridge`：`BridgeConfig` / `ImConfigStore`（配置与凭据落盘）与 `ImBridge` 运行类、HTTP 路由。
- `agent_runtime`：`AgentRuntime` 运行类（日历/任务/审批/交付物编排）。
- `workflows.py` / `workflow_admin.py` / `tool_loop.py`：引擎与路由分离的候选，需先立
  Facade 与契约测试。
