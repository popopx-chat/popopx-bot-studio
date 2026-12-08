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
| P1-01 两套前端迁移 Cookie 会话 | **PASS** | 令牌只在换取请求头出现一次；HttpOnly `studio_token` + `studio_csrf`；前端单测 31 条（含迁移/CSRF/语种同步）；浏览器矩阵真实 Cookie 登录 |
| P1-02 同源 API 基址、忽略敌意 `popopx.apiBase` | **PASS** | 前端固定 `location.origin`；外部 Base 输入移除；单测拒绝 `https://…`/`//…`；遗留键只清除不读取 |
| P1-03 独立复验（并发/负控制） | **PASS** | 安全回归 82 条：16 线程 nonce 并发只放行一个、SSRF 缓存命中仍按本次策略重判、符号链接目标字节不变等负控制 |
| P2-01 CI 前端构建门禁 | **PASS（CI 实测）** | `npm ci`→`test`→`build`→`git diff --exit-code` 比对入库 bundle→单文件/无 sourcemap→`npm audit`；本地 5 个测试文件 / 31 条全过，重建 bundle 675,833 B / SHA-256 `0f2c875a…f70e2`，连续两次构建同哈希；最新 CI 真实全绿为 run 47983742053（tip `570e6e1`：31 条测试全过、`Committed bundle matches source` 零漂移） |
| P2-02 最小前端测试 + 走查脚本重写 | **PASS** | Vitest 5 文件 **31 条**（新增 `locale.test.tsx` 运行时语种同步 4 条、`bidi.test.tsx` 的 dir/CSS 普查 3 条）；矩阵 **1126 条断言**（2 皮肤 × 21 语种 × 4 宽度，新增原生选择器切换、CSRF 403/400、HttpOnly 令牌不可见、逐样本 `dir="auto"`），本地连续多轮全过；browser-layout job 设 `NARROW_LAYOUT_REQUIRE=1`，跳过即失败（run 47983742053 严格模式实测 1126 条全过） |
| P2-03 CI 安全扫描 | **PASS（CI 实测）** | pip-audit 0 漏洞、bandit high 0 条、gitleaks 全历史 0 泄漏；CI run 47983742053 的 security job 真实执行全过；扫描器活性用植入假 token 验证 |
| P2-04 容器 CI + 运行验证 + 基础镜像钉 digest + Trivy | **PASS（CI 实测；本机仍 BLOCKED）** | 两段 `FROM` 已钉 manifest digest（3.11.18）并由自检逐字钉住；CI run 47983742053（tip `570e6e1`）真实执行 `docker build` + compose 加固断言 + `container-check.sh` 14 条运行断言 + 阻塞 Trivy（0 条）并上传 `trivy-full-report` 工件；构建时 `apt-get upgrade` 并移除 pip/setuptools/wheel，Trivy 以 `ignore-unfixed: true` 只拦可修复 CVE。本机无 docker，仍以退出码 3 报 BLOCKED |
| P2-05 发行资产不可变性 | **PASS（离线）/ NOT EXECUTED（在线分支）** | `--clobber`/`gh release edit` 移除；离线逐文件 SHA-256 + 规范化正文比对，夹具 12 条断言；「已存在 Release」分支无法在本地对真实 GitHub 演练（任务禁止创建/修改 Release） |
| P2-06 限流/单实例诚实性 | **PASS（文档）+ PARTIAL（横向扩容）** | 文档明示进程内滑动窗口与单实例锁；横向扩容不支持（设计约束）；`cmd_serve` 锁冲突 75 / 非回环 78 有实测 |
| P2-07 数据库升级演练 v12→v15 | **PASS** | 真实 SQLite 65 条断言；CI drills job 真实执行（65 + 82 + 12 条）；回滚路径写入 `docs/BACKUP.md` §6：停止 → 旧程序 → 恢复升级前 v12 冷备份 |
| P2-08 分层外部集成测试 | **BLOCKED / NOT CONFIGURED** | 无 staging 凭据、无真实 IM/模型授权；沿用替身与自检组，不冒充已验证 |
| P3 功能矩阵诚实化 | **PARTIAL** | README 双语更正「CI 不需要 Node」等失实表述；其余矩阵见 §3，未验证面逐一列出 |
| 文档与 4 份审计文件 | **PASS** | `docs/audit/POST-V1.2.0-*.md` 四份齐；README/SECURITY/API-AUTH/ENVIRONMENT/DEPLOYMENT/BACKUP/CHANGELOG 同步；最新 CI 核验（run 47983742053，tip `570e6e1`）写入 TEST-RESULTS §6.2；`trivy-full-report` 未修复 CVE 逐条审查见 SECURITY-FIXES §4.1 |
| 基线约束（Tag/版本/用户文件） | **PASS** | 未动任何 Tag；`VERSION` 仍 1.2.0；三个受保护未跟踪文件 SHA-256 与字节数开工/收尾一致 |

## 2. 变更集概要（未提交前）

- 安全与功能：Cookie 会话双端迁移、同源基址、遗留键清理、经典端登出入口、i18n 156 键；
  ROUND_BS2：玻璃语种运行时同步回归（跨标签页 `storage` 事件 + 选择器路径）、
  全部 `.lg-mono`/`.lg-kv dd` 补 `dir="auto"` 并重构建入库 bundle。
- 测试：前端 Vitest **31 条**（5 文件）；`db_upgrade_drill.py` 65；`security_regression.py` 82；
  走查脚本重写并新增交互断言（**1126 条**）；自检 12990 → **12996（+6）**（39 组不变）。
- CI/发布：`console`、`security`、`container`、`browser-layout`、`drills` 门禁；
  Trivy 阻塞门禁（`ignore-unfixed: true`）不变，另增非阻塞完整报告（JSON + 表格，
  `ignore-unfixed: false`）上传为 `trivy-full-report` 工件；
  Release 资产不可变（下载→离线比对，一致=幂等成功，差异=失败）。
- 文档：4 份审计文件 + 新增 `STAGING_INTEGRATION_PLAN.md` + 7 份现有文档同步
  （含 `DEPLOYMENT.md` §5 反代 `X-Forwarded-Proto` 清洗要求）。
- 刻意不做：VERSION 不变、不 push、不建 Tag/Release、不部署。

## 3. 未验证面（不得标为通过）

| 面 | 状态 | 说明 |
| --- | --- | --- |
| Docker build / compose / 容器运行 / Trivy（本机） | 本机无 docker | CI 已真实执行并通过（最新 run 47983742053，tip `570e6e1`）；本机脚本仍以退出码 3 报 BLOCKED |
| Python 3.12（本机） | 本机无 3.12 | CI 3.12 腿已真实执行：12996 条断言 / 39 组 / 0 失败（run 47983742053） |
| Safari / Firefox | NOT EXECUTED | 仅无头 Chrome 实测（本地 1126 条；CI 已复核 1126 条，run 47983742053） |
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
| Trivy 只对可修复 CVE 失败关闭 | `ignore-unfixed: true`：Debian vendor 的 `will_not_fix`/`fix_deferred`/`affected` 不阻塞（镜像侧无法处置）；可修复项由构建时 `apt-get upgrade` + 移除 pip/setuptools/wheel 清零。未修复项已逐条审查：80 行 / 27 唯一 CVE、0 条带修复版本（SECURITY-FIXES §4.1） |
| 镜像构建时 `apt-get upgrade` 引入仓库漂移 | 最终镜像内容 = 钉住基座 + 构建时刻的 bookworm-security；与「发布包不可复现」同一口径接受，CI 每次重新扫描 |
| 限流/单实例为进程内语义 | 文档明示；不支持横向扩容 |

## 5. A-19 / A-20 关闭与剩余待裁定（OPEN）

1. **A-19 — CLOSED（2026-12-08）**：玻璃控制台交互层已有 Vitest（31 条，含语种运行时
   同步与 `dir="auto"` 普查）与真实浏览器交互断言（原生 21 语种选择器切换、CSRF 双重
   提交 403/400、HttpOnly 令牌不可见），矩阵扩至 1126 条；组件级视觉像素回归仍不做。
   证据见 `POST-V1.2.0-AUDIT.md` 与 `POST-V1.2.0-TEST-RESULTS.md`。
2. **A-20 — CLOSED（2026-12-08）**：跨标签页语种同步（`storage` 事件）与选择器路径
   均为绿色回归；全部 `.lg-mono` 源节点（15 处）与 `.lg-kv dd` 携带 `dir="auto"`，
   CSS `direction: ltr; unicode-bidi: isolate` 由矩阵按计算样式逐样本断言。入库 bundle
   同提交重构建：675,833 B / SHA-256
   `0f2c875a7d8d6e8489902b6383b8ac6ee1c07a983cb518b2de5aa1fd47ff70e2`。
3. **外部集成**：若有 staging 凭据/真实平台授权，按
   [`STAGING_INTEGRATION_PLAN.md`](./STAGING_INTEGRATION_PLAN.md) 另行安排 P2-08 分层集成。
4. **推送与合入**：ROUND_BS2 变更已推送至 `origin hardening/post-v1.2.0`
   （tip `570e6e1`；文档收尾 `d86d15d`，run 48019739289 复核 7/7 全绿、annotations 全 0）；
   PR #1 已转为 **Ready for Review**。2026-12-08 用户裁定「分步零旁路」：PR #1 以
   普通 merge（无管理员旁路）合入 main，三项服务端治理同步开启（§8）；是否发布下一
   版本（建议 v1.3.0）仍需用户裁定。

## 6. 上线与回滚（本变更集）

本变更集**不改 schema**（仍 v15），因此升级与回滚都不涉及数据迁移：

- 上线：停止服务 → 备份（`--backup`）→ 部署新版本 → 启动 → `GET /ready` 200 且
  schema 15 → 浏览器冒烟（Cookie 登录、登出、一次写操作带 CSRF）。
- 回滚：停止服务 → 部署 `v1.2.0`（`093ec62`）→ 启动；数据库无需回退。
- 若未来随版本升级 schema，回滚按 `docs/BACKUP.md` §6：停止 → 旧程序 → 恢复升级前
  冷备份（新程序拒绝降级恢复）。

## 7. 发布建议

- 本分支在本机与 CI 可执行的全部门禁为绿（自检 39/39、12996 断言、0 失败；前端 31 条
  单测；矩阵 1126 条断言；五项演练全过；最新 CI run 47983742053 七个 job 全
  success、annotations 全 0），可作为**下一版本（建议 v1.3.0，语义化 minor：新增
  CI/安全门禁、控制台认证行为变更、发布流程不可变）的 Release Candidate**。
- 发版前必须先完成：① 用户对 A-19/A-20 的裁定；② 版本号 bump 与 CHANGELOG 定版提交
  （`Unreleased` → `[1.3.0]`），Tag 必须打在 bump 提交上；③ 合入 main（PR #1 于
  2026-12-08 按「分步零旁路」以普通 merge 合入，服务端治理见 §8）。CI 七个 job 的
  首次真实全绿已完成。
- 不建议在本分支直接发版：`VERSION` 仍为 1.2.0（按任务约束保持），且任务边界禁止
  Tag/Release/生产部署。

## 8. 正式发版前仓库治理核查清单（管理员动作）

**2026-12-08 执行状态**：按用户裁定「分步零旁路」，下表三项服务端治理已由仓库管理员
执行并 GET 复核生效；执行前的只读基线（三项全部未启用）保留在 §8.1 供对照。第 4 项
在获得 staging 凭据前保持 **NOT CONFIGURED**，不得标为通过。

| # | 动作 | 目的 | 当前状态（2026-12-08 执行后实测） | 判定 |
| --- | --- | --- | --- | --- |
| 1 | 启用 `main` 分支保护：**7 项必需状态检查 + PR 审核**（`enforce_admins: true`，禁 force push/删除） | 合入前强制全部 CI 门禁 + 人工审查 | `strict:true`；7 个 contexts 与 `ci.yml` job 一一对应；`enforce_admins:true`；`required_approving_review_count`：合入 PR #1 期间 **0**，合入后立即升 **1**；`allow_force_pushes:false`；`allow_deletions:false` | **已启用** |
| 2 | 创建 `v*` 标签 Ruleset：禁止更新/删除 | 服务端兜底 Tag 不可移动 | id `29022032`，`protect-release-tags`，`target: tag`，`enforcement: active`，rules `deletion` + `update`，include `refs/tags/v*` | **已配置** |
| 3 | 启用 GitHub Immutable Releases | 已发布 Release 的标签与资产不可变 | `{"enabled":true,"enforced_by_owner":false}` | **已开启** |
| 4 | 保留真实集成验证为 NOT CONFIGURED：真实 CLI 启停 / IM 回调 / 在线模型 / Staging 回滚 | 发布前不得把替身与自检组当作已验证 | 无 staging 凭据/外部授权 | **NOT CONFIGURED**（按 `STAGING_INTEGRATION_PLAN.md` 执行后才可改判） |

现状明细（2026-12-08 执行后 GET 实测）：

| 项 | 实测值 | 证据（read-only GET） |
| --- | --- | --- |
| `main` 分支保护 | **已启用**：`strict:true`；7 contexts（self-test 3.11/3.12、console、security scans、drills、browser layout、container）；`enforce_admins:true`；review 数 0（合入期间）→ 1（合入后）；禁 force push/删除 | `GET /repos/popopx-chat/popopx-bot-studio/branches/main/protection` |
| 仓库规则集（rulesets） | `protect-release-tags`（id 29022032）：tag、active、deletion+update、`refs/tags/v*` | `GET /repos/popopx-chat/popopx-bot-studio/rulesets` |
| Release 不可变性 | **已开启**：`{"enabled":true,"enforced_by_owner":false}` | `GET /repos/popopx-chat/popopx-bot-studio/immutable-releases` |
| 分支自动删除 | 关闭（`delete_branch_on_merge:false`）；`hardening/post-v1.2.0` 于合入后由本机删除（远端+本地） | 仓库 JSON + 本轮收尾记录 |

含义：现在「Tag/Release 不可变」由 **流程层**（`release.yml` 离线比对）与 **服务端**
（Immutable Releases + `v*` ruleset）双层兜底；`main` 由 `enforce_admins` + 7 项必需
检查保护，**管理员同样不可绕过**，唯一入口是 PR 且 7 项检查全绿。

执行命令（2026-12-08 已执行，留作复核记录）：

```bash
# A-1 合入前：review=0，保证所有者可正常合并 PR #1（合入后立即执行 A-2）
gh api -X PUT repos/popopx-chat/popopx-bot-studio/branches/main/protection \
  --input - <<'JSON'
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "self-test (Python 3.11)",
      "self-test (Python 3.12)",
      "console (unit tests, bundle reproducibility, npm audit)",
      "security scans (pip-audit, bandit, gitleaks)",
      "upgrade and security drills",
      "browser layout (320/375/768/1440, 21 locales, RTL)",
      "container build, runtime and trivy"
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {"required_approving_review_count": 0},
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON

# A-2 合入后升配：同一请求体，required_approving_review_count 改为 1

# B v* 标签保护（ruleset，GitHub 现行机制；legacy tags/protection 已弃用）
gh api -X POST repos/popopx-chat/popopx-bot-studio/rulesets --input - <<'JSON'
{
  "name": "protect-release-tags",
  "target": "tag",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
  "rules": [{"type": "deletion"}, {"type": "update"}]
}
JSON

# C Release 不可变性
gh api -X PUT repos/popopx-chat/popopx-bot-studio/immutable-releases
```

注意：以上命令均需仓库管理员权限（本轮已由所有者账号执行）；标签 ruleset 只约束
`refs/tags/v*` 的更新/删除，**不改变** `v1.0.0`/`v1.1.0`/`v1.2.0` 现有对象；Immutable
Releases 开启后已发布 Release 的标签与资产不可移动/删除。

### 8.1 执行记录与顺序说明（2026-12-08）

- **顺序**：A-1（review=0）→ B → C → 提交本文档并等待 PR #1 新 head 7 项 CI 全绿 →
  普通 merge 合入 main（`gh pr merge 1 --merge`，**无 `--admin` 旁路**）→ 同步本地
  main → 删除远端与本地 `hardening/post-v1.2.0` → A-2（review=1）→ 三项 GET 终验。
- **为何 B/C 在合入前开启**：本节要求记录三项治理的「已配置实测值」，而合入后分支
  即删、review 升 1 且仓库无第二协作者，之后将不存在任何可合入的文档入口；故 B/C 在
  本文档提交前先行开启（仅顺序前移，均为用户授权动作，不回退任何门禁，不影响普通
  merge 路径）。A 的 review 升配严格在合入后执行。
- **合入前基线（只读）**：`main` 保护 404 `Branch not protected`；`rulesets=[]`；
  `tags/protection` 404；`immutable-releases`
  `{"enabled":false,"enforced_by_owner":false}`；协作者仅 `popopx-chat`（所有者，
  `permissions.admin=true`）；PR #1 的 7 个 check-run 名称与上述 contexts 逐字一致。
- **执行后实测**：A-1 PUT rc 0，GET 复核 strict / 7 contexts / `enforce_admins` /
  review 0 / 禁 force push 与删除全部符合；B POST rc 0（id 29022032），GET 复核生效；
  C PUT rc 0，GET 复核 `enabled:true`。A-2 于合入完成后立即执行并同样 GET 复核。
- **约束遵守**：治理开启轮未新增/修改协作者权限；未触碰 `v1.0.0`/`v1.1.0`/`v1.2.0`
  Tag 对象（ruleset 只约束未来更新/删除）；未创建任何新 Tag/Release；三个受保护未跟踪
  文件的 SHA-256 与开工时一致。
- **协作者与审批流（2026-12-08，实测闭环）**：仓库新增协作者 `rwadep`（角色 `write`，
  邀请已接受；`GET /collaborators?affiliation=all` 实测），恢复「非作者批准」的合入
  路径。审批流以 PR #2（`docs/collaborator-approval-flow`，tip `762bf30`）端到端
  实测：`rwadep` 于 2026-12-08T13:51:36Z 提交 `APPROVED`（`reviewDecision:
  APPROVED`），7 项必需检查全绿（run `48074561313`）后由 **`rwadep` 本人**以普通
  merge 合入（`merged_by: rwadep`，13:53:47Z，合并提交
  `4c0a53fde27fed62c829f0fbe7d49de1cb424ade`；无 `--admin` 旁路）；main 推送 run
  `48075153748` 复核 7/7、annotations 0。测试分支已删除（远端+本地），本地 main
  同步至 `4c0a53fd`。
