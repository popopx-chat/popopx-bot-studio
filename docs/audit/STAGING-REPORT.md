# 第三阶段（Phase 3）预发布验证报告

| 项目 | 值 |
| --- | --- |
| 仓库 | popopx-chat/popopx-bot-studio |
| 审计基线 | `54a9c6f`（第二轮验收通过，评级 STAGING READY） |
| 本轮交付 | `HEAD`（本报告所在本地提交；**未推送**） |
| 验证日期 | 2026-12-08 |
| 验证环境 | macOS arm64 本机；Python 3.11.18（`/tmp/secreview-upg` 干净 venv）；**无** Docker/podman/nerdctl、**无** Trivy、**无** popopx-cli、**无**真实 IM/模型凭证 |
| 全量自检 | `python3 -m app.main --self-test` → **12990 条断言 / 39 组 / 0 失败 / 30.5 s / exit 0** |

## 结论：STAGING READY（维持，不升级）

本地可验证面全绿，本轮修复了两个中高价值问题（授权后换链 TOCTOU、单实例
约束不可执行），未发现新的可利用安全缺陷。但 Docker、Trivy、真实 IM、真实
模型、远端 CI 五项因环境或授权限制为 BLOCKED/PARTIAL，不满足 PRODUCTION
READY 的证据门槛——**本地测试全部通过不作为升级依据**。

| # | 项目 | 判定 |
| --- | --- | --- |
| 1 | 当前提交 SHA | **PASS** |
| 2 | Docker 真实部署验证 | **BLOCKED** |
| 3 | Trivy 镜像扫描 | **BLOCKED** |
| 4 | 真实 IM 集成 | **BLOCKED** |
| 5 | 真实模型集成 | **BLOCKED** |
| 6 | 多进程安全边界 | **PARTIAL**（单实例模型已验证并强制） |
| 7 | 文件工具 TOCTOU 处理 | **PASS** |
| 8 | 数据库升级 / 恢复 | **PASS**（独立副本） |
| 9 | 远端 CI 状态 | **PARTIAL** |
| 10 | 未解决问题 | **PARTIAL**（均非阻断，见 §10） |

---

## 1. 当前提交 SHA — PASS

- 审计基线：`54a9c6f`（第二轮验收结论见 `SECOND-ROUND-REPORT.md`）。
- `origin/main` = `4b857d4`（v1.1.0 发行提交）；本地领先 6 个既有提交 + 本
  轮提交，共 **7 个提交未推送**。
- 本轮提交内容（仅经验证的修复与审计文档）：
  - 新增：`studio/app/safe_fs.py`、`studio/app/runtime_lock.py`、
    `docs/audit/STAGING-REPORT.md`、`docs/audit/PRODUCTION-READINESS.md`；
  - 修改：`studio/app/main.py`、`studio/app/tool_loop.py`、
    `studio/app/selftest_p1.py`、`studio/app/selftest_tooling.py`、
    `.github/workflows/ci.yml`、`.github/workflows/release.yml`、
    `README.md`、`README.zh-CN.md`、`docs/DEPLOYMENT.md`（新增 §1.7）。
- 代码保护核对：未执行 `git reset --hard` / `git clean` / `git push`；未删除
  已有测试。三个受保护用户文件的 SHA-256 与第二轮记录一致：
  - `prompt.md` = `b001f9f1…feab9`
  - `1207upprompt.md` = `35405fe7…52e5`
  - `docs/readme-liquid-glass-draft.md` = `67bb07c7…fe2b`

## 2. Docker 真实部署验证 — BLOCKED

环境探针：`command -v docker podman nerdctl` 均为空，无容器守护进程。按
brief 要求标记 **BLOCKED**，不伪造任何“部署成功”。

已完成的静态合同核对（源码逐条核对，非报告转述）：

| 要求 | 实现 | 位置 |
| --- | --- | --- |
| 多阶段构建 | builder / runtime 两阶段，`COPY --from=builder /install /usr/local` | `Dockerfile:25,38` |
| 非 root | `ARG POPOPX_UID/GID=10001`，`USER popopx` | `Dockerfile:40,41,55,68` |
| Healthcheck | `HEALTHCHECK` 30 s 请求 `/healthz`，镜像内固定 8090 | `Dockerfile:75-76` |
| 单入口 | `CMD ["python","-m","app.main","--serve"]` | `Dockerfile:78` |
| 回环发布 | `127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090` | `docker-compose.yml:62` |
| 收敛权限 | `cap_drop: ALL`、`no-new-privileges:true`、`tmpfs /tmp` | `docker-compose.yml:78-84` |
| 持久化 | 命名卷 `studio-data`；SQLite WAL 在数据目录 | `docker-compose.yml:55,95` |
| 重启策略 | `restart: unless-stopped` | `docker-compose.yml:28` |

未执行（必须在具备 Docker 的环境补做）：镜像构建与启动、healthcheck 转
healthy 实测、卷持久化与重启、容器内备份/恢复全链路、镜像 CVE 扫描。
已知待办：基础镜像 `python:3.11.14-slim-bookworm` 未固定 digest，`Dockerfile`
顶部已给出获取 RepoDigest 的方法（`Dockerfile:19` 注释）。

## 3. Trivy 镜像扫描 — BLOCKED

`trivy` 二进制不存在，且第 2 项无法产出镜像，无扫描对象。**BLOCKED**。
替代覆盖：依赖层 CVE 由 pip-audit（§7）覆盖；代码层由 Bandit/Semgrep/
Gitleaks 覆盖；但二者都不能替代镜像 OS 包扫描，此缺口保留。

## 4. 真实 IM 集成 — BLOCKED

Telegram / WhatsApp / 企业微信均无真实凭据（环境中不存在相关变量），本轮
未向任何真实平台发起出站请求；按 brief 不得使用真实数据做破坏性测试。

已有本地证据（`im_bridge` 自检组，CI 每次执行）：Webhook 签名校验（Telegram
secret token、WhatsApp `X-Hub-Signature-256` HMAC、企业微信 SHA1 + AES-CBC）、
篡改/重放拒收、无签名出站零发送、凭据 0600 与全链路掩码、入站
`<untrusted_external_im>` 边界。缺口：真实平台回调、公网反代、真实客户端
卡片与签名放行点击均未验证。

## 5. 真实模型集成 — BLOCKED

无 provider API key / 绑定，未执行任何外部模型调用。已有本地证据：多
Provider 故障转移与探测策略、Agent 版本快照/回滚、correlation 回放（对
fake provider 的集成级测试）。真实推理与限流行为未验证。

## 6. 多进程安全边界 — PARTIAL（单实例模型：已验证并强制）

**结论：当前实现只支持单进程。** 此前仅是文档声明；本轮把它变成可执行约束。

强制机制（`studio/app/runtime_lock.py`，本轮新增）：
- 对 `<数据目录>/studio-runtime.lock` 取 `flock(LOCK_EX|LOCK_NB)`；冲突时
  stderr 打印持有者 PID/用途，**退出码 75 拒绝启动**；锁文件权限 0600。
- `--serve` 与 `--restore` 持同一把锁（恢复前必须先停服务）；自检覆盖
  “服务运行期间 restore 被拒”“第二实例退出 75”。
- 平台无 `fcntl` 时显式降级：打印警告并以单实例假设继续（不静默）；部署
  层必须自行保证单实例。启动约束已写入 `docs/DEPLOYMENT.md §1.7`。

进程内一次性状态清单（均由上述锁把互斥责任交给“单实例”这一前提）：

| 组件 | 位置 | 多进程后果 |
| --- | --- | --- |
| A2A NonceCache | `a2a.py` | nonce 不共享 → 重放窗口 |
| RateLimiter | `rate_limit.py` | 限额按进程放大 |
| guest `_ClaimLedger` | `guest_portal.py:358-380` | 配额按进程放大 |
| ToolApprovalBroker / ResourceGate | 审批/资源放行 | 一次性令牌不跨进程可见 |
| 运行取消标志 | workflow run | 跨进程不生效 |

**已是数据库原子的（正面发现）**：工作流运行支持 `Idempotency-Key`（
`workflow_admin.py:51,388-406`）——确定性 `run_id = wr_<sha256(workflow_id|key)[:16]>`，
`workflow_runs` 主键冲突（`database.py:2167-2210` 将 IntegrityError 转
LedgerError）时返回既有运行。该领取是跨进程原子的，可作未来共享存储的样板。

**非原子、靠单实例锁兜底**：访客配额是 check-then-act——`_ClaimLedger.claim`
取 `max(进程账本, DB uses)` 判定后放行，而 `record_guest_use`
（`database.py:2634-2648`）只做 `uses = uses + 1`，**没有** `AND uses < max_uses`
条件与 rowcount 判定；多进程下可超发。限流计数同理。

共享存储评估（按 brief 要求显式给出）：
- Redis：拒绝——新增外部依赖与运维面，违背单二进制/零外部服务的部署目标；
- SQLite 原子领取：可行且已有先例（`workflow_runs` 主键冲突即领取）。未来
  支持多实例前，应先把访客配额改为条件 `UPDATE … WHERE uses < max_uses`
  并校验 rowcount，再谈扩容；
- **仅加进程内锁不等于支持多进程**——本轮不声称支持，只声称“单实例被强制”。

存储故障方向（不得默认放行）：审批/nonce 为内存态，进程崩溃即丢失 →
默认拒绝、需重新审批；锁获取失败 → 拒绝启动（exit 75）；工作流领取的 DB
失败 → 请求失败而非执行；访客 DB 写入失败 → `_ClaimLedger.release()`
（`guest_portal.py:373-380`）回滚已领额度。

## 7. 文件工具 TOCTOU 处理 — PASS

问题：旧实现只在授权时 `canonical_path` 解析一次，授权通过后、执行器真正
`open` 前存在“换链”窗口；且执行器还会二次解析，授权对象与打开对象可能不同。

本轮修复（`safe_fs.py` + `tool_loop.py` + `main.py`）：
- **检查与打开合并为原子 fd 操作**：POSIX 齐全时从 `/` 开始逐段
  `openat(O_NOFOLLOW|O_DIRECTORY|O_CLOEXEC)`，任一段是符号链接即
  `symlink_refused`；最终文件 `O_NOFOLLOW` 打开，只用该 fd 读写，写侧
  `fchmod 0600`，目录补建 `0700`；读侧 `fstat` 校验普通文件 + 字节上限。
- **授权/执行绑定**：`_handle_call` 在授权**之前**做唯一一次规范化，并写回
  `queue[0]`，使审批摘要、持久化队列、恢复时的摘要复核与执行器看到同一
  绝对路径；执行器不再重新解析（静态门禁：执行器块内出现 `canonical_path(`
  即失败，`_handle_call` 中缺失即失败）。
- **安全降级（不静默）**：无 `dir_fd`/`O_NOFOLLOW` 平台退化为
  lstat→open→fstat 同对象（dev/ino）校验 + 创建时 `O_EXCL`；`SAFE_WALK`
  在启动日志显式打印降级警告。降级模式无法防御“中间目录被换链”的竞态，
  文档化为安全下限。
- 测试（`p1_hardening`，本轮扩至 305 条断言）：正常读、超限拒读、最终
  符号链接拒绝、中间目录换链拒绝、写穿透符号链接拒绝且受害文件不变、
  嵌套创建 0600/0700、150 轮读写翻转竞态（`leaked == 0` 且
  `good + handled == 150`）、降级模式符号链接拒绝与身份竞态 `race_detected`、
  上述静态门禁。
- 入口普查：工具文件访问收敛在 `tool_loop` 的 read/write 执行器；Bot
  冷备/包装脚本等系统路径由服务端自生成、不来自工具参数，不在本威胁面。

残留：降级平台无中间目录竞态防护（已在启动横幅与本文档声明）。

## 8. 数据库升级 / 恢复 — PASS（独立副本）

- 当前 `SCHEMA_VERSION = 15`；迁移 13/14/15 均为加法（`ALTER TABLE` +
  索引），每版本独立 `BEGIN/COMMIT`，失败自动回滚。
- 升级测试（`_check_upgrade_path`，临时目录副本）：以 v12 结构 + 遗留 Bot
  行种子库 → `migrate([13,14,15])` 后数据完整、新列默认 `''`、`list_bots()`
  正常；重复迁移幂等（0 新应用）。
- 中断测试：子进程在事务中途 `os._exit(9)` → 返回码 9、版本仍为 12、探针
  表不存在；随后真实迁移一次通过（无半成品残留）。
- 备份/恢复（`p1_hardening`）：`backup_database` 两次快照、`restore_database`
  恢复后完整性 `ok`、恢复前快照保留、恢复到备份时刻（后续新增行不复活）、
  垃圾文件与未来版本备份被拒；`cmd_restore` 在服务持锁期间返回 1。
- 约束遵守：未触碰任何原数据库；全部使用 `tempfile` 独立副本。唯一未覆盖：
  “真实生产库副本 + 字段加密迁移”的端到端演练（单元/集成层已覆盖，见 §10）。

## 9. 远端 CI 状态 — PARTIAL

工作流盘点（本地文件，未 Push 故未触发）：

| 文件 | 覆盖 | 缺口 |
| --- | --- | --- |
| `ci.yml`（58 行） | push/PR main；Python 3.11/3.12 双矩阵跑全量自检；两条精确 grep 硬断言 39 组/12990 条；standalone group runner 冒烟 | 前端 `tsc --noEmit` + `vite build` 及“入库产物与源码一致”校验、Ruff/Bandit/pip-audit/Gitleaks、Docker build、独立迁移 job（迁移已含在自检 `p1_hardening` 组内） |
| `release.yml`（94 行） | 同一计数门禁 + 发行打包（archive/manifest/sha256sums） | 同上；Tag 触发 |

- 当前本地 `HEAD`（领先 `origin/main` 7 个提交）**从未在远端跑过**；本轮
  按 brief 不 Push。
- 历史证据：`origin/main`=`4b857d4`（v1.1.0）当时的 CI/Release 运行全绿
  （上一轮已核实，run 47452064404 / 47452085825），不代表当前提交。
- **建议推送范围**：`4b857d4..HEAD`（7 个提交：`657df91, a34264b, d0217b4,
  4351ab3, e8cc86c, 54a9c6f, <本轮提交>`）。建议只推分支、不推 Tag；
  验收步骤：
  1. 两个矩阵腿（3.11/3.12）所有 step 绿色；
  2. 确认两条 grep 门禁通过（12990/39/0）；
  3. standalone runner 冒烟两行 exit 0；
  4. 抽查本轮提交的 9 个修改文件无 CI 告警；
  5. 若后续补 CI 缺口，单独提交并在同一次推送中验证，不与本轮修复混合。

## 10. 未解决问题 — PARTIAL

| # | 问题 | 严重度 | 处置建议 |
| --- | --- | --- | --- |
| 1 | Docker 构建/运行/健康检查/卷/重启未实机验证（§2） | 中 | 在有 Docker 的环境按本文 §2 清单补跑 |
| 2 | Trivy 镜像扫描未执行（§3） | 中 | 产出镜像后 `trivy image --severity HIGH,CRITICAL` |
| 3 | 真实 IM（三平台）与真实模型 API 未联通（§4/§5） | 中 | 真实凭据环境做一次沙箱回归；不得用生产数据 |
| 4 | 多实例不受支持；访客配额/限流为进程内 check-then-act（§6） | 中（设计约束） | 已由单实例锁强制并写入部署文档；扩容前做 SQLite 条件更新改造 |
| 5 | 远端 CI 对新提交从未运行；CI 无前端/lint/安全扫描/Docker build 步骤（§9） | 中 | 推送后按 §9 验收；下一轮补 CI 步骤 |
| 6 | 基础镜像未固定 digest | 低 | 按 `Dockerfile:19` 注释拉取 RepoDigest 并替换两处 `FROM` |
| 7 | Bandit HIGH×1 = `selftest_bridge.py:614`（测试内 SHA1 夹具签名） | 信息 | 仅测试文件；生产 SHA1 均为企业微信协议必需（`im_codecs.py` 带 `# nosec B324` 与注释） |
| 8 | Semgrep 44 条结果全部分类为夹具/防护误报：25 条 SQLAlchemy raw-query 规则实为 sqlite3 参数化语句；2 条 formatted-SQL 分别为 `int()` 强转 PRAGMA 与 `^[a-z_]+$` 表名白名单；10 条文件权限为 0700 私有目录/0755 包装脚本；1 条 generic-secret 为 IM 测试夹具；1 条 ws:// 有 `LOOPBACK_HOSTS` 硬校验（`ws_protocol.py:646`）；另 1 条 boto3 规则在 `selftest.py` 超时（非致命，扫描 RC 0） | 信息 | 维持现状；如接 CI 可加规则豁免注释 |
| 9 | Ruff 3280 条均为风格类（UP006 1913 / UP045 553 / UP035 240 / B008 117 / F401 68），无 F821/E9；F811 `workflow_admin.py:436` 经核实为两个不同路由的内层函数同名（`/workflows/runs/{run_id}` 与 `/workflows/{workflow_id}/runs/{run_id}`），装饰期已各自注册，无运行时影响 | 低 | 择机批量清理，不与安全修复混合 |
| 10 | Gitleaks 9 条均为测试夹具（`opaque_invite_vectors.json`、`selftest_hardening.py`、`selftest_bridge.py`）；pip-audit 29 包 0 漏洞；`npm audit` 0；`tsc --noEmit` RC 0 | 信息 | 现状可接受 |
| 11 | 依赖固定一致性：`studio/requirements.txt` 8 个 pin 与安装环境逐一比对 0 偏差（含此前存疑的 `regex==2024.11.6`，两个 venv 实测均为 2024.11.6） | 信息 | 已验证闭合 |
