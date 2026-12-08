# POST-v1.2.0 发布就绪评估

- 仓库：`popopx-chat/popopx-bot-studio`，基线 `093ec62`（= `v1.2.0`），分支 `hardening/post-v1.2.0`
- 日期：2026-12-08
- 依据：[`POST-V1.2.0-AUDIT.md`](./POST-V1.2.0-AUDIT.md)、
  [`POST-V1.2.0-SECURITY-FIXES.md`](./POST-V1.2.0-SECURITY-FIXES.md)、
  [`POST-V1.2.0-TEST-RESULTS.md`](./POST-V1.2.0-TEST-RESULTS.md)

状态口径：**PASS**＝本机已执行且有断言/实测证据；**PARTIAL**＝部分落地或部分验证；
**BLOCKED**＝本机条件限制无法执行；**NOT EXECUTED**＝有面可测但本轮未覆盖；
**NOT CONFIGURED**＝无外部环境/凭据；**FAIL**＝本轮失败。

## 1. 任务书条目状态矩阵

| 条目 | 状态 | 证据要点 |
| --- | --- | --- |
| P1-01 两套前端迁移 Cookie 会话 | **PASS** | 令牌只在换取请求头出现一次；HttpOnly `studio_token` + `studio_csrf`；24 条前端单测；浏览器矩阵真实 Cookie 登录 |
| P1-02 同源 API 基址、忽略敌意 `popopx.apiBase` | **PASS** | 前端固定 `location.origin`；外部 Base 输入移除；单测拒绝 `https://…`/`//…`；遗留键只清除不读取 |
| P1-03 独立复验（并发/负控制） | **PASS** | 安全回归 82 条：16 线程 nonce 并发只放行一个、SSRF 缓存命中仍按本次策略重判、符号链接目标字节不变等负控制 |
| P2-01 CI 前端构建门禁 | **PASS（CI 实测）** | `npm ci`→`test`→`build`→`git diff --exit-code` 比对入库 bundle→单文件/无 sourcemap→`npm audit`；bundle 两次构建同哈希；CI run 47979287476（最终 tip `a22e5ba`）的 console job 真实执行全过（24 条测试、构建成功、无漂移） |
| P2-02 最小前端测试 + 走查脚本重写 | **PASS** | Vitest 3 文件 24 条；矩阵 1027 条断言（2 皮肤 × 21 语种 × 4 宽度，含 RTL/bidi/触摸目标）；browser-layout job 设 `NARROW_LAYOUT_REQUIRE=1`，跳过即失败（首轮曾因 `existsSync` 误判跳过，已修，见 TEST-RESULTS §8）；最终 run 47979287476 严格模式实测 1027 条全过 |
| P2-03 CI 安全扫描 | **PASS（CI 实测）** | pip-audit 0 漏洞、bandit high 0 条、gitleaks 36 提交 0 泄漏；CI run 47979287476 的 security job 真实执行全过；扫描器活性用植入假 token 验证 |
| P2-04 容器 CI + 运行验证 + 基础镜像钉 digest + Trivy | **PASS（CI 实测；本机仍 BLOCKED）** | 两段 `FROM` 已钉 manifest digest（3.11.18）并由自检逐字钉住；CI run 47979287476（最终 tip `a22e5ba`）真实执行 `docker build` + compose 加固断言 + `container-check.sh` 14 条运行断言 + Trivy；构建时 `apt-get upgrade` 并移除 pip/setuptools/wheel，Trivy 以 `ignore-unfixed: true` 只拦可修复 CVE（0 条）。本机无 docker，仍以退出码 3 报 BLOCKED |
| P2-05 发行资产不可变性 | **PASS（离线）/ NOT EXECUTED（在线分支）** | `--clobber`/`gh release edit` 移除；离线逐文件 SHA-256 + 规范化正文比对，夹具 12 条断言；「已存在 Release」分支无法在本地对真实 GitHub 演练（任务禁止创建/修改 Release） |
| P2-06 限流/单实例诚实性 | **PASS（文档）+ PARTIAL（横向扩容）** | 文档明示进程内滑动窗口与单实例锁；横向扩容不支持（设计约束）；`cmd_serve` 锁冲突 75 / 非回环 78 有实测 |
| P2-07 数据库升级演练 v12→v15 | **PASS** | 真实 SQLite 65 条断言；CI drills job 真实执行（65 + 82 + 12 条）；回滚路径写入 `docs/BACKUP.md` §6：停止 → 旧程序 → 恢复升级前 v12 冷备份 |
| P2-08 分层外部集成测试 | **BLOCKED / NOT CONFIGURED** | 无 staging 凭据、无真实 IM/模型授权；沿用替身与自检组，不冒充已验证 |
| P3 功能矩阵诚实化 | **PARTIAL** | README 双语更正「CI 不需要 Node」等失实表述；其余矩阵见 §3，未验证面逐一列出 |
| 文档与 4 份审计文件 | **PASS** | `docs/audit/POST-V1.2.0-*.md` 四份齐；README/SECURITY/API-AUTH/ENVIRONMENT/DEPLOYMENT/BACKUP/CHANGELOG 同步；最终 CI 核验（run 47979287476）已写入 TEST-RESULTS §6.1 |
| 基线约束（Tag/版本/用户文件） | **PASS** | 未动任何 Tag；`VERSION` 仍 1.2.0；三个受保护未跟踪文件 SHA-256 与字节数开工/收尾一致 |

## 2. 变更集概要（未提交前）

- 安全与功能：Cookie 会话双端迁移、同源基址、遗留键清理、经典端登出入口、i18n 156 键。
- 测试：前端 Vitest 24 条；`db_upgrade_drill.py` 65；`security_regression.py` 82；
  走查脚本重写（1027 条断言）；自检 12990 → **12996（+6）**。
- CI/发布：`console`、`security`、`container`、`browser-layout`、`drills` 门禁；
  Release 资产不可变（下载→离线比对，一致=幂等成功，差异=失败）。
- 容器：基础镜像 manifest digest 固定。
- 文档：4 份审计文件 + 7 份现有文档同步。
- 刻意不做：VERSION 不变、不 push、不建 Tag/Release、不部署。

## 3. 未验证面（不得标为通过）

| 面 | 状态 | 说明 |
| --- | --- | --- |
| Docker build / compose / 容器运行 / Trivy（本机） | 本机无 docker | CI 已真实执行并通过（最终 run 47979287476，tip `a22e5ba`）；本机脚本仍以退出码 3 报 BLOCKED |
| Python 3.12（本机） | 本机无 3.12 | CI 3.12 腿已真实执行：12996 条断言 / 39 组 / 0 失败（run 47979287476） |
| Safari / Firefox | NOT EXECUTED | 仅无头 Chrome 实测（本地与 CI 同口径 1027 条） |
| 真实 `popopx-cli` 启停、真实 IM 平台、在线模型 | NOT CONFIGURED | 无凭据/授权 |
| 生产部署、真机 | 任务边界禁止 | — |
| Release「已存在」在线分支 | NOT EXECUTED | 本地夹具覆盖同一比对逻辑；在线分支需真实 Tag 重跑场景，任务禁止 |

## 4. 残余风险与已接受项

| 项 | 处置 |
| --- | --- |
| Bandit B608 medium（SQL 拼接） | 复核接受：片段为常量/白名单键，值全参数化；high 门禁保持 |
| Bandit B324 nosec（企业微信 SHA1） | 协议固定算法 + 理由注释；仅复算回调签名 |
| Gitleaks 三条路径白名单 | 全部为公开假值/测试向量；改动需在审计记录理由 |
| `Secure` 依赖 `X-Forwarded-Proto` | 与 TLS 反代终结部署模型一致，文档写明 |
| 发行包不可逐字节复现 | `created_at` 时间戳所致；对已发布 Tag 以「差异」失败关闭，禁移 Tag |
| Trivy 只对可修复 CVE 失败关闭 | `ignore-unfixed: true`：Debian vendor 的 `will_not_fix`/`fix_deferred`/`affected` 不阻塞（镜像侧无法处置）；可修复项由构建时 `apt-get upgrade` + 移除 pip/setuptools/wheel 清零 |
| 镜像构建时 `apt-get upgrade` 引入仓库漂移 | 最终镜像内容 = 钉住基座 + 构建时刻的 bookworm-security；与「发布包不可复现」同一口径接受，CI 每次重新扫描 |
| 限流/单实例为进程内语义 | 文档明示；不支持横向扩容 |

## 5. 待用户裁定（OPEN）

1. **A-19**：玻璃控制台 UI 层浏览器覆盖是否继续投入（本轮已补单测 + 布局矩阵，
   组件级视觉/交互回归仍为零）。
2. **A-20**：玻璃语种只在挂载时读取一次（跨标签页不同步）；`.lg-mono`/`.lg-kv dd`
   无 bidi 隔离。改动需同提交重构建入库 bundle。
3. **外部集成**：若有 staging 凭据/真实平台授权，另行安排 P2-08 分层集成。
4. **推送与合入**：分支推送与 CI 首次执行已完成（草案 PR #1，未合入）；是否合入
   main 并发布下一版本（建议 v1.3.0）仍需用户裁定。

## 6. 上线与回滚（本变更集）

本变更集**不改 schema**（仍 v15），因此升级与回滚都不涉及数据迁移：

- 上线：停止服务 → 备份（`--backup`）→ 部署新版本 → 启动 → `GET /ready` 200 且
  schema 15 → 浏览器冒烟（Cookie 登录、登出、一次写操作带 CSRF）。
- 回滚：停止服务 → 部署 `v1.2.0`（`093ec62`）→ 启动；数据库无需回退。
- 若未来随版本升级 schema，回滚按 `docs/BACKUP.md` §6：停止 → 旧程序 → 恢复升级前
  冷备份（新程序拒绝降级恢复）。

## 7. 发布建议

- 本分支在本机与 CI 可执行的全部门禁为绿（自检 39/39、12996 断言、0 失败；五项演练
  全过；最终 run 47979287476 七个 job 全 success、annotations 全 0），可作为**下一版本（建议 v1.3.0，
  语义化 minor：新增 CI/安全门禁、控制台认证行为变更、发布流程不可变）的
  Release Candidate**。
- 发版前必须先完成：① 用户对 A-19/A-20 的裁定；② 版本号 bump 与 CHANGELOG 定版提交
  （`Unreleased` → `[1.3.0]`），Tag 必须打在 bump 提交上；③ 合入 main（草案 PR #1
  当前未合入）。CI 七个 job 的首次真实全绿已完成。
- 不建议在本分支直接发版：`VERSION` 仍为 1.2.0（按任务约束保持），且任务边界禁止
  Tag/Release/生产部署。
