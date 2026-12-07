# Popopx Bot Studio — 最终验收报告（Phase 5）

- 日期：2026-12-08
- 任务书：`1207upprompt.md`（P0 → P1 → P2 → P3 → Phase 5 最终验证）
- 基线提交：`4b857d4`（tag `v1.1.0`，Phase 0 起点）
- 最终提交：`4351ab3`（**本地提交，未推送**）
- 环境：macOS（darwin arm64）、Python 3.11.18（`../.venv`）、Node v26.3.0、
  **无 Docker/podman 守护进程**
- 用户未提交文件 `prompt.md`、`1207upprompt.md`、`docs/readme-liquid-glass-draft.md`
  全程未触碰；`git status` 中仅这三个未跟踪文件。

**结论摘要**：P0/P1/P2/P3 共 29 个任务项全部实施。P0–P2 零 BLOCKED，P3 仅
Docker 实机验证 BLOCKED（本机无容器运行时）。全量门禁 **39/39 组、12920 条
断言、0 失败、退出码 0**（连续三次）；前端 `tsc --noEmit && vite build` 通过；
`npm audit` 0 漏洞。前端测试套件与 Lint **未配置**，SAST/依赖 CVE 扫描器
**未安装**——这些项在 §6/§7 中如实标注，**未伪装为通过**。四阶段改动
**未提交到远端**、CI 未在远端重跑（符合「不自动 push」约束）。

### 1. 实施概况

| 指标 | 数值 | 证据 |
|---|---|---|
| 阶段提交 | `657df91`（P0）、`a34264b`（P1）、`d0217b4`（P2）、`4351ab3`（P3） | `git log --oneline` |
| 文件变更（去重） | **74 个文件**：新增 36 / 修改 38 / 删除 **0**；+15473 / −6766 | `git diff --name-status 4b857d4..4351ab3` |
| 分阶段规模 | P0 15 文件 +1843/−57；P1 23 +2688/−69；P2 35 +8937/−6630；P3 32 +2062/−67 | 各阶段 `git diff --stat`（跨阶段重复修改的文件合计只计一次，故四项之和≠74） |
| 自检组 | 35 → **39**（新增 `hardening` 148、`p1_hardening` 252、`p2_engineering` 173、`p3_engineering` 174） | `studio/app/selftest*.py` |
| 断言总数 | 12164 → **12920**（+756 = 新组 747 + 既有组新增 9；**无一条被删除或降强**） | 门禁行 |
| 数据库迁移 | schema **12 → 15**：v13（bots 令牌指纹+密文）、v14（guest_links 令牌密文+指纹）、v15（`admin_audit_logs.actor`+索引），全部为增量 ALTER | `studio/app/db_schema.py` |
| 新增环境变量 | 8 项：`STUDIO_ENV`、`STUDIO_ALLOW_QUERY_TOKEN`、`STUDIO_AUTH_FAILURE_LIMIT`、`STUDIO_AUTH_FAILURE_WINDOW`、`STUDIO_WEBHOOK_RATE_LIMIT`、`STUDIO_WEBHOOK_RATE_WINDOW`、`STUDIO_LOG_FORMAT`、`STUDIO_BACKUP_KEEP` | `config.py` / `.env.example` |
| 新增文档 | `SECURITY.md`、`CONTRIBUTING.md` + `docs/{DEPLOYMENT,ENVIRONMENT,API-AUTH,BACKUP,TROUBLESHOOTING,PLUGIN-DEV,WORKFLOW-DEV,AGENT-TOOL-DEV}.md` + `docs/audit/ARCHITECTURE.md`、`PERF-BASELINE.md` | 仓库 |
| 依赖变更 | 新增 `regex==2024.11.6`（真实可中断正则超时所需）；其余不变 | `studio/requirements.txt` |
| 门禁钉数 | CI/release 精确 grep 随各阶段同提交重钉：36/12318 → 37/12572 → 38/12745 → **39/12920** | `.github/workflows/{ci,release}.yml` |

### 2. P0 完成情况（`657df91`；门禁 36/12318/0）

| 任务项 | 状态 | 修改文件 | 核心实现 | 测试（组/条） | 结果 |
|---|---|---|---|---|---|
| P0-01 URL Query Token 移除 | 已执行 | `main.py`、`config.py`、`.env.example`、`selftest_hardening.py` | 查询串令牌**默认拒绝**（401）；`STUDIO_ALLOW_QUERY_TOKEN=1` 显式回退；弃用中间件/响应头；凭证来源标注 | `hardening:query-token` 8 | 绿 |
| P0-02 CSRF 全面防护 | 已执行 | `main.py`、`errors.py` | Cookie 会话（HttpOnly/SameSite/Secure 判定）+ 双重提交 + Origin/Referer 校验；免 CSRF 策略仅限安全方法；登出/GET 无副作用 | `hardening:csrf` 40 | 绿（真浏览器 E2E 未执行） |
| P0-03 敏感凭证保护 | 已执行 | `database.py`（v13/v14）、`field_crypto.py`、`main.py` | 五类凭证密文落盘 + 用途绑定 HMAC 指纹查询；历史明文幂等封存；响应剔除；轮换保持 | `hardening:secret-storage` 23 + `legacy-migration` 10 | 绿 |
| P0-04 身份认证与权限边界统一 | 已执行 | `main.py`（`require_admin`/`require_bot`）、既有 `CapabilityDispatcher` | 跨身份矩阵：无凭证/管理令牌/Bot 令牌/访客令牌/伪造令牌 × 管理面/Open API/他人路径/访客门户 | `hardening:identity-boundary` 18，叠加 `capability_scope` 102、`governance` 92、`security` 172 | 绿 |
| P0-05 A2A 通信安全 | 已执行 | `a2a.py`、`database.py` | 认证失败落 `negotiation_audit`（stage=`a2a`）：签名错/缺签名/过期/重放/冒名；审计不含帧体与密钥 | `hardening:a2a-audit` 20 + `a2a` 220 | 绿 |
| 附带：统一错误封套 + 结构化日志 | 已执行 | `errors.py`（新）、`logging_utils.py`（新）、`main.py` | `{ok:false,error_code,error,description,request_id}`；422 不回显输入；500 无堆栈；JSON 日志白名单 + 脱敏；访问日志不记查询串/请求头/正文 | `hardening:errors` 10 + `hardening:logging` 19 | 绿 |

### 3. P1 完成情况（`a34264b`；门禁 37/12572/0）

| 任务项 | 状态 | 修改文件 | 核心实现 | 测试 | 结果 |
|---|---|---|---|---|---|
| P1-01 Docker 非 Root 运行 | 静态已执行；实机 **BLOCKED** | `Dockerfile`（新）、`.dockerignore`（新）、`docker-compose.yml` | 专用 `popopx` 用户、依赖固化、`HEALTHCHECK`；compose 回环发布 + `cap_drop: ALL` + `no-new-privileges` | `p1_hardening` 容器契约节 | 静态绿；构建/运行 BLOCKED（无 Docker） |
| P1-02 ReDoS 防护 | 已执行 | `safe_regex.py`（新）、`database.py`、`rule_engine.py`、`router_engine.py`、`workflows.py`、`requirements.txt` | 静态危险形态拒绝 + `regex` 库真实可中断超时 + 输出截断；旧库危险正则运行期跳过、新值拒绝 | `p1` ReDoS 节，含真实超时中断 | 绿 |
| P1-03 Cron 严格验证 | 已执行 | `cron_expr.py`（新）、`workflows.py` | 5 段 Vixie 语义、IANA 时区、DST 规则、`next_fire`；保存期严格校验 | `p1` cron 节 | 绿（无常驻调度循环可测，属既有架构） |
| P1-04 文件路径安全 | 既有实现 + 补测/修复 | `agent_runtime.py`、既有 `resource_policy.py`/`deliverables.py` | 规范化、白名单、符号链接跳过；修复缺失 `SUMMARY_SUFFIXES` 的真实崩溃 | `p1` 路径节 + `deliverables` | 绿 |
| P1-05 命令执行安全 | 既有实现 + 补测 | `resource_policy.py`、`tool_loop.py` | 命令规范化/白名单、超时、环境裁剪、输出截断 | `p1` 命令节（真实 `asyncio` 子进程） | 绿 |
| P1-06 SSRF 防护 | 已执行 | `net_guard.py`（新）+ 全部出站调用点（`provider_registry`、`reasoner_bridge`、`llm_bridge`、`webhook_relay`、`main`/`open_api`） | scheme/端口/地址类别/DNS 钉扎/响应上限；**不跟随 3xx**；回环仅显式放行 | `p1` 出网节（本机回环临时服务） | 绿 |
| P1-07 数据库可靠性 | 已执行 | `database.py` | 备份/恢复/完整性检查、WAL 一致快照、子进程实测 | `p1` 数据库节（真实文件+锁/崩溃场景） | 绿 |
| P1-08 Agent 工具权限隔离 | 既有实现 + 补测 | `tool_loop.py`、`capability_scope` | 逐工具验权、参数数组执行、目标资源校验 | `capability_scope` 102 + `p1` 节 | 绿 |
| P1-09 人工审批加固 | 既有 broker + 补测 | `tool_loop.py`（`ToolApprovalBroker`） | 单次放行、TTL、每 Bot 待审上限、Ed25519/HMAC 签名 | `p1` 审批节 + `agent_tooling` 210 | 绿 |
| P1-10 Guest Portal 安全 | 既有实现 + 补测 | `guest_portal.py` | 令牌/限流/审计体系 | `guest_portal` 598 | 绿 |

### 4. P2 完成情况（`d0217b4`；门禁 38/12745/0）

| 任务项 | 状态 | 修改文件 | 核心实现 | 测试 | 结果 |
|---|---|---|---|---|---|
| P2-01 拆分核心模块 | 已执行 | 新增 `i18n_catalog.py`、`db_schema.py`、`guest_tokens.py`、`im_codecs.py`、`agent_types.py`；五个 Facade re-export；`docs/audit/ARCHITECTURE.md`（新） | 行为零变化拆分；依赖方向与拆分规则成文；允许延后的切片清单化 | 全量门禁（既有断言原样通过即兼容证明） | 绿 |
| P2-02 统一错误处理 | 已执行（审计+契约定型） | `errors.py`、各路由 | 封套键集/422/500 契约锁定；旧 `detail={...}` 形状刻意保留 | `hardening:errors` + 各组 | 绿 |
| P2-03 结构化日志 | 已执行 | `logging_utils.py`、`main.py` | JSON 单行白名单、`request_id`/`trace_id` contextvar、脱敏、访问日志最小化 | `hardening:logging` | 绿 |
| P2-04 Rate Limiting | 已执行 | `rate_limit.py`（新）、`config.py`、`.env.example`、`main.py`、`open_api.py`、`agent_admin.py`、`im_bridge.py` | 进程内滑动窗口；管理面/Bot/访客/Webhook 四处接线；401/429 分离 | `p2` 限流节 | 绿（多实例需共享存储，已文档化） |
| P2-05 Agent 执行可靠性 | 已执行 | `tool_loop.py` | Provider/工具/运行预算超时、调用上限、trace、上下文预算、取消检查、回复截断 | `p2` 节 | 绿 |
| P2-06 Workflow Engine 加固 | 已执行 | `workflows.py`、`workflow_admin.py` | 节点/总超时、取消、同步执行器 `to_thread`、输入上限、幂等运行 id、审批/取消路由 | `p2` 节 + `workflow` 45 | 绿 |
| P2-07 性能优化 | 已执行（测量优先） | `studio/tests/perf_baseline.py`（新）、`docs/audit/PERF-BASELINE.md` | 可复跑基线，先测量后优化 | 基线脚本可复跑 | 已测量（TestClient 进程内口径，真实网络栈未测） |
| P2-08 前后端类型契约 | 已执行 | `console/src/types.ts`（新）+ 6 个组件/模块；`lg-console.js` 重建入库 | 后端响应形状镜像、detail 信封解包、空值收窄 | `tsc --noEmit` + `vite build` + `p2:api-contract`（类型/封装/产物入库断言） | 绿（未做真浏览器点检） |

### 5. P3 完成情况（`4351ab3`；门禁 39/12920/0）

| 任务项 | 状态 | 修改文件 | 核心实现 | 测试 | 结果 |
|---|---|---|---|---|---|
| P3-01 优化 Docker 构建 | 静态已执行；构建 **BLOCKED** | `Dockerfile`（两阶段重写） | builder 仅装运行依赖 → runtime 仅 COPY 产物；基础镜像钉死补丁版 `python:3.11.14-slim-bookworm`；UID/GID 10001、数据目录 0750；`HEALTHCHECK /healthz`；digest 固定命令入文档 | `p3:containers` + `p1_hardening` 静态契约 | 静态绿；`docker build`/容器运行未执行（BLOCKED） |
| P3-02 环境变量与配置安全 | 已执行 | `config.py`、`.env.example`、`main.py` | `STUDIO_BACKUP_KEEP`（默认 20，负数拒绝）；生产空/弱/短令牌拒绝启动；Secret 掩码改固定 `********`（修复前缀+长度泄露） | `p3:config` | 绿 |
| P3-03 健康检查与可观测性 | 已执行 | `main.py` | `/health`（同 `/healthz` 载荷）、`/ready`（200/503，仅 data_dir/database/schema 可翻转；CLI 缺失仅提示）；503 不回显路径/异常名 | `p3:health` | 绿（TestClient 内验证） |
| P3-04 数据备份与恢复 | 已执行 | `main.py`（`--backup/--restore/--backup-keep`）、`database.py`（`prune_backups`）、`docs/BACKUP.md` | 在线备份 API、临时名+完整性校验+原子改名、0600；保留策略 skip 符号链接且绝不动 `*.pre-restore-*`；恢复前校验版本、拒绝降级、自动回滚副本；动作互斥退出码 2 | `p3:backup`（真实子进程全链路） | 绿 |
| P3-05 安全审计日志 | 已执行 | `db_schema.py`（v15）、`admin_audit.py`、`main.py`、`workflow_admin.py`、`im_bridge.py`、`docs/SECURITY.md` | 操作者指纹 `admin-sha256:<12hex>`；新增 `workflow.approval`/`tool.cancel`/`admin.auth_failure`/`admin.session_cookie_issued`；CSV 增 `actor`；审计只增不改不删 | `p3:audit` + `governance` 92 + `im_bridge` 197 | 绿；**并修复真实缺陷**：`require_admin` async 化后 `im_bridge` 五条路由未 await 导致鉴权绕过（详见 §7.1） |
| P3-06 文档 | 已执行 | 新增 10 份文档；`README.md`/`README.zh-CN.md` 更新 | 文档索引、实测计数 39/12920、schema v15；文档针脚与环境键全覆盖断言 | `p3:docs` | 绿 |

### 6. 测试结果（Phase 5 复跑，实测）

| 类别 | 状态 | 证据 |
|---|---|---|
| Python Tests | **已执行** | 仓库测试体系为内置自检（无 pytest 套件）。`cd studio && env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test`：第 1 次 12920/39/0、29.5 s；第 2 次 12920/39/0、29.1 s；Phase 5 终跑 12920/39/0、32.2 s——三次 RC 0。`compileall` RC 0；`pip check` 无损坏依赖。 |
| Frontend Tests | **未配置（未执行）** | `console/` 无测试框架、无 `test` 脚本、无测试文件。本轮只证明可构建，不能宣称前端行为有测试覆盖。 |
| Type Checks | **已执行（前端）** | `cd console && npm run build` = `tsc --noEmit && vite build`，0 类型错误；38 模块，产物 673.96 kB，与入库 `studio/static/liquid/lg-console.js`（673,958 B）一致。Python 侧无 mypy/pyright 配置——未配置。 |
| Lint | **未执行（未配置）** | 无 ESLint/Prettier/Ruff/Flake8 配置文件与依赖项。不以自定义脚本冒充 lint。 |
| Security Scan | **部分执行** | 已执行：`npm audit`（含 dev，0 vulnerabilities）、`pip check`、内置 `security` 172 / `governance` 92 / `capability_scope` 102 / `im_bridge` 197 / `hardening` 148 组；静态扫描确认 `studio/app` 无 `eval`/`exec`，Secret 形状命中仅为自检中的假凭证 fixture。未执行：bandit/pip-audit/qodersec 均未安装（SAST 与依赖 CVE 扫描缺位）。 |
| Docker Build | **BLOCKED** | `command -v docker`/`podman` 均未命中；`docker build` 与容器启动**未执行**。仅由 `p3:containers` + `p1_hardening` 做静态契约断言。有环境后的复核命令见 §9.4。 |
| Docker Compose 配置验证 | **部分执行（真校验 BLOCKED）** | 以 PyYAML 6.0.4 解析 `docker-compose.yml` 并断言：回环端口映射、`cap_drop: ALL`、`no-new-privileges`、命名卷、构建路径；`docker compose config`（变量展开/真校验）**未执行**（无 compose）。 |
| DB Migration Tests | **已执行** | `database` 110 条覆盖逐版本事务迁移；既有 v6 库补跑 v7–v15 九个迁移并断言台账；v12→v15 新增三迁移的列/索引断言；`p3:backup` 断言备份 schema 15、恢复拒绝降级、`pre-restore` 回滚副本。 |
| API Integration Tests | **已执行（进程内）** | `web_live` 60（真实 ASGI 生命周期与 WebSocket 握手）、`open_api` 119、`web_admin` 152、`agent_console` 396、`guest_portal` 598、`im_bridge` 197、`p3:backup` 真实子进程；外部系统（SMP/CLI/IM/模型）联调未执行。 |
| Core Regression Tests | **已执行** | 全量 39 组含全部 35 个既有组，断言从 12164 增至 12920，**无删除无降强**；CI/release 计数 grep 已同提交重钉并在本地日志上命中验证。 |

### 7. 尚未解决的问题

1. **Docker 实机行为未验证（BLOCKED）**：镜像构建、体积、层缓存、非 Root 实际写入、
   命名卷属主迁移、容器内 healthcheck——均只有静态保证。
2. **前端无自动化测试**：`console/` 自 `7f421af` 引入玻璃控制台起就没有测试覆盖；
   本轮只验证了类型与构建。前端行为回归无门禁。
3. **无 Lint 工具链**：Python/TypeScript 均无 lint 配置，风格与低级错误不设卡。
4. **无 SAST/依赖 CVE 扫描**：bandit、pip-audit、qodersec 均未安装；本轮安全扫描
   仅覆盖 `npm audit`、内置安全组与静态形状检查。
5. **真实外部集成未验证**：真浏览器（Safari/Firefox）、真机、真 `popopx-cli`、
   SMP 对端、真实 IM 平台、真实模型 Provider——与 P0–P2 报告一致的既有边界。
6. **CI 未在远端重跑**：改动未推送；重钉后的 grep 只在本地日志验证了字符串一致，
   远端 3.11/3.12 双矩阵以推送后的 run 为准。
7. **审计无自动清理**：`admin_audit_logs` 只增不删，归档/导出由主人执行
   （`SECURITY.md` 已写明设计选择）。
8. **限流为进程内**：多 worker/多实例需共享存储，已文档化但未实现。
9. **操作者指纹不区分多管理员**：系统只有单一管理凭证；指纹只证明「同一令牌 →
   同一指纹」。
10. **访客/A2A 审计在 `negotiation_audit`**，与 `admin_audit_logs` 导出通道不同。
11. **前端产物漂移风险**：`lg-console.js` 入库，CI 无 Node 步骤不重建；门禁只断言
    产物存在与可服务，不证明与 `console/src` 同步——靠提交纪律与 review。
12. **未执行项未伪装**：本节即任务书要求的「不得标记失败为成功、不得隐瞒问题」清单。

### 8. 剩余风险

| 风险 | 影响 | 现有缓解 | 状态 |
|---|---|---|---|
| async 鉴权直调（本轮已发生一次） | 鉴权被绕过（协程恒真） | `im_bridge` 已修复；未授权 401 断言固化；新增直调点须 `await` | 已修复，模式风险存续 |
| Docker 未经实机 | 部署首跑失败/权限错 | 静态契约 + 部署文档 + 复核命令 | BLOCKED |
| 前端零测试 | 玻璃控制台行为回归无感知 | `tsc`+构建+产物分发断言 | 未覆盖 |
| 回滚只能靠升级前冷备 | v15 库无法被旧程序读取；`--restore` 拒绝降级 | 升级前强制 `--backup`；`pre-restore-*` 副本 | 流程约束 |
| 加密密钥丢失 | v13/v14 加密列不可读（设计如此） | 密钥随数据卷/备份一并保管；文档警示 | 设计取舍 |
| 出网策略全拒 3xx | 少数经 302 的 Webhook 失败 | 属比任务书更严的安全取舍 | 已记录 |
| `regex` 私有 `re._parser` | 未来 Python 升级若移除 API | 不可用即退回文本级检查（少拒不放行） | 已兜底 |
| 限流多实例失效 | 分布式下可被放大 | 文档化；单实例部署为默认架构 | 已知边界 |
| 远端 CI 未验证 | 计数/环境差异未知 | 本地双次一致 + grep 命中 | 待推送后确认 |
| 真实外部集成 | 线上互通问题不可见 | 既有边界声明；不宣称已验证 | 未覆盖 |

### 9. 部署升级说明

#### 9.1 从旧版本升级（v1.1.0 / schema 12 → schema 15）

1. **维护窗口内停止服务**（恢复必须停服；备份可在服务运行时做在线快照）。
2. **升级前冷备**（推荐新二进制就位前用旧二进制做一次文件级冷备，或用新二进制
   在线备份）：
   ```bash
   ../.venv/bin/python -m app.main --backup /safe/place/studio-2026-12-08.db
   # JSON 输出含 path/bytes/sha256/integrity/schema_version
   ```
3. **部署新代码**（Docker 场景见 §9.4，必须重建镜像）。
4. **配置新环境变量**（可选，均有默认值）：`STUDIO_ENV`、`STUDIO_ALLOW_QUERY_TOKEN=0`、
   `STUDIO_AUTH_FAILURE_LIMIT=20`、`STUDIO_AUTH_FAILURE_WINDOW=300`、
   `STUDIO_WEBHOOK_RATE_LIMIT=300`、`STUDIO_WEBHOOK_RATE_WINDOW=60`、
   `STUDIO_LOG_FORMAT=text`、`STUDIO_BACKUP_KEEP=20`。**production 下管理令牌
   必须 ≥16 字符且非示例值，否则启动即拒绝。**
5. **启动**：迁移 v13/v14/v15 在启动时按逐版本事务自动执行（纯增量 ALTER+索引，
   不删列不动旧数据）；明文历史行在挂载密钥后幂等封存。
6. **验证**：
   ```bash
   ../.venv/bin/python -m app.main --check        # 依赖/目录权限，RC 0
   curl -s http://127.0.0.1:8090/ready            # {"ok":true,"ready":true,...}，schema 15
   ```
   `/ready` 503 时看 `checks.database/schema`；`/healthz`（Docker HEALTHCHECK 用）
   只要进程活着即 200，摘流请对 `/ready` 做就绪检查。

#### 9.2 回滚

- 旧程序**读不了** schema 15 库，且 `--restore` 拒绝把高于程序的备份降级恢复。
  回滚路径 = 停服 → 换回旧二进制 → 用**升级前冷备**（schema 12）恢复：
  ```bash
  ../.venv/bin/python -m app.main --restore /safe/place/studio-2026-12-08.db
  ```
  恢复会先把目标复制为 `pre-restore-<时间戳>-<随机>` 再原子替换，失败自动回滚。
- 注意：升级后写入的数据（含加密列）在回滚中丢失属预期；一旦封存，移除密钥文件
  会令加密列不可读（设计如此）。

#### 9.3 备份与保留

- 备份：`python3 -m app.main --backup [目标路径] [--backup-keep N]`；默认命名
  `backup-*.db`，文件 0600，先临时名并通过 `integrity_check` 后原子改名，目标已存在
  拒绝覆盖。`--backup-keep 0` 停用清理；清理**绝不触碰** `*.pre-restore-*`。
- 恢复前先停服；恢复会清理残留 `-wal`/`-shm`。完整命令与排障见 `docs/BACKUP.md`。

#### 9.4 Docker 部署（本机 BLOCKED，需在有 Docker 的机器执行）

```bash
docker compose build
docker compose up -d
docker compose exec studio id -u        # 期望 10001（非 Root）
curl -s http://127.0.0.1:8090/ready     # 期望 ok:true / schema 15
docker compose down && docker compose up -d   # 验证命名卷数据仍在
```
- 镜像为两阶段构建，基础镜像固定 `python:3.11.14-slim-bookworm`；生产建议再固定
  digest（获取命令见 `docs/DEPLOYMENT.md`），**不要离线猜哈希**。
- 旧 root 属主数据卷的一次性迁移（仅限旧卷）：
  ```bash
  docker run --rm -v popopx-bot-studio-data:/d --user root alpine chown -R 10001:10001 /d
  ```
- compose 仍只发布 `127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`，`cap_drop: ALL`、
  `no-new-privileges`，空令牌 fail-closed。

### 10. 最终验收标准对照

| 验收项 | 状态 | 证据 |
|---|---|---|
| P0 安全问题全部修复 | 已执行 | `hardening` 148 + 各安全组全绿 |
| P1 加固项落地 | 已执行（Docker 实机 BLOCKED） | `p1_hardening` 252 + §3 |
| P2 工程化落地 | 已执行 | `p2_engineering` 173 + §4 |
| P3 工程化与交付质量 | 已执行（Docker 构建 BLOCKED） | `p3_engineering` 174 + §5 |
| 后端测试通过 | 已执行 | 12920/39/0，RC 0 ×3 |
| 前端构建成功 | 已执行 | `tsc --noEmit` + `vite build`，产物一致 |
| 前端测试 | 未配置 | §6 如实标注 |
| 类型检查 | 已执行（前端）；Python 未配置 | §6 |
| Lint | 未配置 | §6 |
| 安全扫描 | 部分执行 | npm audit 0 + 内置安全组；SAST/CVE 缺位 |
| Docker 构建 | BLOCKED | §6/§9.4 |
| Compose 配置校验 | 静态已执行；真校验 BLOCKED | §6 |
| 数据库迁移测试 | 已执行 | §6 |
| API 集成测试 | 已执行（进程内） | §6 |
| 核心回归 | 已执行 | 39 组全量，断言只增不减 |
| 文档更新 | 已执行 | 10 份新文档 + 双 README + `p3:docs` |
| 向后兼容 | 已执行 | 迁移纯增量、API 路径/CLI 参数不变、旧断言原样通过 |
| 不推倒重写/不删能力/不降断言 | 已执行 | 删除文件 0；12164→12920 只增；各阶段报告可核 |
| 不自动 push | 已遵守 | 4 个提交均在本地，远端未动 |
| 用户未提交文件 | 已遵守 | 三份未跟踪文件未触碰 |

**报告边界声明**：本报告中凡标「已执行」的项均有本轮可复跑命令或日志证据；
标「BLOCKED」的项（Docker 构建/运行、真 compose 校验）**未执行**，不得视为通过；
标「未配置/未执行」的项（前端测试、Lint、SAST/CVE 扫描、真实外部集成）为已知
缺口，后续阶段应优先补齐前端测试与容器实机验证。

---

## 附：第二轮独立复核更正（2026-12-08）

本节由第二轮独立验收追加，**不改写上文历史记录**；上文数字与结论均为 `e8cc86c`
当时的状态。以下为按真实源码与调用路径复核后的事实更正：

1. **断言总数 12920 → 12941**。新增 21 条安全断言：`p1_hardening` 252→258（IPv4-mapped/
   IPv6 字面量与解析缓存策略 6 条）、`a2a` 220→223（并发 nonce 3 条）、
   `im_bridge` 197→200（XML DOCTYPE/ENTITY 3 条）、`agent_tooling` 210→219（审批篡改 9 条）。
   CI/release 精确计数 grep 已在本轮提交中重钉为 12941，本地命中两条针脚。
2. **「P0–P2 零 BLOCKED」不等于「零缺陷」**。第二轮发现并修复 3 个真实安全缺陷
   （均附回归测试，A/B 证明修复前可复现）：
   - **P0-05 A2A 重放原子性**：`NonceCache` 原为 `__contains__` + `add` 两步，
     并发下同一 nonce 可被两个线程同时放行。已改为锁内原子 `consume`
     （`a2a.py:172`），`decode_frame` 只认 `consume`（`a2a.py:617`），并加 16 线程
     并发测试与「只暴露 consume 的探针对象」测试。
   - **P1-06 SSRF 缓存策略串用**：`resolve_checked` 的 30s 解析缓存只存 IP。
     命中缓存时曾跳过本次调用者的 `allow_loopback` 策略校验（先显式放行一次，
     后续未授权调用即复用缓存）。现在缓存命中时同样过 `_validate_resolved`
     （`net_guard.py:184,215`），并加「缓存命中不放行未授权回环」对照测试。
   - **P1-09 审批参数绑定**：审批摘要在挂起时计算，但 resume 前未对「当前待执行
     工具+参数」重算比对；运行状态被篡改后，合法签名仍会执行被替换的参数。
     现在 resume 前用常量时间比较重算摘要，不一致即拒绝、消费回执并审计
     （`tool_loop.py:1140-1168`），附篡改 + 未篡改双对照测试。
3. **依赖安全**：旧钉版（cryptography 44.0.0、经 fastapi 0.115.6 引入的
   starlette 0.41.3）经 `pip-audit 2.10.1` 实测含 **26 条已知漏洞**；本轮升级为
   fastapi 0.165.2 / uvicorn 0.56.0 / cryptography 51.0.1（starlette 1.10.0），
   重扫为 **0 条**，并在升级后的干净虚拟环境中跑通全量门禁（12941/39/0，RC 0）。
4. **P2-07 性能基线**为 TestClient 进程内测量，不含真实 uvicorn 网络栈与外部
   服务；原文已注明，本轮复核确认其不能作为线上容量结论。
5. **文件统计**：上文「74 个文件 +15473/−6766」是 `4b857d4..4351ab3` 的区间数；
   含报告提交 `e8cc86c` 后全区间为 **75 个文件（37 新增 / 38 修改 / 0 删除），
   +15701/−6766**。
6. 上表 P0-05/P1-06/P1-09 的「绿」应理解为「当时测试通过」；上述缺陷说明对应
   实现当时并不完整，现已由第二轮修复与测试补齐。其余结论经复核维持不变。
