# Popopx Bot Studio — Phase 4（P3）工程化与交付质量报告

- 日期：2026-12-08
- 基线提交：`d0217b4`（P2 提交）；更早基线 `4b857d4`（tag `v1.1.0`）、P0 `657df91`、P1 `a34264b`
- 工作区：`main`；本阶段改动**尚未提交、未推送**。未跟踪文件 `prompt.md`、
  `1207upprompt.md`、`docs/readme-liquid-glass-draft.md` 属用户，未改动。
- 依据：`1207upprompt.md` P3-01 … P3-06
- 约束遵循：不推倒重写、不删除既有能力/数据/测试、不降低断言强度、不伪造测试结果、
  不自动推送。Docker 构建/运行在本机 **BLOCKED（未安装 Docker/podman）**，
  只做静态契约断言，不伪装成已执行。
- 环境：macOS（darwin arm64）、Python 3.11.18（`../.venv`）、无 Docker 守护进程。

**结论摘要**：P3-01…P3-06 全部落地。新增第 39 组自检 `p3_engineering`
（174 条断言）；全量门禁 **39/39 组、12920 条断言、0 失败、退出码 0**
（连续两次）。`.github/workflows/ci.yml` 与 `release.yml` 的精确计数 grep 已
**同提交重钉**为 39/12920，未放宽任何检查。本阶段实测发现并修复两个真实缺陷：
① `require_admin` 改为 async 后，`im_bridge` 五条管理路由仍按同步方式直接调用，
`if not require_admin(request)` 对协程对象恒为假——**鉴权被整体绕过**，由既有
`im_bridge` 组红测暴露并修复；② 配置掩码曾暴露 Secret 前缀与长度，改为固定
`********`。边界与未验证项逐项列在 §7。

## 0. 门禁（已执行）

```
cd studio && env -u ALL_PROXY ../.venv/bin/python -m app.main --self-test
# 第 1 次：合计 12920 条断言，39/39 组，0 条失败，用时 29.5s / 退出码 0
# 第 2 次：合计 12920 条断言，39/39 组，0 条失败，用时 29.1s / 退出码 0
（两条门禁行均被 ci.yml / release.yml 的精确 grep 命中）
```

- 新增第 39 组 `p3_engineering`（`studio/app/selftest_p3.py`，517 行、174 条断言）：
  - `p3:containers`：Dockerfile 两阶段（`AS builder` / `AS runtime`）、补丁版本
    钉死 `python:3.11.14-slim-bookworm`、无 `latest`、仅一次 `pip install --prefix`、
    `COPY --from=builder`、runtime 内 `USER popopx`、`HEALTHCHECK /healthz`、
    无 `chmod 777`、数据目录与 digest 说明；compose 仅回环发布、`cap_drop: ALL`、
    `no-new-privileges`、命名卷、fail-closed 空令牌；
  - `p3:config`：`STUDIO_BACKUP_KEEP` 缺省/负值拒绝、production 空/`changeme`/短令牌
    拒绝与强令牌放行、开发态无令牌告警、固定掩码、`.env.example` 键与真实解析、
    `/api/admin/config` 只回 `********`（无明文、无前缀/长度）；
  - `p3:health`：`/health`、`/healthz`、`/api/health` 版本一致；`/ready` 200 时
    `checks.database/schema_version/schema` 正确、无路径/令牌；schema 不一致注入
    → 503 且 `schema:"mismatch"`；CLI 缺失仍 200（可选依赖不阻断）；关闭数据库
    → 503 `database:"error"` 且不回显 `sqlite3`/异常名/路径；
  - `p3:backup`：真实 CLI 子进程 `python -m app.main --backup/--restore`：默认命名、
    `integrity ok`、schema 15、`0600`、SHA-256 长度、保留策略 20；拒绝覆盖已存在
    目标（退出码 1）；`--backup-keep 2` 只留最新两份、`*.pre-restore-*` 绝不动；
    恢复往返数据一致、生成 `pre-restore` 回滚副本；垃圾文件/未来版本/缺失文件
    三种拒绝路径；`--backup` 与 `--restore` 互斥（退出码 2）；
  - `p3:audit`：`workflow.approval` / `tool.cancel` 在白名单；操作者指纹
    `admin-sha256:<12 hex>`（25 字符、无明文）；真实工作流批准/拒绝两次运行
    落审计（`admin:approve` / `admin:deny`、target 为 run_id）；CSV 含 `detail,actor`
    列；未认证 401 与 Cookie 签发分别产生 `admin.auth_failure` /
    `admin.session_cookie_issued` 安全日志且日志内无令牌；
  - `p3:docs`：12 份文档存在与最小体量、`ENVIRONMENT.md` 覆盖 `config.py` 全部
    环境键与 `.env.example` 全部键、逐文档针脚（备份命令、安全边界、部署要点、
    鉴权要点、开发接口名）、README/README.zh-CN 文档索引链接。

- 单独运行：`--group p3_engineering` → `断言 174 条，失败 0 条`。
- 计数门禁重钉（同一提交）：

```
.github/workflows/ci.yml:49-50        grep -Fq '合计 12920 条断言，39/39 组，0 条失败'
                                      grep -Fq '自检分组 39/39 组，断言 12920 条，失败 0 条'
.github/workflows/release.yml:43-44   同上
```

## 0.1 本阶段改动清单（与 `d0217b4` 的工作区差异）

| 文件 | 性质 | 归属 |
|---|---|---|
| `Dockerfile`（重写，+36/−17 区域） | 单阶段 → 多阶段；补丁版本钉死；依赖层缓存；非 Root 数据目录 0750；digest 固定说明；`HEALTHCHECK /healthz` | P3-01 |
| `studio/app/main.py`（+138/−?） | `/health`、`/ready`；`require_admin` 改 async + 认证失败/会话签发安全日志；固定掩码；`--backup/--restore/--backup-keep` 与 JSON 输出；动作互斥；`tool.cancel` 审计 | P3-02/03/04/05 |
| `studio/app/database.py` | 审计 `actor` 列；`BACKUP_NAME_PATTERN` + `prune_backups`（keep=0 停用、跳过符号链接、绝不碰 `pre-restore`） | P3-04/05 |
| `studio/app/db_schema.py` | `SCHEMA_VERSION` 14→15；迁移 15 = `admin_audit_logs.actor` + 索引 | P3-05 |
| `studio/app/admin_audit.py` | 操作者指纹 contextvar（`actor_for_token`/`set_current_actor`/`current_actor`）；CSV 增 `actor` | P3-05 |
| `studio/app/workflow_admin.py` | 审批决策写 `workflow.approval`（approve/deny） | P3-05 |
| `studio/app/im_bridge.py` | 五条管理路由改为 `await require_admin(request)`——修复 async 化后的鉴权绕过 | P3-05（缺陷修复） |
| `studio/app/config.py` / `.env.example` | `STUDIO_BACKUP_KEEP`（≥0，默认 20）；示例文件补键、语种数改正为 21 | P3-02 |
| `studio/app/selftest*.py` | 迁移期望 14→15；Docker 基础镜像闸门改为固定补丁版本正则；治理组审计 actor 断言；注册第 39 组 | 测试 |
| `studio/app/selftest_p3.py`（新增 517 行） | 第 39 组自检（上述六节） | 全部 |
| `SECURITY.md`（新增） | 信任边界、鉴权、Secret 卫生、能力默认拒绝、三层审计与保留策略、漏洞报告 | P3-05/06 |
| `CONTRIBUTING.md`（新增） | 环境、门禁、不删/不降断言、迁移与 Facade 规则、提交与推送纪律 | P3-06 |
| `docs/DEPLOYMENT.md`（新增） | 多阶段镜像、digest 固定、compose、权限迁移、反代、探针 | P3-01/03/06 |
| `docs/ENVIRONMENT.md`（新增） | 全部环境变量（含仅安装脚本项）与失败行为 | P3-02/06 |
| `docs/API-AUTH.md`（新增） | 三种凭证、Cookie+CSRF、401/429、轮换 | P3-06 |
| `docs/BACKUP.md`（新增） | 可直接执行的备份/恢复命令、保证、保留策略、冷备包、排障 | P3-04/06 |
| `docs/TROUBLESHOOTING.md`（新增） | `--check`/`--self-test`、401/403/429、`/ready` 503、Docker、备份恢复 | P3-03/06 |
| `docs/PLUGIN-DEV.md`、`docs/WORKFLOW-DEV.md`、`docs/AGENT-TOOL-DEV.md`（新增） | 三类开发的真实接口与边界 | P3-06 |
| `README.md` / `README.zh-CN.md` | 文档索引；自检数改为实测 39/12920；补新分组行；schema v15 | P3-06 |
| `.github/workflows/ci.yml` / `release.yml` | 计数门禁重钉 39/12920 | 全部 |

## 1. P3-01 优化 Docker 构建（已执行；构建运行 BLOCKED）

- `Dockerfile` 改为两阶段：builder 只装 `studio/requirements.txt`（运行期依赖，
  精确版本），runtime 仅 `COPY --from=builder /install /usr/local`，最终镜像不含
  编译缓存、`node_modules`、测试与文档。
- 基础镜像固定到补丁版本 `python:3.11.14-slim-bookworm`（两阶段同值）；生产建议
  再固定 digest，文档给出获取命令（`docker inspect --format '{{index .RepoDigests 0}}'`），
  并明确「不要离线猜一个哈希」。
- 非 Root：`popopx` UID/GID 默认 10001，数据目录 `chown` + `chmod 0750`（无 777），
  满足命名卷首次初始化的属主拷贝语义；旧 root 卷的一次性 `chown` 命令见部署文档。
- `HEALTHCHECK` 使用 `/healthz`（兼容旧编排）；需要「依赖不可用即摘流」时改用
  `/ready`（§3）。
- Compose 未改：仍只发布 `127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`，
  `cap_drop: ALL`、`no-new-privileges`、命名卷、空令牌 fail-closed。
- **BLOCKED**：本机无 `docker`/`podman`（`command -v` 均未命中），`docker build`
  与容器启动**未执行**；只由 `p3:containers` 与 `p1_hardening` 做静态契约断言。
  镜像体积、层缓存命中、非 Root 实际写入等运行时指标**未验证**。

## 2. P3-02 环境变量与配置安全（已执行）

- `STUDIO_BACKUP_KEEP`（默认 20，`0` 停用清理，负数启动拒绝）贯通
  Settings、`--backup` 与保留策略；`.env.example` 补说明并修正「18 语种」为 21。
- `production` 拒绝空令牌、示例弱值与 <16 字符令牌（既有校验保持）；开发态无令牌
  只告警不阻断。
- Secret 回显：`_mask()` 从「前缀 + 长度」改为固定 `********`；`/api/admin/config`
  实测无明文、无省略号残留。
- 文档 `docs/ENVIRONMENT.md` 覆盖 `config.py` 读取的全部 37 个键与 `.env.example`
  全部键，逐项给出默认值、边界与失败行为；`--check` 输出被写入排障文档。
- 回归：`p3:config` 配置节断言 + 既有 `config`/`hardening` 组。

## 3. P3-03 健康检查与可观测性（已执行）

- 新增 `/health`（与 `/healthz` 同载荷）与 `/ready`：
  - 200：`{"ok":true,"ready":true,"checks":{data_dir,cli,bots,updates,database,
    schema_version,schema}}`；
  - 503：`{"ok":false,"ready":false,"error_code":503,"description":"服务未就绪：…",
    "checks":…}`；只有 `data_dir`/`database`/`schema` 失败会翻转 503，
    `cli` 缺失仅标记 `missing`（可选依赖离线降级）。
- 不泄露路径、令牌或异常名：数据库不可用例只回 `database:"error"`，
  测试以关闭连接注入并断言响应不含 `sqlite3`/`OperationalError`/路径。
- 兼容性：`/healthz`、`/health`、`/api/health` 三者版本字段一致；Docker
  `HEALTHCHECK` 沿用 `/healthz`，`/ready` 供编排摘流。
- 后台组件状态以计数呈现（`bots`、`updates`），不暴露内部队列内容。

## 4. P3-04 数据备份与恢复（已执行）

- CLI（真实可执行，`python3 -m app.main --backup` / `--restore`）：
  - 备份：SQLite 在线备份 API 取 WAL 一致快照；先写临时名，`integrity_check`
    通过后原子改名；文件 `0600`；JSON 输出 `path/bytes/sha256/integrity/
    schema_version`；目标已存在**拒绝覆盖**；`--backup-keep N` 只清理
    `backup-*.db`，`0` 停用，**绝不触碰** `*.pre-restore-*`。
  - 恢复：先校验 `integrity_check` 与 `schema_migrations`；备份版本高于程序 →
    拒绝降级；目标先复制为 `pre-restore-<时间戳>-<随机>`；原子替换后再次校验，
    失败自动回滚；清理残留 `-wal`/`-shm`；JSON 输出含 `restored_from`/`previous`。
  - 互斥：`--backup`、`--restore`、`--self-test`、`--check` 同时给多个 → 退出码 2。
- 文档 `docs/BACKUP.md` 含**可直接执行**的命令（默认/指定目标/保留份数/恢复/
  冷备包 curl），并写明「恢复前停止服务」与为何必须清 WAL。
- 证据：`p3:backup` 用真实子进程跑完备份→恢复→回滚副本→拒绝路径全链路；
  临时目录与合成 mtime 只用于保留策略断言，未触碰真实数据。

## 5. P3-05 安全审计日志（已执行）

- 操作者身份：schema v15 给 `admin_audit_logs` 加 `actor` 列；`require_admin`
  在认证成功后写入令牌指纹 `admin-sha256:<sha256 前 12 位>`（不存明文令牌），
  并由 contextvar 带入同一请求的审计写入；CSV 导出增 `actor` 列。
- 动作白名单扩至 23 项（含 `workflow.approval`、`tool.cancel`），新增：
  - 工作流审批通过/拒绝 → `workflow.approval`（detail `admin:approve|deny`）；
  - 工具循环管理取消 → `tool.cancel`；
  - 认证失败 → 安全日志 `admin.auth_failure`（IP/方法/路径/401，不含令牌）；
  - 会话 Cookie 签发（登录成功）→ `admin.session_cookie_issued`。
- 既有覆盖复核（审计 + 断言，不重写）：Bot 创建/更新/删除、插件配置
  （含 enable/disable 的 `enabled` 字段名）、执行画像、工作流增删改/取消/导入、
  令牌轮换/吊销与范围变更、Provider 增删改/绑定/切换、Agent 版本回滚、
  `capability.scope_violation`；访客门户签发/撤销/访问写
  `negotiation_audit`（stage `guest`），A2A 状态迁移与认证失败写 stage `a2a`；
  敏感工具执行与审批事件落 `tool_loop_runs`/`tool_loop_events`。
- 写入面：`admin_audit_logs` 只有 INSERT/SELECT 与导出，没有 update/delete
  代码路径；审计只记字段名与对象 id，不记参数值、聊天正文或 Secret。
- 保留策略：`SECURITY.md` 明确「无自动清理、由主人归档/导出、导出即整表 CSV/JSON」；
  DB 文件本身由宿主权限（0700/0600）与备份策略保护（root 可改库属物理边界）。
- **缺陷（本阶段发现并修复）**：`require_admin` 改 async 后，`im_bridge` 五条
  管理路由的 `if not require_admin(request)` 对协程恒为假，未认证请求返回 200。
  既有 `im_bridge` 组「未授权读配置/状态 401」两条红测暴露；改为
  `await require_admin(request)` 后复绿（197/0）。这是本阶段唯一触及鉴权语义的回归，
  已在同一工作区修复，未流入提交。

## 6. P3-06 文档（已执行）

| 文档 | 状态 | 关键内容 |
|---|---|---|
| `README.md` / `README.zh-CN.md` | 更新 | 文档索引；自检数 39/12920（实测）；新分组行；schema v15；未加入被裁定延后的玻璃控制台段落 |
| `SECURITY.md` | 新增 | 信任边界、凭证来源、CSRF、`capp_t` 默认拒绝、三层审计与保留、AGPL |
| `CONTRIBUTING.md` | 新增 | 环境与门禁、不删/不降断言、`未执行/BLOCKED` 标注、小步提交、推送纪律 |
| `docs/DEPLOYMENT.md` | 新增 | 多阶段镜像、digest、compose、卷权限迁移、反代、探针 |
| `docs/ENVIRONMENT.md` | 新增 | 全量环境变量与失败行为 |
| `docs/API-AUTH.md` | 新增 | 三种凭证、Cookie+CSRF、401/429、轮换、curl 示例 |
| `docs/BACKUP.md` | 新增 | 可直接执行的备份/恢复命令、保留、冷备包、排障 |
| `docs/TROUBLESHOOTING.md` | 新增 | 启动、鉴权、`/ready` 503、功能异常、Docker、缺陷报告 |
| `docs/PLUGIN-DEV.md` | 已存在（复核） | `StudioPlugin` 生命周期、`config_fields`、能力默认拒绝、热加载 |
| `docs/WORKFLOW-DEV.md` | 新增 | `popopx.workflow.v1` 六类节点、上限、画像白名单、全部管理路由 |
| `docs/AGENT-TOOL-DEV.md` | 新增 | `ToolSpec` 字段、内置四工具、验权交集、一次性审批、`tool-runs` 取消 |

- 文档与实现的一致性由 `p3:docs` 的针脚断言 + 环境键全覆盖断言背书；
  文档描述的接口名/常量均取自源码（`WORKFLOW_KINDS`、`ToolSpec`、路由字符串）。
- 每个数字（12920/39/174/517 行）均来自本轮实测或 `wc -l`，未沿用旧值。

## 7. 边界与未验证项（如实列出）

1. **Docker 构建与运行 BLOCKED**：本机无 Docker/podman；镜像体积、层缓存、非 Root
   实际写入、命名卷属主迁移、healthcheck 在容器内的真实行为均**未验证**。
2. `/ready` 只经 TestClient 验证；未在真实容器编排（摘流/重启）中观察。
3. 审计操作者指纹只证明「同一管理令牌 → 同一指纹」；未做多管理员区分（系统只有
   单一管理凭证，见 `SECURITY.md`）。
4. 登录成功日志覆盖会话 Cookie 签发；纯请求头鉴权成功不逐请求记安全日志
   （避免日志放大），这是设计选择。
5. 访客/A2A 审计在 `negotiation_audit` 而非 `admin_audit_logs`；两者导出通道不同。
6. 备份保留策略用合成 mtime 断言；未在真实跨版本升级/降级场景演练。
7. 未执行真实浏览器（Safari/Firefox）、真机、真 `popopx-cli`、SMP 联调；
   此边界与 P0–P2 报告一致。
8. 本阶段所有改动**未提交、未推送**；CI 未在远端重跑（重钉后的 grep 只在本地
   验证了字符串与日志行一致）。
