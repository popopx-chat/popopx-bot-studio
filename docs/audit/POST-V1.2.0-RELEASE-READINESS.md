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
   （tip `570e6e1`），并由 run 47983742053 完成 7/7 严格全绿复核（annotations 全 0）；
   PR #1 已转为 **Ready for Review**（未合入）。是否合入 main 并发布下一版本
   （建议 v1.3.0）仍需用户裁定。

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
  （`Unreleased` → `[1.3.0]`），Tag 必须打在 bump 提交上；③ 合入 main（草案 PR #1
  当前未合入）。CI 七个 job 的首次真实全绿已完成。
- 不建议在本分支直接发版：`VERSION` 仍为 1.2.0（按任务约束保持），且任务边界禁止
  Tag/Release/生产部署。

## 8. 正式发版前仓库治理核查清单（管理员动作）

本轮用 `gh api` 只读核查，**未修改任何仓库设置**。正式发版前，以下三项 GitHub 治理
开关与一项验证前置条件必须由仓库管理员执行/确认；第 4 项在获得 staging 凭据前
保持 **NOT CONFIGURED**，不得标为通过：

| # | 动作 | 目的 | 当前状态（2026-12-08 只读） | 判定 |
| --- | --- | --- | --- | --- |
| 1 | 启用 `main` 分支保护：**7 项必需状态检查 + ≥1 独立审查**（`enforce_admins: true`，禁 force push/删除） | 合入前强制全部 CI 门禁 + 人工审查 | `protected:false`（404 `Branch not protected`） | **未启用** |
| 2 | 创建 `v*` 标签 Ruleset：禁止更新/删除 | 服务端兜底 Tag 不可移动 | `rulesets=[]`；`tags/protection` 404 | **未配置** |
| 3 | 启用 GitHub Immutable Releases | 已发布 Release 的标签与资产不可变 | `{"enabled":false,"enforced_by_owner":false}` | **关闭** |
| 4 | 保留真实集成验证为 NOT CONFIGURED：真实 CLI 启停 / IM 回调 / 在线模型 / Staging 回滚 | 发布前不得把替身与自检组当作已验证 | 无 staging 凭据/外部授权 | **NOT CONFIGURED**（按 `STAGING_INTEGRATION_PLAN.md` 执行后才可改判） |

现状明细（只读盘点，2026-12-08）：

| 项 | 现状 | 证据（read-only GET） |
| --- | --- | --- |
| `main` 分支保护 | **未启用**（`protected:false`） | `GET /repos/popopx-chat/popopx-bot-studio/branches/main/protection` → 404 `Branch not protected` |
| 仓库规则集（rulesets） | 空数组 `[]` | `GET /repos/popopx-chat/popopx-bot-studio/rulesets` |
| `v1.*` 标签保护 | 未配置 | `GET /repos/popopx-chat/popopx-bot-studio/tags/protection` → 404 |
| Release 不可变性 | **关闭**：`{"enabled":false,"enforced_by_owner":false}` | `GET /repos/popopx-chat/popopx-bot-studio/immutable-releases` |
| 分支自动删除 | 关闭（`delete_branch_on_merge:false`） | 仓库 JSON |

含义：当前「Tag/Release 不可变」只由 `release.yml` 的离线比对**流程层**保证；GitHub
服务端没有兜底——标签仍可被封禁账号或管理员移动，Release 资产仍可被 UI 覆盖。
建议由你裁定后执行（**本轮未执行**）：

```bash
# 1) Release 不可变性（一次开关；开启后已发布 Release 的标签与资产不可移动/删除）
gh api -X PUT repos/popopx-chat/popopx-bot-studio/immutable-releases

# 2) main 分支保护：PR + 7 个 CI 检查 + 评审（contexts 与 ci.yml 的 job name 一一对应；
#    先让一次 PR run 产生这些 check，合并前也可把 required_approving_review_count 调 0）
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
  "required_pull_request_reviews": {"required_approving_review_count": 1},
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON

# 3) v* 标签保护（ruleset，GitHub 现行机制；legacy tags/protection 已弃用）
gh api -X POST repos/popopx-chat/popopx-bot-studio/rulesets --input - <<'JSON'
{
  "name": "protect-release-tags",
  "target": "tag",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
  "rules": [{"type": "deletion"}, {"type": "update"}]
}
JSON
```

注意：三条命令都需要仓库管理员权限；标签 ruleset 只约束将来对 `v*` 的更新/删除，
不改变 `v1.0.0`/`v1.1.0`/`v1.2.0` 现有对象；执行后建议用同上的 GET 复核生效状态。
