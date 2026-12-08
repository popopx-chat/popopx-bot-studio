# POST-v1.2.0 安全与工程修复记录

基线 `093ec62`（v1.2.0），分支 `hardening/post-v1.2.0`，日期 2026-12-08。
对应问题清单见 [`POST-V1.2.0-AUDIT.md`](./POST-V1.2.0-AUDIT.md)，实测数字见
[`POST-V1.2.0-TEST-RESULTS.md`](./POST-V1.2.0-TEST-RESULTS.md)。

## 1. 浏览器会话（P1-01，对应 A-01/A-02/A-03）

后端在 v1.2.0 已经提供 `POST/DELETE /api/admin/session/cookie` 与
`GET /api/admin/session`（`studio/app/main.py:864,892`），但两套前端都绕开了它。
本次把前端完整迁移到 Cookie 会话：

- **玻璃控制台**（`console/src/api.ts` 重写，`TokenGate.tsx`/`App.tsx` 配套）：
  - `POST /api/admin/session/cookie`，令牌只出现在这一次请求的 `X-Studio-Token` 头里；
  - 服务端下发 HttpOnly `studio_token`（`SameSite=Strict`）+ 可读 `studio_csrf`；
  - 之后所有请求 `credentials: "same-origin"`、`redirect: "error"`；GET 不带 CSRF，
    POST/PUT/PATCH/DELETE 自动附加 `X-CSRF-Token`；
  - 401 统一派发 `lg-console-unauthorized` 事件并重新打开令牌门；
  - `purgeLegacyAuthStorage()` 在启动时清除 `popopx.adminToken`/`popopx.apiBase`；
  - 令牌不进入 `localStorage`/`sessionStorage`/URL/DOM（单测逐条断言）。
- **经典控制台**（`studio/static/index.html`）：同一套换取/登出流程；
  新增真实「退出登录」按钮（`action_logout`），`purgeLegacyAuth()` 启动即清理遗留键；
  `apiBase()` 固定 `location.origin`，不再读取外部 Base。
- **后端不变的部分**：请求头/Bearer 客户端与 `capp_t` 契约不变；
  `STUDIO_ALLOW_QUERY_TOKEN` 仍默认关闭；CSRF 校验只作用于 Cookie 认证的状态修改请求，
  失败为 403 `csrf_failed`；会话固定 8 小时（`COOKIE_SESSION_MAX_AGE`），
  `Secure` 由请求协议或反代 `X-Forwarded-Proto` 决定。

单元测试 `console/src/__tests__/api.test.ts`（16 条）覆盖：同源基址忽略敌意
`popopx.apiBase`、遗留键清理、拒绝 `https://…` 与 `//…` 输入、GET 无 CSRF、
POST/DELETE 带 CSRF、无 Cookie 时不发明 Header、401 事件与错误描述透出、
登出吞掉网络错误、导出下载等；`TokenGate.test.tsx`（3 条）与 `App.test.tsx`（5 条）
覆盖门禁/登录/401/登出全链路。浏览器实测由 `studio/tests/narrow_layout_check.mjs`
执行真实 Cookie 登录（不再向 `localStorage` 播种令牌），并断言冷启动时
DOM/URL 无令牌、Web Storage 为空。

## 2. 前端 CI 门禁（P2-01/02，对应 A-04）

`.github/workflows/ci.yml` 新增 `console` job：

1. `npm ci`；
2. `npm test`（Vitest，ROUND_BS2 后 **31 条**：24 条会话/契约 + 4 条语种运行时同步 +
   3 条 `dir="auto"`/源码普查）；
3. `npm run build`；
4. `git diff --exit-code -- studio/static/liquid/lg-console.js`——入库 bundle 必须与源码
   重建结果逐字节一致；
5. 单文件（`find … | wc -l` = 1）、禁止 `.js.map`、bundle 内含
   `session/cookie` 与 `X-CSRF-Token` 契约串；
6. `npm audit --audit-level=high`。

本地实测：重建 bundle 675,833 B，SHA-256 `0f2c875a…70e2`，连续两次构建哈希相同。

`browser-layout` job 跑重写后的 `narrow_layout_check.mjs`：2 套皮肤 × 21 语种 ×
4 个宽度，真实 Cookie 登录、冷启动无令牌、RTL 方向与 bidi 隔离、无横向溢出、
触摸目标 ≥22px；本轮修掉了「先量门、后会话探测返回」的冷启动竞态。
后续 CI 首跑暴露门禁空转：harness 用 `existsSync(PYTHON)` 判定解释器，而 CI 传的是
命令名 `python3`，导致 `SKIP` 后以 0 退出即「假绿」。已改为真实 `--version` 调用
探测解释器，并在 CI 设 `NARROW_LAYOUT_REQUIRE=1`——跳过即失败。本地实测：正常
1027 条断言退出 0；伪造缺失解释器时 strict 退出 1、非 strict 退出 0。

## 3. 安全扫描（P2-03，对应 A-05）

`.github/workflows/ci.yml` 新增 `security` job（全部固定版本）：

- `pip-audit --requirement requirements.txt --strict --desc`（2.10.1）——本地 0 漏洞；
- `bandit -q -r app -lll`（1.9.4，仅 high）——本地 0 high；唯一 high 命中
  `selftest_bridge.py` 企业微信协议 SHA1 已加 `# nosec B324` 与理由（协议固定算法，
  只用于复算回调签名，不用于口令存储）；
- Gitleaks 8.30.1：下载二进制后用官方 `checksums.txt` 校验再执行
  `gitleaks git --config .gitleaks.toml --redact --no-banner --exit-code 1 .`。
  本地全历史扫描 36 个提交 / ≈5.56 MB，0 泄漏。
- `.gitleaks.toml` 只白名单三条路径（两个自检夹具 + 公开邀请加密测试向量），
  文件头写明每条理由与「修改需在审计报告记录」。

另验证了扫描器活性：植入一个 Slack `xoxb-` 形态的假 token 能被检测到，
证明「0 泄漏」不是扫描器空转。

## 4. 容器与基础镜像（P2-04，对应 A-06）

- `Dockerfile` 两个阶段钉同一 manifest digest：
  `python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1`
  （2026-12-08 取自 Docker Hub registry 的 `Docker-Content-Digest`）。
  首轮 CI 的 Trivy 扫描证明 3.11.14 基础镜像自带已修复的 Debian 包 CVE
  （3.11.14 标签当天无重建，digest 未变），故升级到当日最新的 3.11.18 补丁版本。
  `selftest_p3.py` 的 `容器：基础镜像固定补丁版本与 digest` 逐字钉住两个 `FROM` 行，
  只改一处会立即红灯。
- CI `container` job：真实 `docker build` → `docker compose config` 断言
  `no-new-privileges:true` / `127.0.0.1` / `cap_drop: ALL` → 运行
  `scripts/ci/container-check.sh`（镜像 User、HEALTHCHECK、UID 10001、无 CLI 二进制、
  数据目录属主、`/healthz`、`/ready`、未授权 401、宿主只监听回环、重启后数据保留）
  → Trivy HIGH/CRITICAL。
- Trivy 门禁口径（CI 实测后修订）：**只对「有修复可用」的 CVE 失败关闭**
  （`ignore-unfixed: true`）。3.11.18 镜像实测 Debian 12.15 目标 86 条 HIGH/CRITICAL
  中 78 条为 Debian vendor 标记 `affected`/`fix_deferred`/`will_not_fix`（无修复可装），
  永久阻塞门禁没有可执行动作；这些条目不计入门禁（该开关会从报告中排除它们；
  需要盘点时以不带此开关的扫描复核）。对**可修复**的条目
  采取两项镜像侧动作：
  1. 运行阶段构建时 `apt-get update && apt-get upgrade`（应用 bookworm-security 的
     `libpam-modules`、`libzstd1`、`zlib1g` 修复），并清理 apt 列表；
  2. 删除运行期不需要的 `pip`/`setuptools`/`wheel`——Trivy 会把
     `setuptools/_vendor` 里的 `jaraco.context 5.3.0`、`wheel 0.45.1` 按 METADATA
     报为可修复 HIGH（CVE-2026-23949 / CVE-2026-24049）。已用独立 venv 实测
     「无 pip/setuptools/wheel 时全量自检 12996 条断言全过」，证明应用不依赖它们。
- 本机无 `docker`，`container-check.sh` 以退出码 3 报 BLOCKED；
  容器构建/运行/Trivy 的真实执行点是 CI runner（未伪造本地结果）。

### 4.1 `trivy-full-report` 未修复项逐条审查（Run 47983742053，2026-12-08）

- 工件来源：run `47983742053`（headSha `570e6e1…`）的 `trivy-full-report` 工件
  （`trivy-full.json` 953,606 B + `trivy-full.txt` 95,188 B；zip 82,410 B / SHA-256
  `fc684a35ee974d94cb5adafe76bbd0db84ab7079fa015612db05ff459a5148ad`，Artifact ID
  16132773465），扫描时间 2026-12-08T04:05:43Z，口径 `severity=HIGH,CRITICAL`、
  `ignore-unfixed=false`。下载至 `/tmp/trivy-review-47983742053` 解析后已删除，
  未落盘进仓库工作树。
- 总量：**80 行**（HIGH 78 / CRITICAL 2）＝ **27 个唯一 CVE**（HIGH 25 / CRITICAL 2）；
  全部来自目标 `popopx-bot-studio:ci (debian 12.15)`（`os-pkgs/debian`）；
  `Python`（`lang-pkgs/python-pkg`）目标 **0 条**——Python/Node 运行时依赖无
  HIGH/CRITICAL 命中。
- Vendor 状态：`affected` 72 行 / `fix_deferred` 7 行 / `will_not_fix` 1 行；
  **80 行 `FixedVersion` 全为空**——不存在「升级依赖或更换基座即可消除」的条目。
  这与阻塞门禁（`ignore-unfixed: true`；构建期 `apt-get upgrade` + 移除
  pip/setuptools/wheel 后）报 **0 条**互为独立印证（同一 run 两次读数一致）。

逐包明细（行数按包重复计，CVE 为唯一数）：

| 包（族） | 安装版本 | 行 / 唯一 CVE | 严重度 | Vendor 状态 | 处置与追踪理由 |
| --- | --- | --- | --- | --- | --- |
| krb5 族：`libkrb5-3`、`libkrb5support0`、`libk5crypto3`、`libgssapi-krb5-2` | 1.20.1-2+deb12u5 | 56 / 14 | 14×HIGH | affected | bookworm 尚无修复；随基座重建复扫，一旦发布修复由构建期 `apt-get upgrade` 引入并由阻塞门禁复评 |
| `libsqlite3-0` | 3.40.1-2+deb12u2 | 6 / 6 | 1 CRITICAL（`CVE-2025-7458`）+ 5 HIGH | affected×4、fix_deferred×2 | 同上；HIGH 为 `CVE-2026-11822/11824/119373/119374/119379` |
| `zlib1g` | 1:1.2.13.dfsg-1+deb12u1 | 1 / 1 | CRITICAL（`CVE-2023-45853`） | will_not_fix | Debian 判定不修复（minizip 代码不随 `libz` 构建，本镜像不经过该路径）；保留于完整报告供审计 |
| util-linux 族：`util-linux`、`util-linux-extra`、`mount`、`bsdutils`、`libblkid1`、`libmount1`、`libsmartcols1`、`libuuid1` | 1:2.38.1-5+deb12u3 | 8 / 1 | HIGH（`CVE-2026-53613`） | affected | 同上追踪 |
| ncurses 族：`ncurses-bin`、`ncurses-base`、`libncursesw6`、`libtinfo6` | 6.4-4 | 4 / 1 | HIGH（`CVE-2025-69720`） | affected | 同上追踪 |
| `libsystemd0`、`libudev1` | 252.39-1~deb12u2 | 2 / 1 | HIGH（`CVE-2026-16742`） | fix_deferred | Debian 已排期；随后续 bookworm 点版本由构建期升级消除 |
| `gzip` | 1.12-1 | 1 / 1 | HIGH（`CVE-2026-41992`） | fix_deferred | 同上 |
| `libacl1` | 2.3.1-3 | 1 / 1 | HIGH（`CVE-2026-54369`） | fix_deferred | 同上 |
| `perl-base` | 5.36.0-7+deb12u4 | 1 / 1 | HIGH（`CVE-2026-9538`） | fix_deferred | 同上 |
| **合计** | — | **80 / 27** | **78 HIGH + 2 CRITICAL** | — | — |

- 处置结论：① 依赖侧无可消除项（0 条带修复版本，升级任何包都不会减少这 80 行）；
  ② 基础镜像已是当日最新 `3.11.18` 且两段 `FROM` 钉 manifest digest，构建期
  `apt-get upgrade` 已应用 bookworm-security，剩余均为 Debian vendor 积压
  （`affected`＝尚未出修复 / `fix_deferred`＝已排期 / `will_not_fix`＝明示不修）；
  ③ 阻塞门禁口径保持「只拦可修复项」不变；完整清单每次 CI 由 `trivy-full-report`
  工件留存（14 天）供审计，任何新出现的可修复项都会让阻塞门禁失败；
  ④ Python 侧此前的可修复项（`setuptools`/`wheel` vendored）已通过移除
  pip/setuptools/wheel 消除，本次完整报告 `python-pkg` 目标 0 条，确认未回潮。

## 5. 发行资产不可变性（P2-05，对应 A-07）

旧 `release.yml` 对已存在的 Release 使用 `gh release upload --clobber` +
`gh release edit --notes-file`，已发布资产可被静默替换。新流程：

1. `Detect an existing release`（输出 `present`）；
2. 存在时 `gh release download` 取回资产与正文；
3. `scripts/ci/verify-release-assets.sh --existing … --new …` 离线比对：
   资产名集合精确相等、逐文件 SHA-256 相等、正文按「去行尾空白/去尾部空行」规范化后相等；
   退出码 0 一致 / 2 差异（逐项列名）/ 1 用法；
4. 一致＝幂等成功；差异＝失败，不覆盖、不改写；
5. 不存在时 `gh release create --verify-tag` 首次发布。

`scripts/ci/tests/test-verify-release-assets.sh` 7 个用例 12 条断言覆盖：
一致、篡改归档（列名）、多资产、缺清单、正文差异、正文仅空白差异、两个归档（用法错误）。

**已知边界（fail-closed，不是缺陷）**：`build-release.sh` 的 `BUILD-MANIFEST.json`
含 `created_at` 时间戳，同提交两次打包不可能逐字节相同；对已发布 Tag 重跑会以
「差异」失败退出。发新内容必须发新版本号，禁止移动/删除已发布 Tag。

## 6. 升级/备份/恢复演练（P2-07，对应 A-08）

`studio/tests/db_upgrade_drill.py`（65 条断言，CI `drills` job 执行）在临时目录用真实
SQLite 覆盖：v12 冷备 → 升级 v12→v15（返回 `[13,14,15]`，迁移行 1..15 无重复）→
幂等重开 → 注入失败语句的单迁移整体回滚 + 重试成功 + 跨进程时段续跑 →
WAL 在线快照（含最新提交、自包含、拒绝覆盖）→ 恢复（pre-restore 副本字节一致、
清理残留 WAL/SHM）→ 恢复后前滚 → 注入恢复后校验失败自动回滚 → 降级拒绝
（v16 备份、非本应用账本）→ 字段加密密钥托管（`field.key` 0600 独立落盘、
账本只有 `enc:v1:` 信封、无明文无主密钥、错误密钥解密失败关闭）。

回滚方式已写入 `docs/BACKUP.md` §6：**停止 → 旧程序 → 恢复升级前 v12 冷备份**；
新程序对更高 schema 的备份一律拒绝（`拒绝降级恢复`）。

## 7. 安全回归演练（P1-03/P2-03，对应 A-09）

`studio/tests/security_regression.py`（82 条断言）覆盖：

- **SSRF 出网守卫**：http 远端/协议相对 URL/userinfo/空白拒绝；metadata 主机名、
  IPv4-mapped IPv6（`::ffff:127.0.0.1`、`::ffff:169.254.169.254`）、私有/保留地址分类；
  端口白名单（443/Webhook 8443）；`pinned_target` 改写连接地址但保留 Host/SNI；
  DNS 缓存只缓存解析结果，命中缓存仍按本次 `allow_loopback` 重新判策略；
  受控出网拒绝 3xx、超限中断、成功/失败都关闭流（假客户端注入）。
- **safe_fs**：符号链接读取/写入拒绝且目标字节不变、目录链符号链接拒绝、
  相对路径/`..` 拒绝、目录读取拒绝、超限拒绝，均有负控制。
- **单实例运行锁**：第二次获取被拒、同实例重复获取被拒、占用时 `cmd_serve` 返回 75
  （非回环未授权返回 78）、释放后可重取、锁文件 0600 且释放后截断。
- **A2A nonce**：空值/重放拒绝；16 线程 barrier 并发只允许一个成功；FIFO 逐出与上限。
- **经典控制台静态不变量**：零 `sessionStorage`、`localStorage.setItem` 只写语言偏好、
  遗留键只经变量清除、同源基址、`credentials`/`redirect`/CSRF 头、令牌只出现在
  门禁输入与换取请求。

## 8. 自检断言调整（全部为真实增量，无掩盖）

- i18n 目录扩到 156 键后，英文基准由 154 改为 **156**；经典控制台补真实登出按钮，
  使 `data-i18n` 集合与目录重新相等（不是加标记骗断言）。
- `四个 shell 交付物齐备` 由「集合完全相等」改为「至少包含四个安装脚本」，
  新增的 `scripts/ci/*.sh` 自动纳入既有的「无 TODO 残留 + `set -euo pipefail`」检查。
- 总数 **12990 → 12996（+6）**：三个新 shell 脚本 × 2 条内容检查；
  39 个分组不变。CI/Release 的两条 grep 计数门禁同提交重钉为 12996。

## 9. 残余风险与已接受项

| 项 | 状态 |
| --- | --- |
| Bandit B608 medium（SQL 拼接） | 复核接受：拼接片段为常量/白名单键，值全部参数化 |
| Bandit B324 nosec（企业微信 SHA1） | 协议固定算法，加理由注释，high 门禁仍生效 |
| Gitleaks 三条路径白名单 | 全部为测试假值/公开向量，头注释记录理由 |
| `Secure` 依赖 `X-Forwarded-Proto` | 与反代终结 TLS 的部署模型一致，文档写明 |
| 发行包不可逐字节复现 | 时间戳导致；对已发布 Tag 以差异失败关闭 |
| 限流/单实例为进程内语义 | 文档已明示；横向扩容不支持（设计约束） |
| 玻璃 UI 层浏览器覆盖 | CLOSED（2026-12-08）：Vitest 31 条 + 浏览器交互断言（选择器/CSRF/HttpOnly/`dir="auto"`），见 §10；组件级视觉像素回归仍不做 |

## 10. ROUND_BS2 补记（2026-12-08，A-19/A-20 关闭）

- **A-20（语种与 bidi）**：跨标签页 `storage` 事件同步和 `direction: ltr;
  unicode-bidi: isolate` 已在此前 `8550b68` 落地；本轮补齐全部 15 个 `.lg-mono`
  源节点与 `.lg-kv dd` 的 `dir="auto"`，新增 `console/src/__tests__/locale.test.tsx`
  （4 条：跨标签页切换、选择器切换与持久化、未知语种忽略）与 `bidi.test.tsx`
  （3 条：KV/胶囊属性、全部组件源码 `.lg-mono` 普查 ≥12 处零违例），并同提交重构建
  入库 bundle：675,833 B / SHA-256
  `0f2c875a7d8d6e8489902b6383b8ac6ee1c07a983cb518b2de5aa1fd47ff70e2`。
- **A-19（交互层覆盖）**：`studio/tests/narrow_layout_check.mjs` 新增交互段——
  原生 21 语种 `<select>` 真实切换（工具条阿拉伯化、英文标签消失、`aria-label`
  翻译、`popopx.locale` 持久化）、同源 cookie 会话裸写请求 403 `csrf_failed`、
  读取可读 `studio_csrf` 后带 `X-CSRF-Token` 通过 CSRF 门（400 参数校验）、
  HttpOnly `studio_token` 不在 `document.cookie`；矩阵 1027 → **1126 条断言**
  （玻璃页逐语种/宽度断言 `dir="auto"`）。语种切换断言先等工具条收敛再采样，
  消除首轮 1/1126 的过渡窗口假红。
- **供应链可见性**：`ci.yml` 的 Trivy 阻塞门禁（`ignore-unfixed: true`）保持不变，
  新增两个非阻塞完整扫描（`ignore-unfixed: false`，JSON + 表格）并上传
  `trivy-full-report` 工件（`upload-artifact` 钉 `v7.0.2` 提交
  `cf430e03…`），被门禁排除的 vendor 未修复项仍可审计；`Dockerfile` 与 CI 注释
  同步改为「完整清单见工件」。
- **反代头**：`docs/DEPLOYMENT.md` §5 明确反代必须覆盖 `X-Forwarded-Proto`
  （Cookie `Secure` 依赖该头），且应用端口只对反代可达。
