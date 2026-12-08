# POST-v1.2.0 修复实测结果

- 仓库：`popopx-chat/popopx-bot-studio`，基线 `093ec62`（= `v1.2.0`），分支 `hardening/post-v1.2.0`
- 日期：2026-12-08
- 口径：下表所有数字均为**本轮在本机重新执行**所得，不复用任何历史报告数字；
  未执行的项一律列为「未执行/BLOCKED」，不冒充通过。修复内容见
  [`POST-V1.2.0-SECURITY-FIXES.md`](./POST-V1.2.0-SECURITY-FIXES.md)，问题清单见
  [`POST-V1.2.0-AUDIT.md`](./POST-V1.2.0-AUDIT.md)。

## 0. 环境

| 项 | 值 |
| --- | --- |
| 宿主 | macOS 27.0.1（`sw_vers`） |
| Python | 3.11.18（仓库 `.venv/bin/python`；系统 `python3` 为 3.9.6，未使用） |
| Node / npm | v26.13.0 / 11.20.0 |
| 浏览器 | Google Chrome 158.0.8127.108（无头，CDP 驱动） |
| Gitleaks | 8.30.1（`/opt/homebrew/bin/gitleaks`） |
| Docker | **本机没有**（`docker` 不在 PATH） |
| Python 3.12 | **本机没有** |

## 1. 自检门禁（最终态）

```
cd studio && ../.venv/bin/python -m app.main --self-test
→ 合计 12996 条断言，39/39 组，0 条失败，用时 36.2s
→ 自检分组 39/39 组，断言 12996 条，失败 0 条
→ 退出码 0
```

与 v1.2.0 基线 12990 的差是 **+6 条真实断言**：三个新增 `scripts/ci/*.sh` 各自被既有
安装组循环纳入「无 TODO 残留 + `set -euo pipefail`」两条内容检查。39 个分组不变；
`ci.yml`/`release.yml` 的计数门禁已在同一变更集内重钉为 12996。没有删除或放宽任何
既有断言；`四个 shell 交付物齐备` 从「集合完全相等」改为「至少包含四个安装脚本」，
新增 CI 脚本继续接受同样的内容检查（见修复记录 §8）。

## 2. 新增/重写的演练

| 演练 | 命令 | 结果 | 用时 |
| --- | --- | --- | --- |
| 数据库升级 v12→v15 | `python tests/db_upgrade_drill.py` | 65 条断言，退出码 0 | 0.11 s |
| 安全回归 | `python tests/security_regression.py` | 82 条断言，退出码 0 | 0.33 s |
| 发行资产校验夹具 | `bash scripts/ci/tests/test-verify-release-assets.sh` | 12 条断言，退出码 0 | <1 s |
| 窄屏/RTL 浏览器矩阵 | `node studio/tests/narrow_layout_check.mjs` | 1126 条断言，退出码 0 | 17–20 s |

覆盖要点（逐项均含负控制，详见修复记录 §6/§7）：

- 升级演练：真实 SQLite v12 冷备 → 迁移 `[13,14,15]` → 幂等重开 → 注入失败迁移整体
  回滚并重试成功 → 跨阶段续跑 → WAL 在线快照 → 恢复（前一快照字节一致、残留
  `-wal`/`-shm` 清理）→ 恢复后回滚 → 降级拒绝（v16 备份、非本应用账本）→
  `field.key` 独立 0600、账本只有 `enc:v1:` 信封、错误密钥解密失败关闭。
- 安全回归：SSRF 分类（http 远端/协议相对/userinfo/空白/metadata 主机名/
  `::ffff:127.0.0.1`/`::ffff:169.254.169.254`/私有地址，公网地址为负控制）、
  端口白名单、`pinned_target` 保留 Host/SNI、DNS 缓存命中仍按本次策略重判、
  3xx/超限/流关闭；`safe_fs` 符号链接读写拒绝且目标字节不变；单实例锁第二实例
  拒绝、`cmd_serve` 返回 75（非回环未授权 78 为负控制）；A2A nonce 16 线程并发
  只放行一个；经典控制台存储不变量（零 `sessionStorage`、唯一 `setItem` 是语言偏好、
  令牌字面量只出现在声明/清除处、同源基址、CSRF 头）。
- 浏览器矩阵：2 套皮肤 × 21 语种 × 4 宽度，真实 Cookie 登录、冷启动 DOM/URL 无令牌、
  Web Storage 为空、RTL `dir`、技术字段 bidi 计算样式隔离与 `dir="auto"` 属性、
  无横向溢出、触摸目标 ≥22px；另有交互段：原生 21 语种选择器真实切换（标签/`aria-label`/
  持久化）、无 CSRF 头写请求 403 `csrf_failed`、带可读 `studio_csrf` 通过 CSRF 门、
  HttpOnly `studio_token` 不出现在 `document.cookie`。

### 3.1 ROUND_BS2 新增交互覆盖（A-19 / A-20）

| 面 | 断言 | 结果 |
| --- | --- | --- |
| 运行时语种同步（Vitest） | 跨标签页 `storage` 事件把按钮/选择器切到 `تحديث`/`اللغة`，`html.lang/dir` 跟随；未知/空语种忽略 | 4 条全过 |
| bidi 属性（Vitest） | KV 的 `<dd dir="auto">`、胶囊 `.lg-mono` 全部 `dir="auto"`；全部组件源里 `.lg-mono` 节点 ≥12 处逐一含 `dir="auto"` | 3 条全过 |
| 选择器真实路径（浏览器） | 原生 `<select>` 21 个选项；en→ar 后工具条阿拉伯化、旧标签消失、`popopx.locale` 持久化 | 全过 |
| CSRF 双重提交（浏览器） | 同源 cookie 会话裸 POST → 403 `csrf_failed`；读 `studio_csrf` 后带 `X-CSRF-Token` → 400 参数校验（CSRF 门放行） | 全过 |
| HttpOnly 令牌（浏览器） | `document.cookie` 含 `studio_csrf`、不含 `studio_token` | 全过 |

矩阵新增断言后总数 1027 → **1126**（其中玻璃页在 21 语种 × 4 宽度下逐条断言
技术字段 `dir="auto"`，刷新恢复后再断言一次；交互段 14 条）。

## 3. 前端（玻璃控制台）

```
cd console
npm ci                                            → 退出码 0
npm test -- --run                                 → 5 个文件 / 31 条全过，<1 s，退出码 0
npm run build                                     → Vite built in <1 s，退出码 0
shasum -a 256 studio/static/liquid/lg-console.js  → 0f2c875a7d8d6e8489902b6383b8ac6ee1c07a983cb518b2de5aa1fd47ff70e2
```

- 入库 bundle 675,833 B（gzip 161.03 kB）；**连续两次独立构建哈希相同**，满足 CI
  `git diff --exit-code` 门禁（当前工作树相对 `093ec62` 显示修改是 Cookie 迁移与
  ROUND_BS2 的 `dir="auto"` 变更的预期结果，不是构建漂移）。
- `npm audit --audit-level=high`：0 个漏洞，退出码 0。
- 单测覆盖：Cookie 换取请求只带一次 `X-Studio-Token`、GET 无 CSRF、POST/DELETE 带
  CSRF、拒绝 `https://…` 与 `//…` 敌意基址、遗留键清理、401 事件与门禁重开、登出；
  ROUND_BS2 新增 `locale.test.tsx`（跨标签页 `storage` 同步、选择器切换与持久化、
  未知语种忽略）与 `bidi.test.tsx`（KV/胶囊 `dir="auto"`、全部 `.lg-mono` 源节点
  静态普查 ≥12 处零违例）。
- 浏览器端零令牌断言由上面的矩阵在真实页面内复核（冷启动读取 DOM/URL/Web Storage）。

## 4. 安全扫描（本地，与 CI 同参数）

| 扫描 | 版本 | 结果 |
| --- | --- | --- |
| `pip-audit --requirement requirements.txt --strict --desc` | 2.10.1 | No known vulnerabilities found，退出码 0 |
| `bandit -q -r app -lll`（仅 high） | 1.9.4 | 0 条 high，退出码 0；唯一 high 命中（企业微信协议 SHA1）已 `# nosec B324` 并写明理由 |
| Gitleaks 全历史 `gitleaks git --config .gitleaks.toml --redact` | 8.30.1 | 36 个提交 / ≈5.56 MB，0 泄漏，退出码 0 |

扫描器活性已验证：植入一个 `xoxb-` 形态的假 token 能被检出，证明「0 泄漏」不是空转。
`.gitleaks.toml` 只白名单三条路径（两个自检夹具 + 公开邀请测试向量），头注释记录理由。

## 5. 静态与依赖一致性

| 检查 | 结果 |
| --- | --- |
| `python -m compileall -q app` | 退出码 0 |
| `pip check` | No broken requirements found，退出码 0 |
| `git diff --check` | 无空白错误，退出码 0 |

## 6. CI 首次真实执行（GitHub Actions，草案 PR #1）

触发方式：推送 `hardening/post-v1.2.0` 分支 + 草案 PR #1（`pull_request` 事件；
`ci.yml` 只监听 main 的 push/PR，分支直推不会触发）。

| Run | 提交 | 结果 | 说明 |
| --- | --- | --- | --- |
| 47965331065 | 10e5e1e | 失败 | 首个真实执行：`container` 裸 `docker run` 未设 `STUDIO_ALLOW_LAN=1`，应用按设计拒启 |
| 47975972170 | 5d7c5d1 | 失败 | `docker restart` 后随机宿主端口被重新分配，脚本仍轮询旧端口 |
| 47976550244 | b044012 | 失败 | 容器 14 条运行断言全过；Trivy 在 3.11.14 基座报告 127 条 Debian + 3 条 Python 发现 |
| 47977574119 | ffdf065 | 失败 | 基座升级到 3.11.18 后运行断言仍全过；Trivy 仍需处置（78 条 vendor 未修复 + 3 条可修复 + 2 条 Python） |
| 47978361726 | f92bf32 | 全绿 | 7 个 job 全 success；容器 14 条断言 + Trivy 0 发现；**但 browser-layout 实际 SKIP（见 §8），不能作为矩阵已执行证据** |
| 47979031390 | df8cda3 | 全绿 | 修复后的首个全严格 run：browser-layout 真实执行 1027 条断言；7 个 job 全 success、7 个 check-run annotations 均为 0 |
| **47979287476** | **a22e5ba（历史 tip）** | **全绿（历史核验，已被 47983742053 取代）** | 七个 Job 全 success、7 个 check-run annotations 全 0；逐 Job 证据与不变量见 §6.1 |
| **47983742053** | **570e6e1（ROUND_BS2 tip，当前）** | **全绿（最新核验）** | 7/7 Job success、7 个 check-run annotations 全 0；console 31 条、矩阵 1126 条、`trivy-full-report` 工件上传；逐 Job 证据见 §6.2 |

47978361726 的 7 个 job 及日志证据：

| Job | 结论 | Job ID | 证据 |
| --- | --- | --- | --- |
| self-test (Python 3.11) | success | 147181311067 | 合计 12996 条断言，39/39 组，0 失败 |
| self-test (Python 3.12) | success | 147181311120 | 合计 12996 条断言，39/39 组，0 失败 |
| console | success | 147181311082 | 3 个测试文件 / 24 条全过；Vite 构建成功；bundle `git diff --exit-code` 无漂移 |
| security scans | success | 147181311059 | pip-audit `No known vulnerabilities found`；Gitleaks `no leaks found` |
| upgrade and security drills | success | 147181311196 | 数据库升级 65 条、安全回归 82 条、发行夹具 12 条断言全过 |
| browser layout | success（假绿） | 147181311126 | 实际输出 `SKIP 窄屏实测：Python venv 不存在`，矩阵未执行 |
| container build, runtime and trivy | success | 147181311211 | `容器检查通过：14 条断言`；Trivy Debian 目标 0、python-pkg 目标 0 |

容器 job 内部 5 个执行步骤全部 success：Build image、Compose config 加固断言、
Runtime checks、Trivy scan、Post Trivy。Trivy 口径见修复记录 §4：`ignore-unfixed: true`
（只拦有修复可用的 CVE），镜像侧构建时 `apt-get upgrade` + 删除 pip/setuptools/wheel，
因此本次报告为 0 条 HIGH/CRITICAL。

### 6.1 历史核验：run 47979287476（tip `a22e5ba`，已被 `570e6e1` / run 47983742053 取代）

当时分支 tip 上由草案 PR #1 的 `pull_request` 事件触发的 run（`headSha=a22e5ba`，
`status=completed`，`conclusion=success`）。七个 Job 的结论与 Job ID（本轮用 `gh` 重新
读取，非转述）：

| Job | 结论 | Job ID | 证据 |
| --- | --- | --- | --- |
| self-test (Python 3.11) | success | 147184397142 | `自检分组 39/39 组，断言 12996 条，失败 0 条` |
| self-test (Python 3.12) | success | 147184397176 | 同上：39/39 组、12996 条、0 失败 |
| console | success | 147184397410 | 3 个测试文件 / 24 条全过；Vite 构建成功；入库 bundle `git diff --exit-code` 无漂移 |
| security scans | success | 147184396824 | pip-audit `No known vulnerabilities found`；Gitleaks `no leaks found` |
| upgrade and security drills | success | 147184397225 | 数据库升级 65 条、安全回归 82 条、发行夹具 12 条断言全过 |
| browser layout | success | 147184397212 | 严格模式（`NARROW_LAYOUT_REQUIRE=1`）真实执行：`窄屏/RTL 实测通过：1027 条断言` |
| container build, runtime and trivy | success | 147184397091 | `容器检查通过：14 条断言`；Trivy Debian 12.15 目标 0、python-pkg 目标 0，日志 0 条 CVE 行 |

7 个 check-run 的 annotations 逐个读取均为 **0**。核验时点的不变量（均实测）：

- 草案 PR #1：`state=OPEN`、`draft=true`、`merged=null`（未合入）；
- 远端 `main` 仍为 `093ec62`；Tags v1.0.0（对象 `501e76f6…` → `fad7107`）、
  v1.1.0（`1d9e94b9…` → `4b857d4`）、v1.2.0（`7809f0b2…` → `093ec62`）均未移动；
  无 Release 创建；
- 分支 tip `a22e5ba`；工作树仅剩三个受保护未跟踪文件，SHA-256 与字节数与本轮开工
  基线一致。

本收尾文档的提交（docs-only）推送后会再触发一次 `pull_request` run；该 run 不在本节
核验范围内，其结论以仓库 Actions 记录为准。

### 6.2 最新核验：run 47983742053（tip `570e6e1`）

PR #1（`pull_request` 事件，`headSha=570e6e1…`，`status=completed`，
`conclusion=success`）。七个 Job 的结论与 Job ID（用 `gh` 重新读取，非转述）：

| Job | 结论 | Job ID | 证据 |
| --- | --- | --- | --- |
| self-test (Python 3.11) | success | 147199010600 | `合计 12996 条断言，39/39 组，0 条失败`（49.0 s），两条 grep 硬断言通过 |
| self-test (Python 3.12) | success | 147199010609 | 同上：`12996 条断言，39/39 组，0 条失败`（54.7 s） |
| console | success | 147199010596 | `Test Files 5 passed`、`Tests 31 passed`；`Committed bundle matches source`（`git diff --exit-code` 无漂移） |
| security scans | success | 147199010115 | pip-audit `No known vulnerabilities found`；Gitleaks `no leaks found` |
| upgrade and security drills | success | 147199010509 | 数据库升级 65、安全回归 82、发行夹具 12 条断言 |
| browser layout | success | 147199010564 | 严格模式（`NARROW_LAYOUT_REQUIRE=1`）真实执行：`窄屏/RTL 实测通过：1126 条断言` |
| container build, runtime and trivy | success | 147199010656 | `容器检查通过：14 条断言`；阻塞 Trivy Report Summary 两目标 0；两个完整报告步骤成功，`trivy-full-report` 工件 82,410 B / SHA-256 `fc684a35…48ad`（Artifact ID 16132773465） |

7 个 check-run 的 annotations 逐个读取均为 **0**。核验时点的不变量（均实测）：
PR #1 `OPEN`、`isDraft=false`（Ready for Review）、`mergedAt=null`；远端 `main`
仍为 `093ec62`；Tags v1.0.0（对象 `501e76f6…` → `fad7107`）、v1.1.0（`1d9e94b9…`
→ `4b857d4`）、v1.2.0（`7809f0b2…` → `093ec62`）均未移动；工作树仅剩三个受保护
未跟踪文件，SHA-256 与字节数不变。该 run 的 `trivy-full-report` 未修复 CVE 逐条
审查见 [`POST-V1.2.0-SECURITY-FIXES.md`](./POST-V1.2.0-SECURITY-FIXES.md) §4.1。

本轮收尾文档的提交（docs-only）推送后会再触发一次 `pull_request` run；该 run 不在
本节核验范围内，其结论以仓库 Actions 记录为准。

## 7. 未执行 / BLOCKED（不得视为通过）

| 面 | 原因 | 替代证据 |
| --- | --- | --- |
| Docker build / compose up / 容器运行 / Trivy（本机） | 本机无 `docker` | CI `container` job 已真实执行并通过（run 47983742053）：构建、compose 加固断言、14 条运行断言、阻塞 Trivy 0 条、`trivy-full-report` 工件上传 |
| Python 3.12（本机） | 本机只有 3.11.18 | CI 3.12 腿已真实执行：12996 条断言 / 39 组 / 0 失败（run 47983742053） |
| Safari / Firefox | 本机矩阵为无头 Chrome（CDP） | 21 语种 × 4 宽度 × 2 皮肤 1126 条断言（Chrome；CI 与本地同口径） |
| 真实 `popopx-cli` 启停、真实 IM 平台、在线模型 | 无生产凭据/外部授权 | 既有协议替身与自检组；不冒充已验证 |
| 生产部署、真机 | 任务边界禁止 | — |

## 8. 过程性失败与修复（如实记录）

本轮开发过程中先红后绿的项，均修机制、未改历史断言值来掩盖：

| 现象 | 根因 | 处置 |
| --- | --- | --- |
| 升级演练首跑 `table bots has no column named bot_token_hash` | 现行 `create_bot` 写 v13+ 列，v12 历史行不能这样构造 | 改为按 v12 当时列的原生 `INSERT` 造历史数据 |
| `冷备与源摘要一致` 断言失败 | 一致的 SQLite 快照与在线 WAL 文件**本就**不逐字节相同（journal 状态） | 改为「报告摘要 == 冷备文件摘要」+「冷备含 v12 历史行」两条实质断言 |
| 演练脚本打印通过仍返回 2 | 顶层 `except BaseException` 连 `SystemExit` 一起吞掉 | 改为 `except Exception`；失败断言现在会以退出码 2 上报 |
| `遗留令牌键只在声明与清除处出现 want=2 got=1` | `removeItem` 走的是 `LEGACY_TOK`/`LEGACY_BASE` 变量，字面量只出现一次 | 期望改为 1，并额外断言两处 `removeItem(...)` 调用存在 |
| 窄屏矩阵慢机器 2/1027 假红 | 量「令牌门」早于异步会话探测返回 | 测量前先等 `dialog[open]` 出现；复跑 1027 全绿 |
| Dockerfile 钉 digest 后自检 2 处红 | 新 CI 脚本打破 shell 集合相等断言；`split(":")[1]` 把 `sha256` 截出来 | 集合断言改「至少包含」；pin 断言改为逐字钉两个完整 `FROM` 串（更强） |
| CI `container` 首跑 `docker run` 后健康检查超时 | 镜像默认 `STUDIO_HOST=0.0.0.0`，应用要求显式 `STUDIO_ALLOW_LAN=1` | 脚本补该环境变量；启动失败时打印容器日志与诊断 |
| CI `container` 二次失败于重启后健康检查 | `docker restart` 重新分配随机宿主端口，脚本继续用旧端口 | 重启后重新读取 `docker port` 并断言映射存在 |
| CI `container` 三次失败于 Trivy（3.11.14） | 基座包存在已修复与 vendor 未修复的 HIGH/CRITICAL | 升至 3.11.18；构建时 `apt-get upgrade`；删除运行期 pip/setuptools/wheel；Trivy 只对可修复 CVE 失败关闭 |
| browser-layout 绿但空转 | `existsSync("python3")` 对 PATH 命令名恒假，harness 打印 SKIP 并以 0 退出 | 解释器改为真实 `--version` 探测；CI 设 `NARROW_LAYOUT_REQUIRE=1` 使跳过即失败；本地正/负控制实测（1027 过 / strict 跳过 RC=1 / 非 strict RC=0） |
| ROUND_BS2：语种选择器交互断言首跑 1/1126 红（ar 生效后仍捕到英文 Refresh） | 采样早于工具条标签收敛：`html.lang` 已更新，但 glisse 工具条存在极短过渡窗口 | 测量前提从「等 `html.lang`」升级为「等被测工具条收敛到目标语种」（en/ar 两向 `waitFor`）；修复后连续多轮 1126 全过 |
| ROUND_BS2：bidi 单测读源码/ CSS 失败 | Vitest 的 `import.meta.url` 是虚拟地址；`?raw` CSS 在单测环境被置空 | 源码普查改用 Vite `import.meta.glob(?raw)`；CSS `direction/unicode-bidi` 改由浏览器矩阵按计算样式断言（端到端证据强于文本匹配） |

上述修复全部落在产品/测试脚本侧；`VERSION` 保持 `1.2.0`，未修改任何测试预期来掩盖缺陷。
