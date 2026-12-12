# 工作流开发

工作流是「画布 JSON + 执行画像」的组合：管理台可视化编辑，
路由实现在 `studio/app/workflow_admin.py`，schema 校验与执行器在
`studio/app/workflows.py`，账本表为 `workflows` / `workflow_runs`。

## 1. 数据形状

模板字段：`schema`、`name`、`description`、`profile`、`graph`。

```json
{
  "schema": "popopx.workflow.v1",
  "name": "会议纪要助手",
  "description": "可选说明（≤2000 字符）",
  "profile": {},
  "graph": {
    "nodes": [
      {"id": "start", "kind": "trigger_message", "title": "收到消息",
       "config": {"match": "any"}, "position": {"x": 40, "y": 160}},
      {"id": "expert", "kind": "ai_expert", "title": "AI 专家",
       "config": {"prompt": "整理纪要草稿", "expert": "assistant"},
       "position": {"x": 260, "y": 160}},
      {"id": "deliver", "kind": "output", "title": "交付纪要",
       "config": {"format": "markdown", "title": "会议纪要", "channel": "chat"},
       "position": {"x": 480, "y": 160}}
    ],
    "edges": [
      {"source": "start", "target": "expert"},
      {"source": "expert", "target": "deliver"}
    ]
  }
}
```

节点 `kind` 仅限六种（`WORKFLOW_KINDS`）：

| kind | 作用 | `config` 关键字段 |
| --- | --- | --- |
| `trigger_message` | 消息触发 | `match`：`any` / `contains` / `prefix` / `regex`，可配 `pattern` |
| `trigger_schedule` | 日程触发 | 由日程协商流程注入输入，不在画布手动执行时生效 |
| `ai_expert` | AI 专家节点 | `prompt`、`expert` |
| `tool` | 白名单工具调用 | `tool`、`resource_kind`（`file`/`command`/`domain`）、`resource`、`operation` |
| `approval` | 人工审批挂起 | `prompt`、`approver` |
| `output` | 交付物 | `format`：`text` / `markdown` / `json`，`title`、`channel` |

约束：节点 ≤ `MAX_NODES`（64），边 ≤ `MAX_EDGES`（256），节点 `id` 匹配
`[A-Za-z0-9_-]{1,64}`，标题 ≤120 字符，节点 `config` 内文本 ≤8000 字符。
运行状态：`running` / `awaiting_user` / `succeeded` / `failed` / `cancelled`。

## 2. 执行画像（profile）

`profile` 与 Agent 的 `ExecutionProfile` 同一套归一化
（`app/orchestrator.normalize_profile`）：`allowed_paths`、`allowed_commands`、
`allowed_domains`、`allowed_capabilities`、`denied_capabilities`、
`max_runtime_seconds` 等。工具节点的资源必须在对应白名单内且不在拒绝列表，
否则校验报告 `runnable=false`，`POST .../run` 返回 403 `policy_denied`。
**默认拒绝**：空画像下工具节点一律不可执行，模板里的工具节点只是占位示例。

## 3. API

所有路由都要求管理令牌（`X-Studio-Token` / Bearer / Cookie+CSRF，见
[`API-AUTH.md`](./API-AUTH.md)）。

| 方法 | 路由 | 说明 |
| --- | --- | --- |
| GET | `/api/admin/workflows/template` | 新建示例模板 + 校验报告 |
| GET | `/api/admin/workflows/templates` | 行业模板目录（`studio/workflow_templates/*.json`，按 order/id 排序） |
| GET | `/api/admin/workflows/templates/{template_id}` | 单个行业模板 + 校验；未知 id 回 404，非法 id 回 400 |
| GET | `/api/admin/workflows?bot_id=` | 列表（附模板与 schema） |
| POST | `/api/admin/workflows` | 创建；body 含 `bot_id`、`name`、`graph`、`profile` |
| GET/POST | `/api/admin/workflows/{id}` | 详情（含最近 20 次运行）/ 更新 graph·profile·name·enabled |
| DELETE | `/api/admin/workflows/{id}` | 删除（审计 `workflow.delete`） |
| POST | `/api/admin/workflows/{id}/validate` | 校验草稿 graph/profile，不落库 |
| GET | `/api/admin/workflows/{id}/export` | 导出可移植模板 |
| POST | `/api/admin/workflows/import` | 导入模板（先校验后落库，审计 `workflow.import`） |
| POST | `/api/admin/workflows/{id}/run` | 启动一次运行 |
| GET | `/api/admin/workflows/{id}/runs` | 运行列表 |
| GET | `/api/admin/workflows/{id}/runs/{run_id}` | 单次运行详情 |
| POST | `/api/admin/workflows/{id}/runs/{run_id}/cancel` | 协作式取消（节点边界停止） |
| POST | `/api/admin/workflows/{id}/runs/{run_id}/decision` | 审批：body `{"approve": true/false}` |

运行入参：body 的 `inputs`（映射）或顶层 `message` / `trigger` /
`expert_outputs` / `tool_outputs`。`Idempotency-Key` 头（8–128 位字母数字
`_-`）可让同一键的重放直接返回首次运行，不重复执行。

审批流：`approval` 节点把运行置为 `awaiting_user` 并持久化各节点状态；
`decision` 通过后从挂起点继续（`approval_decision`），拒绝则按失败收尾。
决策写审计 `workflow.approval`（detail 为 `admin:approve` / `admin:deny`）。
运行中修改图会改变摘要，恢复时以 `workflow_changed` 409 拒绝，需重新运行。

## 4. 错误与状态码

- `400`：schema 校验失败，`reason` 是稳定错误码，`node_id` 指向出错节点。
- `403 policy_denied`：工具资源未过白名单（这是设计，不要放宽校验绕过）。
- `409`：运行不在 `awaiting_user`（`bad_state`），或恢复时图已变更。
- `404`：工作流/运行不存在。

## 5. 测试

在 `studio/app/selftest_workflow.py` / `selftest_p2.py` 的现有分组内加断言，
覆盖：缺省模板可校验、非法 kind/边/重复 id 被拒、未放行工具 403、
审批批准/拒绝两条路径、取消幂等、导入导出往返、审计行落地。
新增分组须同步 `.github/workflows/ci.yml` 与 `release.yml` 的计数门禁。

工作流同样以 AGPL-3.0-only 分发。
