# Popopx Bot Studio — Phase 0 基线分析（BASELINE）

- 生成时间：2026-12-07
- 仓库：`https://github.com/popopx-chat/popopx-bot-studio`
- 基线提交：`4b857d4e49787825d1192086d163c39f34c27aba`（tag `v1.1.0`）
- 工作区：`main` 分支；未跟踪文件 `prompt.md`、`1207upprompt.md`、`docs/readme-liquid-glass-draft.md` 属于用户，未改动、未纳入提交。

## 1. 运行环境（实测）

| 项 | 值 |
|---|---|
| 平台 | macOS 27.0.0 arm64 |
| Python（本地 venv） | 3.11.18 |
| Node / npm | v26.13.0 / 11.20.0（`console/node_modules` 已存在） |
| Docker CLI | 本机缺失（Docker 相关验证只能标记 BLOCKED，除非 CI 覆盖） |
| 现有测试框架 | 项目内置 `python3 -m app.main --self-test`（无 pytest） |

## 2. 当前架构

```
studio/app/
  main.py            FastAPI 装配、管理路由、鉴权、静态页（1508 行）
  config.py          Settings / .env 解析 / 回环约束 / 密钥文件（490 行）
  database.py        SQLite 账本、Schema v12、迁移、字段加密挂载（3866 行）
  bot_supervisor.py  popopx-cli 进程生命周期、端口、冷备导入导出（1396 行）
  ws_protocol.py     CLI WebSocket 协议与命令封装（916 行）
  gateway.py         入站事件总线（插件 → 规则 → 路由）
  rule_engine.py     关键词/正则回复规则
  router_engine.py   关键词/正则路由
  workflows.py       DAG 工作流：校验、执行、审批挂起、模板（1054 行）
  resource_policy.py 文件/命令/域名三级白名单 + 单次签名放行（773 行）
  capability_dispatcher.py 统一能力闸门（插件/网关/编排/工具循环）
  tool_loop.py       受控多步工具循环（1143 行）
  agent_runtime.py   替身机器人与执行画像（3504 行）
  guest_portal.py    访客一次性链接、预约、速率与会话（2703 行）
  a2a.py             A2A 帧 HMAC / 协商状态机（1518 行）
  im_bridge.py       Telegram / WhatsApp / 企业微信桥（2275 行）
  provider_registry.py 多 Provider 注册、探测与故障转移（749 行）
  reasoner_bridge.py 外部 LLM 兼容接口（565 行）
  field_crypto.py    AES-256-GCM 字段加密（HKDF 派生、随机 nonce、AAD）
  admin_audit.py     管理操作审计（动作/目标/字段名，不写明文）
  i18n.py            21 语种词条目录（4271 行）
  security/opaque_invite_codec.py 不透明邀请链接编解码
  selftest*.py       分组自检（35 组）
studio/plugins/      内置插件：auto_reply / llm_bridge / msg_router /
                     personal_agent / webhook_relay / welcome_guide
console/             React 19 + TS + Vite + glisse 玻璃控制台（产物入库）
site/                产品官网（零构建，运行时注入词条）
docker-compose.yml   以 python:3.11-slim 直接运行（仓库无 Dockerfile）
```

关键信任边界：

1. **管理面**：`STUDIO_ADMIN_TOKEN`（单令牌），路由统一 `Depends(require_admin)`；
   控制台前端以 `X-Studio-Token` 头传递。
2. **Open API**：每 Bot 独立 `bot_token`（`Authorization: Bearer` 或 `/bot<token>/` 路径），
   由 `open_api.require_bot` 校验，操作只作用于令牌所属 Bot。
3. **访客面**：HMAC-SHA256 一次性链接（`guest.key`），过期 + 次数 + 并发消费防护。
4. **A2A**：`::POPOPX_A2A::` 帧，HMAC-SHA256 常量时间比较 + 时间窗 + nonce 防重放。
5. **Agent 工具**：`CapabilityDispatcher` 默认拒绝，写/外发挂起等主人单次签名。
6. **本机隔离**：CLI 仅通过 `127.0.0.1` 控制端口通信；管理面默认只绑回环。

## 3. 测试基线（实测，2026-12-07）

```
python3 -m app.main --self-test   # Python 3.11.18
合计 12164 条断言，35/35 组，0 条失败，用时 26.2s
自检分组 35/35 组，断言 12164 条，失败 0 条
退出码 0
```

CI（`.github/workflows/ci.yml`）在 Python 3.11/3.12 双矩阵运行同一门禁，并以两条
精确 grep 固化 `35/35` 与 `12164` 计数。本任务的任何断言增删都必须同步重钉这两个计数。

未覆盖/未执行：

- 无 pytest 单测体系；全部断言在自检 Harness 内完成（临时目录 + 假 CLI）。
- 无前端自动化测试（`console/` 仅 `tsc --noEmit && vite build`；`tests/narrow_layout_check.mjs`
  是手工走查脚本，不在 CI）。
- 无 Docker 构建测试（仓库无 Dockerfile）。
- 无 lint / type-check / 依赖漏洞扫描 CI 步骤。
- 真实 popopx-cli、真实 SMP 服务器、真实手机、真实外部 IM / LLM 不在本地可验证范围。

## 4. 已发现问题清单与风险等级

等级：P0 = 身份/凭证/权限/远程攻击；P1 = 生产可靠性；P2 = 工程质量；P3 = 运维文档。

### P0

| 编号 | 问题 | 证据 | 风险 |
|---|---|---|---|
| P0-01 | 管理面接受 `?token=` URL Query 凭证 | `main.py:376-386` | 令牌落入访问日志/反代日志/浏览器历史/Referer；已有测试甚至断言「查询串方式通过」（`selftest.py:2525`） |
| P0-02 | 无 CSRF 防护；Cookie 认证的状态修改请求不校验 Origin/Referer | `create_app` 无任何中间件（`main.py:500-512`）；`request_token` 接受 `studio_token` Cookie（`main.py:386`）；仓库内无 `set_cookie`，Cookie 仅自检使用 | 一旦运维以反代注入 Cookie 方式登录，跨站 POST 可代发管理操作；GET 副作用未系统化排除 |
| P0-03 | 部分敏感凭证仍明文落库：`bots.bot_token`（`database.py:178`，精确匹配 `:1137-1142`）、`plugin_configs.config` 中的 `api_key` / `hook_secret`（`database.py:1991-2020`） | 已有 `field_crypto` 只覆盖 `bots.webhook_secret`、`model_providers.api_key`、IM 配置文件 | 数据库文件或备份泄漏即等同全部 Bot 的 Open API 令牌与插件密钥泄漏 |
| P0-04 | 身份边界未做跨身份矩阵测试；插件可显式传任意 `bot_id` 调 `CoreServices.send_*`（运行期由 dispatcher 把关，但缺少系统性证明）；Hook 端点通过 404/401 区分 Bot 存在性（`main.py:1294-1305`） | 现有 35 组自检无「guest/bot/plugin/admin 交叉越权」矩阵 | 单点回归可能悄悄打开越权口子 |
| P0-05 | A2A 已有 HMAC/常量时间/时间窗/nonce，但「认证失败审计」「目标限制」「跨身份矩阵」缺少系统化断言；`peek_negotiation_id` 读未验签帧仅用于选键（已有注释约束） | `a2a.py:548-614`（主链路完整）、`a2a.py:617-635` | 主实现已达标，剩余为测试与审计补强 |

### P1

| 编号 | 问题 | 证据 | 风险 |
|---|---|---|---|
| P1-01 | 容器默认 root；仓库无 Dockerfile，Compose 直接用 `python:3.11-slim` 并在启动时 pip install | `docker-compose.yml:18-33` | 容器逃逸面扩大、依赖不可复现；无构建/镜像扫描 |
| P1-02 | 用户正则直接 `re.search` 无长度/复杂度/超时防护 | `workflows.py:132-140, 795-805`；`rule_engine.py:178-196`；`router_engine.py:225-230` | 灾难性回溯（ReDoS）阻塞事件循环，整个控制面不可用 |
| P1-03 | Cron 只校验字符集与长度 `^[0-9*/,\- ]{9,64}$`，不校验字段数与范围；时区不校验 | `workflows.py:60, 142-148` | 非法 Cron 静默入库；时区拼写错误在触发时才暴露 |
| P1-04 | 文件工具已有 `canonical_path` + realpath + 白名单；缺少符号链接/编码穿越/超大文件的系统化测试 | `resource_policy.py:131-166`；`tool_loop.py:460-485` | 机制在，证据不足 |
| P1-05 | 命令执行已用 token 数组、去 shell 元字符、环境变量白名单、超时、输出截断；缺少「无 shell 拼接」的系统化断言 | `resource_policy.py:170-199`；`tool_loop.py:487-513` | 机制在，证据不足 |
| P1-06 | 外部 HTTP：`safe_webhook_url` 放行任意 https 主机（含私网/元数据地址）；Provider 只做域名后缀匹配，不做解析后 IP 检查；reasoner 仅 scheme/回环检查 | `main.py:1375-1386`；`open_api.py:566-597`；`provider_registry.py:67-96`；`reasoner_bridge.py:132-154` | SSRF：管理面可被诱导写入指向内网 https 服务的 webhook；DNS rebinding 未评估 |
| P1-07 | SQLite 已启用 WAL/busy_timeout/迁移事务；缺少数据库级备份/恢复命令与完整性检查测试 | `database.py:908-921, 1005-1040` | 运维只能冷备 Bot 包，不能整库备份 |
| P1-08 | 工具白名单/审批已实现；缺少「提示词声称已授权不能绕过服务端」的显式回归断言 | `tool_loop.py`、`capability_dispatcher.py` | 机制在，证据不足 |
| P1-09 | 审批 TTL/一次性/绑定摘要已实现；跨 Bot 复用与参数被静默修改的测试不足 | `resource_policy.py:44-52`、`tool_loop.py:75-85` | 机制在，证据不足 |
| P1-10 | 访客令牌已具备过期/次数/并发/限流/审计；跨 Bot 与角色矩阵测试可补强 | `guest_portal.py` | 机制在，证据不足 |

### P2 / P3

| 编号 | 问题 | 证据 |
|---|---|---|
| P2-01 | 巨型模块：`i18n.py` 4271 行、`database.py` 3866 行、`agent_runtime.py` 3504 行、`guest_portal.py` 2703 行、`im_bridge.py` 2275 行 | `wc -l` 实测 |
| P2-02 | 错误结构不统一：路由层 `fail()` 封套 vs FastAPI 默认 422 / 未捕获 500；无统一 Request ID | `main.py:438-442`；`create_app` 无异常处理器 |
| P2-03 | 日志无结构化字段、无 Request/Trace ID、无统一脱敏器 | `logging` 标准库直接使用 |
| P2-04 | 限流仅访客门户有（`guest_portal.py:527`）；管理面/Open API/Hook/A2A 无 | |
| P2-05 | Agent 工具循环有步数上限（6）、审批 TTL；缺统一 total 执行时长与并发上限文档化 | `tool_loop.py:68-85` |
| P2-06 | 工作流有 DAG/环检测/审批恢复；缺总执行超时与重复触发防护 | `workflows.py` |
| P2-07 | 无性能基线 | |
| P2-08 | 前后端契约靠自检断言；无 OpenAPI 契约测试/生成类型 | |
| P3-01 | 无多阶段镜像、无固定 digest、无 `.dockerignore` | |
| P3-02 | 配置校验较好；缺生产环境弱令牌强制、`.env.example` 新开关说明 | `config.py:469-472` |
| P3-03 | 有 `/healthz`、`/api/health`；无 `/ready`（DB/初始化状态） | `main.py:564-570` |
| P3-04 | 冷备 Bot 包有；无整库备份/恢复 | `main.py:1228-1270` |
| P3-05 | 管理审计已覆盖主要动作；登录/认证失败、权限拒绝、A2A 失败审计可补 | `admin_audit.py`、`database.py:100-125` |
| P3-06 | 缺 SECURITY.md、部署/配置/备份/API 认证/工作流/插件/Agent 工具/故障排查文档 | `docs/` 仅设计简报 |

## 5. 兼容性风险评估

- 变更 `request_token`（移除 Query Token）**会**改变现有外部脚本行为：需要显式开关
  `STUDIO_ALLOW_QUERY_TOKEN=1` 才能恢复旧行为，默认关闭；文档提供迁移指引。
- 加密 `bot_token` 需要 Schema v13（新增 `bot_token_hash` 列）。迁移必须：
  幂等、保留旧明文可读、失败回滚、不允许删库。
- 为鉴权 Cookie 增加 CSRF 校验只影响「以 Cookie 认证 + 状态修改」的组合；控制台前端
  始终使用 `X-Studio-Token` 头，不受影响。
- 统一错误封套会保留现有 `{ok,error_code,description}` 形状，只补充 `request_id`，
  不删除字段；`detail` 包裹保持。
- 新增限流默认阈值必须高于正常控制台操作频率，避免误伤；返回 429 并带 `Retry-After`。

## 6. 实施计划（按任务书顺序）

1. Phase 1：P0-01 → P0-05，每项代码 + 自检断言 + 回归。
2. Phase 2：P1-01 → P1-10；Docker 相关无本机 Docker，构建验证标记 BLOCKED 并在 CI 覆盖。
3. Phase 3：P2 工程项（新基础设施模块 + 大模块拆分的第一切片）。
4. Phase 4：P3 运维项（多阶段镜像、`/ready`、整库备份、文档）。
5. Phase 5：全量自检 + 前端构建 + 安全扫描（如工具可用）+ FINAL-REPORT.md。

> 约束遵循：不推倒重写、不删除既有能力、不伪造测试、不自动 `git push`、
> 不触碰用户未跟踪文件。每阶段完成后本地提交（不推送）。
