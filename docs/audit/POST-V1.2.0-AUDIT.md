# POST-v1.2.0 只读审计报告

- 审计对象：`popopx-chat/popopx-bot-studio`，基线提交 `093ec62`（= `v1.2.0` 标签指向的提交）
- 审计分支：`hardening/post-v1.2.0`（从 `origin/main` = `093ec62` 建立）
- 审计日期：2026-12-08
- 方法：先只读审计形成本清单，再按优先级逐项修复；本文保留修复前的证据出处
  （以 `git show 093ec62:<path>` 可复核），修复结果见
  [`POST-V1.2.0-SECURITY-FIXES.md`](./POST-V1.2.0-SECURITY-FIXES.md)，
  实测数字见 [`POST-V1.2.0-TEST-RESULTS.md`](./POST-V1.2.0-TEST-RESULTS.md)。

状态口径：**FIXED**＝本次已修复并有断言/实测证据；**PARTIAL**＝部分落地或部分验证；
**BLOCKED**＝受本机条件限制未能执行；**未执行**＝有面可测但本轮未覆盖；
**ACCEPTED**＝复核后接受的风险；**OPEN**＝仍待裁定。

## 0. 受保护用户文件基线

三个阶段（开工、每次写盘批次后、收尾）都核对，SHA-256 与字节数完全一致，未改动：

| 文件 | 字节 | SHA-256 |
| --- | --- | --- |
| `prompt.md` | 7152 | `b001f9f11165dff19d087ebbee2a32987f1ae88c21582e202a0da00c8b3feab9` |
| `1207upprompt.md` | 32023 | `35405fe7f695736e243741e8ef492ad9d7bf1d88fc84db10bc059e0b35a152e5` |
| `docs/readme-liquid-glass-draft.md` | 20311 | `67bb07c76c86a82fab711fbaa817ca236eccbd99b658f58eedaa170063f9fe2b` |

三个文件保持未跟踪（`git status` 中为 `??`），未纳入任何提交或发行包；
`release_packaging` 自检组继续断言 `prompt.md` 不进归档。

## 1. 发现问题与处置

### P1（高）

| ID | 发现 | 证据（093ec62） | 处置 |
| --- | --- | --- | --- |
| A-01 | 两套控制台把管理令牌写入 `localStorage`，并以请求头逐请求发送 | `studio/static/index.html:887,1155,1158`；`console/src/api.ts:19-24` | **FIXED**：改为 `POST /api/admin/session/cookie` 换取 HttpOnly Cookie；令牌不落 Web Storage/URL/DOM；历史键启动即清除 |
| A-02 | 前端 API 基址可被 `localStorage.popopx.apiBase` 覆盖，会话/令牌可被带到任意 Origin | `studio/static/index.html:1046-1049`；`console/src/api.ts:13-17` | **FIXED**：两套控制台 API 基址固定同源 `location.origin`；外部 Base 输入被移除；`popopx.apiBase` 只清除不读取 |
| A-03 | 后端已具备 Cookie 会话与 CSRF，但前端从未使用（缺客户端迁移与测试） | `main.py:864,892` 有端点；前端仍走 localStorage | **FIXED**：玻璃 + 经典双端迁移；新增 24 条前端单测；经典端补真实「退出登录」按钮 |

### P2（中）

| ID | 发现 | 证据 | 处置 |
| --- | --- | --- | --- |
| A-04 | 玻璃控制台零单元测试；CI 无前端构建/一致性门禁 | 旧 `ci.yml` 只有 self-test job；`console/` 无测试 | **FIXED**：Vitest 24 条；CI `console` job 依次 `npm ci`、`npm test`、`npm run build`、`git diff --exit-code` 比对入库 bundle、单文件/无 sourcemap、`npm audit` |
| A-05 | CI 无安全扫描（依赖漏洞/静态分析/密钥泄漏） | 旧 `ci.yml` 无 security job | **FIXED**：`pip-audit --strict`、Bandit high、Gitleaks 8.30.1 全历史（二进制校验和固定） |
| A-06 | 无 Docker 构建/运行/Trivy CI；基础镜像未钉 digest | 旧 `Dockerfile` 两个 `FROM` 只有标签 | **PARTIAL**：CI `container` job + `scripts/ci/container-check.sh` + Trivy 已就位，`FROM` 已钉 manifest digest；本机无 Docker，见 §2 |
| A-07 | 已存在的 Release 会被 `--clobber` 上传覆盖、`gh release edit` 改正文，已发布资产可被静默改写 | 旧 `release.yml:109-110` | **FIXED**：改为离线逐文件 SHA-256 + 规范化正文比对；一致＝幂等成功，差异＝失败并列出差异；无 clobber/edit |
| A-08 | 无数据库升级演练；回滚方式（停 → 旧程序 → 恢复 v12 冷备）未成文 | 无对应脚本/文档 | **FIXED**：`studio/tests/db_upgrade_drill.py`（65 断言）+ `docs/BACKUP.md` §6 |
| A-09 | 无独立的安全回归演练（SSRF 分类、符号链接、单实例锁、nonce 并发、前端存储不变量） | 无对应脚本 | **FIXED**：`studio/tests/security_regression.py`（82 断言），CI `drills` job 执行 |
| A-10 | 窄屏/RTL 走查在冷启动时量「令牌门」早于会话探测返回，慢机器上假红 | `narrow_layout_check.mjs` 只等 `__LG_MOUNTED__` | **FIXED**：改为先等 `dialog[open]` 出现再测量 |
| A-11 | 限流/单实例约束是进程内语义，文档未在部署面强调 | `runtime_lock.py` 已有锁；文档分散 | **PARTIAL**：`SECURITY.md`/`API-AUTH.md` 明示「进程内滑动窗口」；单实例说明在 `DEPLOYMENT.md` §1.7；横向扩容仍不支持（设计约束） |

### P3（低/文档）

| ID | 发现 | 处置 |
| --- | --- | --- |
| A-12 | README 称「CI 不需要 Node」，与新增的前端构建门禁矛盾 | **FIXED**：双语 README 改为「运行不需要 Node；CI 会重建并逐字节比对」 |
| A-13 | i18n 目录扩到 156 键后，英文基准词条数仍钉 154；经典控制台缺 `action_logout` 元素 | **FIXED**：基线改为 156；经典端新增真实登出按钮（非标记 hack） |
| A-14 | Docker/Trivy/容器运行、真实 IM、在线模型、Safari/Firefox、真 CLI 启停在本机不可验证 | **BLOCKED / 未执行**，见 §2 与 `POST-V1.2.0-TEST-RESULTS.md` |

### 复核后接受（ACCEPTED）

| ID | 事项 | 结论 |
| --- | --- | --- |
| A-15 | Bandit B608（medium）SQL 字符串拼接 | 拼接片段均为代码常量/路由白名单键，值一律 `?` 绑定；维持 high 级别门禁，medium 不阻断但已人工抽样复核 |
| A-16 | Bandit B324（high）企业微信协议 SHA1 | 协议固定 SHA1，只用于复算回调签名；`# nosec B324` + 理由注释，扫描仍以 high 为门禁 |
| A-17 | Gitleaks 三条路径白名单 | `selftest_hardening.py` / `selftest_bridge.py` / `opaque_invite_vectors.json` 全部为公开假值与测试向量；白名单改动需在审计报告记录原因（见 `.gitleaks.toml` 头注释） |
| A-18 | `_cookie_secure` 信任反代 `X-Forwarded-Proto` | 与「TLS 由反代终结」的部署模型一致；直连回环时 Cookie 不带 Secure（HTTP 才可用），文档已写明前提 |

### 已关闭（2026-12-08，ROUND_BS2）

| ID | 原事项 | 关闭证据 |
| --- | --- | --- |
| A-19 | 玻璃控制台 UI 层浏览器覆盖为零（契约层由 `p2:api-contract` 覆盖） | **CLOSED**：Vitest 从 24 条扩到 **31 条**（`locale.test.tsx` 4 条运行时语种同步；`bidi.test.tsx` 3 条 `dir="auto"`/CSS 普查）；`studio/tests/narrow_layout_check.mjs` 新增交互断言：原生 21 语种选择器真实切换（en→ar 标签、`aria-label`、持久化）、无 CSRF 头写请求 403 `csrf_failed`、带可读 `studio_csrf` 通过 CSRF 门、HttpOnly `studio_token` 不可见。矩阵从 1027 增至 **1126 条断言**。组件级视觉像素回归仍不做（本轮只覆盖交互与布局） |
| A-20 | 玻璃语种只在挂载时读取一次；`.lg-mono`/`.lg-kv dd` 无 bidi 隔离 | **CLOSED**：跨标签页 `storage` 事件同步与 CSS `direction: ltr; unicode-bidi: isolate` 已在 `8550b68` 落地；本轮补齐全部 15 个 `.lg-mono` 源节点与 `.lg-kv dd` 的 `dir="auto"`（Vitest 源码普查锁回归，运行时由矩阵逐语种断言），并同提交重构建入库 bundle：675,833 B / SHA-256 `0f2c875a7d8d6e8489902b6383b8ac6ee1c07a983cb518b2de5aa1fd47ff70e2` |

## 2. 本机不可验证面（BLOCKED）

| 面 | 原因 | 已提供的替代证据 |
| --- | --- | --- |
| Docker build / compose up / 容器运行 / Trivy | 本机无 `docker` 二进制 | `container-check.sh` 以退出码 3 报 BLOCKED；CI `container` job 为首次真实执行点 |
| Python 3.12 腿 | 本机只有 3.11.18 | CI 矩阵跑 3.11/3.12；代码保持 3.11 兼容语法 |
| 真实 `popopx-cli` 启停 / 真实 IM 平台 / 在线模型 | 无生产凭据、无外部授权 | 既有协议替身与自检组；本报告不冒充已验证 |
| Safari / Firefox | 本机矩阵用无头 Chrome（CDP） | 21 语种 × 4 宽度 × 2 套皮肤 1126 条断言 |

## 3. 结论

v1.2.0 的发布面本身没有发现需要立刻撤回的缺陷；P1 级问题集中在**浏览器端的令牌存放与
API 基址**，其余是工程验证缺口（前端 CI、安全扫描、容器 CI、发布不可变性、升级演练）。
本轮已在 `hardening/post-v1.2.0` 分支内全部处置或明确标注 BLOCKED/OPEN；
未修改任何已发布 Tag，未 push，未创建 Release，`VERSION` 仍为 1.2.0。
