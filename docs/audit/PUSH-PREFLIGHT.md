# 推送前审查（Push Preflight）

| 项目 | 值 |
| --- | --- |
| 仓库 / 分支 | popopx-chat/popopx-bot-studio / `main` |
| 审查基线 | `4a717a8`（第三轮交付提交） |
| 远端状态（实测） | `origin/main` = `4b857d4e49787825d1192086d163c39f34c27aba` |
| 推送范围 | `4b857d4..HEAD`，共 **8 个提交**（7 个已交付提交 + 本报告提交） |
| 审查日期 | 2026-12-08 |
| 最终结论 | **PUSH READY WITH WARNINGS** |

结论说明：提交范围无污染、无历史分叉、本地门禁全绿、无未修复的阻断性安全
问题；存在若干已具名、非阻断的限制（见 §6）。本审查**未执行 Push**。

---

## 1. Git 完整性检查

- 当前分支 `main`；审查基线 HEAD = `4a717a8a93d17055c2529d7863cac8bb97e7c40c`。
- 工作区：仅 3 个受保护用户文件未跟踪（`??`）；暂存区为空；无 stash；
  无未提交的代码修改——**通过**。
- 提交范围 `4b857d4..HEAD`：`git rev-list --count` = 7（审查时），全部线性，
  **0 个 merge commit**。
- 无“遗漏在范围之外的本轮修复”：工作区无代码差异，全部变更已在范围内。
- 提交作者/提交者均为 `popopx-chat <vidglobaldep@gmail.com>`（与既有历史一致）；
  提交未签名（`%G?` = N），与仓库既有历史一致，无签名策略要求。

### 完整提交列表（按时间顺序）

| # | SHA | 主题 | 规模 |
| --- | --- | --- | --- |
| 1 | `657df91` | fix(security): P0 加固——查询串令牌默认关闭、CSRF、凭证加密与统一鉴权边界 | 15 files, +1843/−57 |
| 2 | `a34264b` | feat(security): harden P1 surfaces (docker non-root, ReDoS, cron, SSRF, DB, tools) | 23 files, +2688/−69 |
| 3 | `d0217b4` | feat(engineering): P2 工程化加固——Facade 拆分、限流、执行可靠性与 API 契约 | 35 files, +8937/−6630 |
| 4 | `4351ab3` | feat(release): P3 工程化——多阶段镜像、探针、备份恢复、审计操作者与交付文档 | 32 files, +2062/−67 |
| 5 | `e8cc86c` | docs(report): add Phase 5 final acceptance report | 1 file, +228 |
| 6 | `54a9c6f` | fix(security): 第二轮独立验收——修复 3 个安全缺陷并升级依赖 | 18 files, +915/−46 |
| 7 | `4a717a8` | fix(security): 第三轮——TOCTOU 安全文件访问、单实例运行时锁与升级/恢复验证 | 13 files, +1086/−42 |
| 8 | 本报告提交 | docs(report): add push preflight report | 1 file（仅本文档） |

第 8 个提交 SHA 由提交后 `git rev-parse HEAD` 给出（文件无法自引用自身
SHA）；其内容仅为本文件。注：`STAGING-REPORT.md §9` 写“7 个提交”时本报告
尚未加入范围，以本表为准。

### 受保护用户文件核验

| 文件 | SHA-256 | 跟踪状态 | 进入范围内任何提交 |
| --- | --- | --- | --- |
| `prompt.md` | `b001f9f11165dff19d087ebbee2a32987f1ae88c21582e202a0da00c8b3feab9` | 未跟踪 | 否 |
| `1207upprompt.md` | `35405fe7f695736e243741e8ef492ad9d7bf1d88fc84db10bc059e0b35a152e5` | 未跟踪 | 否 |
| `docs/readme-liquid-glass-draft.md` | `67bb07c76c86a82fab711fbaa817ca236eccbd99b658f58eedaa170063f9fe2b` | 未跟踪 | 否 |

验证方式：`git log --oneline origin/main..HEAD -- <三个路径>` 为空；
`git ls-tree -r HEAD` 不含这三个路径。

## 2. 逐提交变更审查

**意外文件/密钥/凭据/临时产物/个人数据普查（全范围）**：

- 路径形状：无 `.env`（真实）/`.pem`/`.key`/`.p12`/`.db`/`.log`/`.tar/.gz/.zip`/
  `node_modules`/`__pycache__`/`.DS_Store`/secret/credential 类文件——`none`。
- 文件模式：仅 `100644`，**无** `100755`、**无** 符号链接；无二进制 blob
  （`--numstat` 无 `-` 行）。
- 大文件：仅 `studio/static/liquid/lg-console.js`（673 KB，已入库前端产物，
  P2 重建）与 `selftest.py`（约 439 KB，既有文件）超过 300 KB。
- 内容扫描（全部新增行）：无 `/Users/...` 家目录、无真实密钥形状、无私有
  密钥块；唯一命中是历史审计报告中既有的作者/提交者署名行（仓库既有公开
  身份）。
- Gitleaks 范围扫描：**4 条命中，全部为假夹具**（详见 §4 / §6-W1）。

各提交审查结论：

1. **`657df91`（P0）**：新增 hardening 自检组、凭证字段加密、查询串令牌默认
   关闭、统一鉴权。message 与 diff 相符。引入 4 条 gitleaks 命中的假夹具
   （`whsec-hardening-123456` 等，用于断言加密落盘与读回，**非真实凭据**）。
2. **`a34264b`（P1）**：Dockerfile/compose、safe_regex、cron 解析、net_guard
   SSRF、backup/restore。`requirements.txt` 仅 +`regex==2024.11.6`（精确钉）。
3. **`d0217b4`（P2）**：Facade 拆分（i18n/db/guest/im/agent），限流，工作流
   幂等键，`lg-console.js` 重建。大 diff 属结构性搬移；前端产物一致性见 §4。
4. **`4351ab3`（P3）**：部署/环境/备份文档、`/health` `/ready`、`--backup/
   --restore`、审计操作者。无敏感新增。
5. **`e8cc86c`**：仅新增 `FINAL-REPORT.md`。
6. **`54a9c6f`**：修复 A2A nonce 竞态、SSRF 缓存策略串用、审批摘要复核；
   升级 3 个依赖；新增 XXE 拒绝测试。测试计数 12920→12941。
7. **`4a717a8`**：新增 `safe_fs.py`、`runtime_lock.py`；TOCTOU/竞态/升级/
   恢复测试（12941→12990）；两份审计报告。无敏感新增。

## 3. 安全实现最终复核（只读）

| 检查点 | 结论 | 证据 |
| --- | --- | --- |
| 工具文件访问无旁路 | 通过 | `tool_loop.py:487,499` 全部经 `safe_fs`；`grep` 未见执行器裸 `open(`；其余原生读写均为内部配置/成果/备份路径（`agent_runtime.py:3298` 有工作区包含性校验） |
| 降级不静默 | 通过 | `safe_fs.SAFE_WALK` 启动横幅警告（`main.py:1765`）；`runtime_lock` 无 `fcntl` 时打印警告（`runtime_lock.py:70-75`） |
| 单实例锁覆盖入口 | 通过 | `cmd_serve`（`main.py:1755`）在 `create_app`/迁移之前持锁；`cmd_restore`（`main.py:1814`）先持锁再恢复；`--backup` 为在线快照（sqlite backup API），不持锁属**有意设计**（与运行中服务并行是文档化用法，输出文件唯一命名） |
| 锁异常不放行 | 通过 | flock 冲突（EACCES/EAGAIN）→ `RuntimeLockError` → serve 退出码 75 / restore 退出 1；其他 OSError → 同样拒绝（未捕获时进程异常退出，方向仍是失败关闭）。进程异常退出由内核释放 flock；陈旧锁文件可被下一次启动正常接管 |
| 恢复/迁移不绕过完整性 | 通过 | `restore_database`（`database.py:3495-3548`）：恢复前完整性+schema 版本校验、拒绝降级恢复、pre-restore 快照、清理 `-wal/-shm`、原子替换、失败回滚；迁移在 serve 持锁后、`create_app` 内执行 |
| NonceCache 原子消费 | 通过 | `a2a.py:172-187` 锁内查+登记 |
| SSRF 解析缓存不串策略 | 通过 | `net_guard.py:214-218` 缓存只存 IP，命中时按本次 `allow_loopback` 重校验 |
| 审批参数摘要绑定 | 通过 | `tool_loop.py:1157-1159` resume 前对持久化队列重算摘要并 `hmac.compare_digest`，不匹配→拒绝并消费令牌；`_handle_call` 授权前唯一一次规范化并写回队列 |
| 文档口径 | 通过 | `docs/DEPLOYMENT.md:95` 明确“多实例当前不受支持”；文档/工作流均使用 `--serve`，未见 `uvicorn app.main:app` 旁路指引；compose CMD 无 `--workers` |

残留注记（低风险，非阻断）：① 数据目录 0700 下，同用户/root 可删除锁文件
后启动第二实例——此二者本就可完全控制进程，超出威胁模型；② 锁文件打开未
用 `O_NOFOLLOW`，同用户可预置符号链接——同上；③ `agent_runtime` 成果摘要
读取为 resolve→read 两步（工作区内，非工具文件沙箱面），与 `safe_fs` 目标
面不同，未在本轮改造。

## 4. 本地门禁结果（最终提交树，工作区 = HEAD）

| 门禁 | 命令（要点） | RC | 结果 |
| --- | --- | --- | --- |
| 全量自检 | `python -m app.main --self-test`（代理变量清空） | 0 | **12990 断言 / 39 组 / 0 失败 / 31.8 s** |
| TS 类型检查 | `npx tsc --noEmit`（console/） | 0 | 无输出 |
| 前端生产构建 | `npx vite build --outDir /tmp/lg-build-preflight`（隔离目录，未触碰仓库） | 0 | 产物 `lg-console.js` 与入库文件 **sha256 完全相同**（`cff19382…02ad6`），并证明入库产物与源码一致 |
| pip-audit | `pip-audit -r studio/requirements.txt -f json` | 0 | 29 包，**0 漏洞** |
| Bandit | `bandit -r studio/app -f json` | 1（有发现，符合预期） | 182 条：HIGH 1 / MEDIUM 48 / LOW 133；唯一 HIGH 为测试文件 `selftest_bridge.py:614`（B324，SHA-1 夹具签名） |
| Semgrep | `semgrep --config auto studio/app`（代理清空） | 0 | 44 条：25 raw-query（sqlite3 参数化，规则误匹配）+ 2 formatted-SQL（`int()` 强转 / `^[a-z_]+$` 白名单）+ 10 文件权限（0700 私有目录/0755 包装脚本）+ 3 SHA1（企微协议/夹具）+ 2 动态 import（字面量元组）+ 1 夹具 secret + 1 `ws://`（`LOOPBACK_HOSTS` 硬校验 `ws_protocol.py:646`）；1 条 boto3 规则在 `selftest.py` 超时（非致命） |
| Gitleaks（范围） | `gitleaks detect --log-opts=origin/main..HEAD` | 1（有发现） | 4 条，全部为 `selftest_hardening.py:214/221/262/264` 的**假夹具**（加密落盘测试用） |
| Gitleaks（全库） | `gitleaks detect`（全部历史） | 1 | 12 条，全部分布在 3 个夹具/向量文件（`selftest_hardening.py` 4、`selftest_bridge.py` 3、`security/opaque_invite_vectors.json` 5 处历史条目） |
| Ruff | `ruff check studio/app` | 1（风格类） | 3280 条，全部风格类（UP006 1913 / UP045 553 / UP035 240 / B008 117 / F401 68 …）；**无 F821/E9**；F811 为两个不同路由的内层函数同名，无运行时影响 |
| npm audit | `npm audit --json`（console/） | 0 | 0 漏洞（info/low/moderate/high/critical 全 0） |

**测试未被削弱**：范围内对自检代码的删除行共 38 条——28 条为旧计数门禁、10
条为 schema 版本 12→14/15 推进；唯一行为性变更（“查询串方式通过”）被替换
为 8 条更严格断言（默认 401、不回显 token、显式开启可用、`deprecation`/
`warning` 头、`auth_source` 标注）。计数门禁单调递增：
12164 → 12318 → 12572 → 12745 → 12920 → 12941 → **12990**。

## 5. 远端推送准备

- 远端实测（`git ls-remote origin`，本次审查时）：
  - `refs/heads/main` = `4b857d4e49787825d1192086d163c39f34c27aba`（与本地
    `origin/main` 一致，**无新提交、无分叉**）；
  - `HEAD..origin/main` = 0 → 推送为 **fast-forward**，不会覆盖任何远端提交；
  - Tag：`v1.0.0` 附注对象 `501e76f6…` → 提交 `fad7107`；`v1.1.0` 附注对象
    `1d9e94b9…` → 提交 `4b857d4`；范围内**无任何 Tag**。
- 只推 `main` 分支，不含 Tag：`release.yml` 仅由 `push tags v*` 触发，本次
  推送不会触发发行流水线。

### 推送命令（需用户授权后执行）

```bash
# 推送前复核（必须与下面输出一致才推）
git rev-parse HEAD
git ls-remote origin refs/heads/main        # 应仍为 4b857d4e4978…

# 推送（普通推送；无 --force，无 Tag）
git push origin main

# 推送后立即核对
git ls-remote origin refs/heads/main        # 应等于本地 HEAD 的完整 SHA
git ls-remote --tags origin                 # 仍应只有 v1.0.0 / v1.1.0
```

### 远端 CI 验收步骤（推送后）

1. `gh run list --branch main --limit 3` 找到针对新 HEAD 的 CI run；
   `gh run watch <run-id>`。
2. 两个矩阵腿（Python 3.11 / 3.12）所有 step 成功；确认日志含
   `合计 12990 条断言，39/39 组，0 条失败` 与 grep 门禁未报错。
3. `Run full self-test and enforce counts` 与 `Smoke-test standalone group
   runners` 两步 exit 0。
4. 检查 run 无 annotations / 失败告警；如有红，**不得 force push**，按日志
   定位后用新提交修复。
5. 本次推送**不产生** Release/Tag；`release.yml` 不应被触发（确认 runs 列表
   只有 CI）。

## 6. 警告清单（非阻断，须随推送记录）

- **W1（信息）**：Gitleaks 范围内 4 条命中均为 `selftest_hardening.py` 假夹具
  （`whsec-hardening-123456` 等，明文为断言加密落盘而故意使用）；全库 12 条
  同理分布在测试夹具/不透明邀请向量文件。**无真实凭据**。
- **W2（信息）**：Bandit 唯一 HIGH 为测试文件 SHA-1（B324）；生产 SHA-1 为
  企业微信协议必需（`im_codecs.py` 带 `# nosec B324` 与注释）。
- **W3（信息）**：Semgrep 44 条全部为已分类的夹具/防护误报；1 条规则
  （boto3 hardcoded-token）在 `selftest.py` 超时，扫描整体 RC 0。
- **W4（低）**：Ruff 3280 条风格类问题（含 F401 68 处未用导入）；无正确性
  类（无 F821/E9）。
- **W5（中）**：Docker 构建/运行、Trivy 镜像扫描、真实 IM、真实模型、
  SMP CLI 实机仍未验证（环境无二进制/凭据，见 `STAGING-REPORT.md`）；
  本次推送不改变这些 BLOCKED 项。
- **W6（中）**：多实例仍**不受支持**；单实例由 flock 强制（冲突 exit 75）。
  访客配额/限流为进程内状态。扩容前置改造（SQLite 条件更新）已记录。
- **W7（低）**：基础镜像 `python:3.11.14-slim-bookworm` 未固定 digest（文件内
  有替换指引）。
- **W8（中）**：远端 CI 缺前端构建/lint/安全扫描/Docker build 步骤；本次已
  本地证明入库前端产物与源码构建**逐字节一致**（`cff19382…`），但 CI 不会
  持续校验该一致性。
- **W9（信息）**：7 个提交未签名（与既有历史一致）。

## 7. 禁止事项确认

- 未执行 `git push`；未创建/删除任何 Tag；未执行 reset/rebase/force；
- 未修改任何用户文件，三个受保护文件 SHA-256 与基线一致且未入库；
- 未重写提交历史（本报告为新增文档提交）。
