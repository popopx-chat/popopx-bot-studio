# 运维 Runbook（POPOPX Bot Studio）

面向已经跑起 Studio、准备升级/排障/审计的运维者。所有命令都在仓库根目录执行；
需要 Python 时使用运行 Studio 的同一解释器与虚拟环境。本文只写本仓能验证的事实，
**不把“协议级通过”写成“真机通过”**。

## 1. 先记住五条红线

1. 一个 `STUDIO_DATA_DIR` 同一时刻只允许一个进程。横向扩容（多副本/多 worker）
   当前不支持，见 §3。
2. 升级前先备份；降级不受支持。**v1.2.0（schema v15）→ v1.3.0-ready
   （schema v17）必须先执行 `--backup`；v17 备份不被 v15 程序接受，不能只换
   程序不换库。** 备份/恢复见 §2。
3. 审批、取消、派发全部 fail-closed：拿不到授权或状态不明时拒绝，不猜测。
4. 审计与日志不记录聊天正文、令牌、私钥。导出审计也不要带敏感上下文。
5. `prompt.md`、`1207upprompt.md` 等运行资产不属于发布物，不要打包、不要提交。

## 2. 升级前：冷备份与可恢复性

### 2.1 账本备份（必须）

```bash
cd studio
../.venv/bin/python -m app.main --backup
```

- 默认写到 `<data_dir>/backups/backup-YYYYmmdd-HHMMSS-xxxx.db`，文件 `0600`，
  目录 `0700`；输出 JSON 含 `path`、`bytes`、`sha256`、`integrity`、`schema_version`。
- 备份使用 SQLite 在线备份 API，WAL 下是一致快照；服务运行中也可以备份。
- 目标已存在时拒绝覆盖；`--backup-keep N` 只清理 `backup-*.db`，**不动**
  `*.pre-restore-*` 回滚副本；`--backup-keep 0` 停用清理。
- 把备份文件与 JSON 输出（含 SHA-256）一起归档；只拷数据库、不记摘要，等于
  放弃事后校验。

### 2.2 恢复演练（推荐，不碰生产）

```bash
cd studio
../.venv/bin/python tests/db_upgrade_drill.py
```

演练在临时目录里跑真实 SQLite：v12→v17 逐迁移、幂等重开、迁移中断回滚、
WAL 一致备份、完整性、恢复前副本、恢复回滚、拒绝降级、字段密钥 custody。
CI 的 `drills` job 每次都跑；生产账本不应被演练触碰。

### 2.3 恢复（必须停服务）

```bash
systemctl stop popopx-bot-studio        # 或 launchctl stop / docker compose stop studio
cd studio
../.venv/bin/python -m app.main --restore /safe/place/studio-2026-12-12.db
systemctl start popopx-bot-studio
curl -sS http://127.0.0.1:8090/ready
```

恢复前会校验 `integrity_check` 与 `schema_migrations`，先复制
`studio.db.pre-restore-*`，再原子替换；失败自动用回滚副本恢复。备份 schema
高于当前程序时拒绝恢复（`拒绝降级恢复`）。`--restore` 与 `serve` 共用同一把
`flock`，因此服务未停时不会执行。

## 3. 单实例约束（exit 75）

启动时对 `<data_dir>/studio-runtime.lock` 取 `flock` 排他锁；取不到时向 stderr
打印持有者 PID/用途，并以**退出码 75** 拒绝启动。`--restore` 也持同一把锁。

```bash
# 看锁文件里的诊断信息（不代表锁仍被持有；flock 由内核在进程崩溃时释放）
cat "$STUDIO_DATA_DIR/studio-runtime.lock"
```

多实例为什么危险：`ResourceGate`、`ToolApprovalBroker`、IM 出站审批 outbox、
执行器句柄与现有 WebSocket 连接是**进程内**状态；两个进程共享一个数据目录时，
一次性审批彼此不可见，取消也可能落不到真正执行的那一端。v16/v17 已把 16 态
任务审批、PAP nonce、限流计数落库，但这不解除单实例约束。

支持的部署：

- systemd / launchd：单进程单元；
- Docker：1 个副本，数据卷只挂给该容器；
- 反向代理：所有请求打到同一个监听地址，不按路径拆成多个 Studio。

不支持：同一数据目录多副本、多 worker `uvicorn --workers N`、Kubernetes 水平
扩容。需要多实例时应先做基于 SQLite 的原子领取改造，而不是只加进程内锁。

## 4. 探针：`/healthz` vs `/ready`

| 探针 | 回答的问题 | 不通过时 |
| --- | --- | --- |
| `GET /healthz`（`/health`、`/api/health` 同载荷） | 进程是否活着、能否回 HTTP | 进程崩溃/端口不通 |
| `GET /ready` | 是否能正确服务：数据目录存在、SQLite 可读、schema 与程序一致 | 返回 **503**，`checks` 指明 `data_dir` / `database` / `schema` |

```bash
curl -sS http://127.0.0.1:8090/healthz
curl -sS http://127.0.0.1:8090/ready
```

`/healthz` 不检查 CLI、外部 Provider、远端 PAP 对端；这些只出现在
`checks`/`status()` 的信息字段里。CLI 缺失不会让实例 not ready，但 Bot 生命周期
操作会降级（见 DEPLOYMENT §1）。`/ready` 返回 503 时先看 `checks.schema`：
程序刚升级而数据库未迁移、或恢复/回滚后版本不一致，都不要强行放流量。

## 5. 升级路径

> **强制前提：v1.2.0（schema v15）→ v1.3.0-ready（schema v17）**
>
> 1. 先停服务（或走在线更新的排空流程），再执行
>    `cd studio && ../.venv/bin/python -m app.main --backup`，把 JSON 输出
>    （`path`/`bytes`/`sha256`/`integrity`/`schema_version`）与备份文件一起归档。
> 2. 本升级**不支持降级**：旧程序不认识 v16/v17 新表，`--restore` 会拒绝高于
>    自身 schema 的备份；回滚必须同时恢复旧程序与升级前备份（§5.3）。
> 3. 在线更新生成的 `.pre-update-<version>.bak` 只防自动更新失败，不替代这份
>    手工冷备份（§2.1）。

### 5.1 签名在线更新（首选）

发行包已带 `popopx-studio update`：

```bash
popopx-studio update status --json
popopx-studio update check --json          # 只读：拉取、验签、策略判定
popopx-studio update apply --yes           # 会排空租约、备份数据库、切换目录
popopx-studio update rollback --yes --reason manual
```

`apply` 的顺序（详见 [`SELF-UPDATE.md`](./SELF-UPDATE.md)）：

1. 校验签名、`SHA256SUMS.txt`、`BUILD-MANIFEST.json`、归档成员规则；
2. staging 解包到运行目录同一父级；运行目录不是 git 工作区；
3. 写 `phase=prepared` 标记；
4. `install → install.old-<时间戳>`（rename 1）；
5. 把 `.env`、`.venv`、`var`、`dist` 搬进新树（`preserved_moved`）；
6. `staged → install`（rename 2，`installed_new`）；
7. 执行 `UPDATE_RESTART_COMMAND`（30 秒超时，不经 shell）；
8. 成功 `completed`；失败 `restart_failed`，新树移到 `.failed-*`，旧树换回，
   再重启旧版本（`rolled_back`）。

在线更新会在切换前生成 `<db>.pre-update-<version>.bak`（`0600`，立即
`integrity_check`），失败时数据库与版本一起回滚。**数据库备份不替代 §2 的手工
备份**：一个防自动更新，一个防磁盘/误删/迁移事故。

### 5.2 手工升级

```bash
# 1) 停服务
systemctl stop popopx-bot-studio
# 2) 备份（见 §2）
cd studio && ../.venv/bin/python -m app.main --backup
# 3) 解包新版本到独立目录，保留 .env/.venv/var/dist
# 4) 启动并验证
systemctl start popopx-bot-studio
curl -sS http://127.0.0.1:8090/ready
```

启动时 `recover_on_start` 会读更新标记并收敛：`prepared` 丢弃 staging；
`swapped_old`/`preserved_moved` 根据 install 是否存在向前完成或回滚；
`installed_new`/`completed`/`restart_failed` 清理旧树或恢复；无法识别时清标记并
报 `unknown_phase_discarded`。出现 `manual_recovery_needed` 时**不要继续删除
目录**，先保留现场。

### 5.3 回滚

优先用 `popopx-studio update rollback --yes`。手工回滚必须同时回退程序和数据库：

```bash
systemctl stop popopx-bot-studio
# 恢复与旧程序同版本的账本备份（§2.3）
cd studio && ../.venv/bin/python -m app.main --restore /safe/place/studio-before-upgrade.db
systemctl start popopx-bot-studio
curl -sS http://127.0.0.1:8090/ready
```

schema v17 只新增表/索引，不改写既有列；但旧程序不认识新表，且 `--restore`
会拒绝高于自身版本的备份，所以“只换程序不换库”不成立。

## 6. 重启后的状态语义（fail-closed）

| 状态 | 持久化？ | 重启后行为 |
| --- | --- | --- |
| 16 态任务、审批绑定、事务 Outbox | **是**（schema v16） | 任务/审批记录仍在；已消费审批不复活，过期/撤销仍拒绝 |
| `dispatch_jobs`、租约、DLQ | **是**（schema v17） | Worker 启动后 `recover()`；过期租约按退避重试，超过 5 次进 DLQ |
| PAP 入站 nonce、回调去重 | **是**（`task_nonces` / `task_callback_seen`） | 重放仍 409 / `callback_replayed` |
| 限流计数（访客/工具） | **是**（`platform_rate_hits`） | 跨重启保留；存储不可读时拒绝（fail-closed） |
| `ResourceGate` 待审批/已批准未消费 | **否**（进程内） | 重启即丢；必须重新发起并重新签名，旧 request_id 不可用 |
| `ToolApprovalBroker` 一次性工具审批 | **否**（进程内） | 同上；旧批准不能在新进程消费 |
| IM 出站审批 outbox | **否**（进程内） | 重启后需重新触发；未发送内容不会自动补发 |
| 执行器句柄/取消回执 | 进程内 | 重启后无法取消旧句柄；按任务状态与远端协议如实标注，不伪造取消成功 |

因此：升级/重启前先处理完待审批；重启后不要引用旧 `request_id`。任务账本里的
审批是持久事实，但它的**一次性消费**设计仍然只允许成功消费一次，任何“再放行
一次”都必须重新审批。

## 7. 权限诊断：`scope_violation` 怎么查

能力闸门按顺序拒绝：`capp_t` 范围（`scope_violation`）→ 画像显式拒绝
（`explicitly_denied`）→ 资源白名单（`resource_not_allowed`）→ 默认拒绝
（`capability_not_allowed`）。`resource_gate` 一次性签名只能解除画像/资源拒绝，
**不能**把超出 `capp_t` 范围的操作复活。

```bash
# 看拒绝日志（只含能力名、原因、Bot id、domain:action，不含目标值/正文）
curl -sS -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "http://127.0.0.1:8090/api/admin/audit-logs?action=capability.scope_violation&limit=100"

# 全量导出（CSV/JSON；同样零明文）
curl -sS -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "http://127.0.0.1:8090/api/admin/audit-logs/export?format=json" > audit.json
```

| 症状 | 含义 | 处理 |
| --- | --- | --- |
| `scope_violation`，detail 为 `domain:action` | 操作超出令牌/会话声明的 `capp_t` 范围 | 收窄调用或由所有者重新签发带该范围的新令牌/新会话；不要改画像白名单绕过 |
| `scope_violation`，detail 为 `invalid:<code>` | 范围声明本身不可解析 | 修正声明形状；继续拒绝直到可解析 |
| `explicitly_denied` | 画像 `denied_capabilities` 命中 | 移除拒绝项或改走别的能力 |
| `resource_not_allowed` | 文件/命令/域名不在三级白名单 | 把具体目标加入白名单，或走一次性 `resource_gate` 审批 |
| `resource_target_required` | 资源类能力调用未带具体目标 | 带 `target` 再调用；只报能力名不会放行 |
| `capability_not_allowed` | 写/敏感能力默认拒绝 | 在画像 `allowed_capabilities` 显式授权，仍需逐目标复核 |

审计行 `action=capability.scope_violation` 的 `fields` 只记录 `capability`，
`detail` 只到 `domain:action` 或解析错误码；不要把路径、域名、命令或正文人为
补进审计。需要复现时用 staging 的只读调用，不要在生产放宽范围。

## 8. 日常检查与事故矩阵

| 症状 | 先查 | 动作 |
| --- | --- | --- |
| 启动即退出 75 | `studio-runtime.lock` 持有者 | 停掉旧进程/容器；不要删除锁文件当修复 |
| `/ready` 503 `data_dir` | 数据目录权限/挂载 | 恢复 `0700` 与属主；不要把目录建在临时盘 |
| `/ready` 503 `schema` | 程序与数据库版本 | 用匹配版本启动或按 §2 恢复；不要手改 `schema_migrations` |
| 备份 `integrity_check` 失败 | 磁盘满/源库损坏 | 换更早备份；检查磁盘；不要手工改字节 |
| 恢复 `拒绝降级恢复` | 备份来自新版本 | 先升级程序，再恢复 |
| 任务长期 `QUEUED` | Worker 是否运行、`dispatch_jobs`/DLQ | 看 Operations Center Task Center 与 `dispatch_events`；不要手工改状态行 |
| 重复回调 409 | 正常防重放 | 保留日志；不要为“让它过”删除 `task_nonces` |
| `scope_violation` 增多 | 范围声明/令牌 | 按 §7；不得改闸门放行 |
| 审计导出为空 | 过滤条件/动作名 | 去掉 `action` 过滤重试；确认读的是正确 `data_dir` |

## 9. 日志、审计与保留

- 结构化日志字段与安全事件以代码为准；不要为了排障打开正文/令牌日志。
- `admin_audit_logs` **没有自动删除**策略；需要归档时用导出接口，按组织策略
  离线保存。备份包含审计表，恢复即恢复审计。
- Operations Center 的六个面板读取真实状态；`status()` 是纯读，`probe()` 才会
  发一次 5 秒只读探测。看到 `unknown`/`skipped` 不要解读为在线。
- 生产环境保持 `STUDIO_HOST=127.0.0.1` + 反向代理；代理必须覆写
  `X-Forwarded-Proto`，且只让代理访问应用端口。

## 10. Operations Center 六面板与真实 CLI 验收

### 10.1 六面板一句话（用户向）

`/ops` 是只读聚合页，数据接口全部要求管理令牌；面板只输出计数、状态与标识符，
不显示消息正文、令牌或 Secret 明文。六个面板分别回答：

| 面板 | 一句话 |
| --- | --- |
| Bot Fleet | 每个 Bot 的状态、工具授权数与派发作业分布——看“谁在用哪些工具、积压在哪”。 |
| Workflow Monitor | 草稿/已发布工作流数量、运行按状态计数与等待审批的运行——看“流程卡在审批还是失败”。 |
| Task Center | 16 态任务计数、Worker 心跳/租约、最近任务与死信（DLQ）——看“任务为什么没动”。 |
| Integration Center | Chat/Node/Service/ExternalPAP 四条适配器的 `enabled`/`configured`/`reachable`/`last_error` 与 PAP 配置概况——看“哪条外部通道配好、探测过、失败在哪”。 |
| Security Center | 审批授予/消费/撤销/过期计数、工具授权、Secret/nonce 数量、拒绝事件与最近审计——看“有没有越权或被拒动作”。 |
| Resource Center | 作业按状态、工作流运行/节点、工具注册、用量与限流计数、PAP 结果、Worker 排空与签名更新状态——看“资源、配额与更新在哪一步”。 |

**`status()` 未探测不等于在线**：面板原样展示适配器的 `reachable`
（`not_configured` / `unknown` / `ok` / `failed` / `skipped`）。`status()` 是纯读，
不建 socket；只有在 Integration Center 显式点击探测（或调用
`POST /api/admin/ops/adapters/probe`）才会发一次 5 秒超时的只读 `probe()`。
`unknown` / `skipped` / `not_configured` 都不是“已连通”，也不能用来解除 PAP 的
BLOCKED 状态。

### 10.2 可选：真实 `popopx-cli` 验收（默认离线自检不含）

默认 `python3 -m app.main --self-test` 使用 `studio/tests/fake_popopx_cli.py`：
它讲同一套本机 WebSocket 协议、把 profile 存在独立 `bot_chat.db`，因此 CI 与离线
自检**不需要**真实 CLI，也不会下载二进制。真实 CLI 只作为可选手工验收，不进入
默认 CI，也不能替代 `docs/PAP-V1.md` §7 的 Unblock Criteria。

步骤（使用 staging 数据目录，不要碰生产实例）：

1. 从你信任的来源取得 `popopx-cli`（本仓不捆绑；发行安装脚本从其固定 Release
   源下载并校验 SHA-256），安装为 `/usr/local/bin/popopx-cli`，或设置
   `CLI_BIN_PATH` 指向它。先用 `test -x` 或 CLI 自带的版本命令确认可执行。
2. 先切到独立数据目录，管理令牌只放环境变量（不要用 `--token` 放命令行）：
   ```bash
   export STUDIO_DATA_DIR="/tmp/studio-cli-accept-$(date +%s)"
   export STUDIO_ADMIN_TOKEN="…"
   ```
3. 只做配置/依赖体检（不监听端口，也不会启动 CLI）：
   ```bash
   cd studio
   ../.venv/bin/python -m app.main --check
   ```
   输出 JSON 里的 `settings.cli_bin_path` 应指向真实二进制；缺依赖或目录问题会
   以非 0 退出。确认后再启动 staging 实例：
   ```bash
   ../.venv/bin/python -m app.main --serve --port 8190
   ```
4. 在 `/` 控制台或 `POST /api/admin/bots` 创建一个测试 Bot（`start=true`），确认
   Bot 进入 running、日志/审计出现 `bot.create` 与生命周期事件，且
   `BOT_WS_PORT_BASE..BOT_WS_PORT_MAX`（默认 5230–5299）没有冲突。
5. 发送一条测试消息并等待回执；检查 `/api/admin/audit-logs` 与任务记录，确认
   消息链路与取消/恢复等本地能力可用。
6. 停止 staging 实例，归档证据：日期、CLI 版本与二进制 SHA-256、Studio 版本与
   提交 SHA、Bot/任务 id、通过/失败点；不要保留令牌或聊天正文。

边界：真实 CLI 验收通过只说明“本机 Bot 生命周期与消息链路可用”，不说明
Telegram/WhatsApp/WeCom、公网模型或 PAP 真机互通可用，也不改变任何 BLOCKED
状态。

## 11. 不要做的事

- 不要用 `--no-verify`、手工改 `VERSION`、跳过计数门禁来“先发出去”。
- 不要在服务运行时 `--restore`，也不要删除 `-wal`/`-shm` 后强行启动。
- 不要在同一数据目录起第二个进程或第二个容器副本。
- 不要把 `ResourceGate`/`ToolApprovalBroker`/IM outbox 的旧 request_id 当作
  跨重启有效。
- 不要把 `status()` 的 `reachable=unknown` 写成“已连通”，也不要用注入
  transport 的自检结果解除 PAP BLOCKED；解除条件见
  [`PAP-V1.md`](./PAP-V1.md) §7。
