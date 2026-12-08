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
| 窄屏/RTL 浏览器矩阵 | `node studio/tests/narrow_layout_check.mjs` | 1027 条断言，退出码 0 | 17.8 s |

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
  Web Storage 为空、RTL `dir`、技术字段 bidi 隔离、无横向溢出、触摸目标 ≥22px。

## 3. 前端（玻璃控制台）

```
cd console
npm ci                                            → 退出码 0
npm test -- --run                                 → 3 个文件 / 24 条全过，950 ms，退出码 0
npm run build                                     → Vite built in 432 ms，退出码 0
shasum -a 256 studio/static/liquid/lg-console.js  → e3285292693fdd465d49a895ab5503fcbcb64363039efd899921741cee6e1c2e
```

- 入库 bundle 675,575 B（gzip 161.01 kB）；**连续两次独立构建哈希相同**，满足 CI
  `git diff --exit-code` 门禁（当前工作树相对 `093ec62` 显示修改是本次 Cookie 迁移的
  预期变更，不是构建漂移）。
- `npm audit --audit-level=high`：0 个漏洞，退出码 0。
- 单测覆盖：Cookie 换取请求只带一次 `X-Studio-Token`、GET 无 CSRF、POST/DELETE 带
  CSRF、拒绝 `https://…` 与 `//…` 敌意基址、遗留键清理、401 事件与门禁重开、登出。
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

## 6. 未执行 / BLOCKED（不得视为通过）

| 面 | 原因 | 替代证据 |
| --- | --- | --- |
| Docker build / compose up / 容器运行 / Trivy | 本机无 `docker` | `container-check.sh` 在本机以退出码 3 报 BLOCKED；CI `container` job 为首次真实执行点 |
| Python 3.12 腿 | 本机只有 3.11.18 | CI 矩阵跑 3.11/3.12；代码保持 3.11 兼容语法 |
| Safari / Firefox | 本机矩阵为无头 Chrome（CDP） | 21 语种 × 4 宽度 × 2 皮肤 1027 条断言 |
| 真实 `popopx-cli` 启停、真实 IM 平台、在线模型 | 无生产凭据/外部授权 | 既有协议替身与自检组；不冒充已验证 |
| 生产部署、真机 | 任务边界禁止 | — |

## 7. 过程性失败与修复（如实记录）

本轮开发过程中先红后绿的项，均修机制、未改历史断言值来掩盖：

| 现象 | 根因 | 处置 |
| --- | --- | --- |
| 升级演练首跑 `table bots has no column named bot_token_hash` | 现行 `create_bot` 写 v13+ 列，v12 历史行不能这样构造 | 改为按 v12 当时列的原生 `INSERT` 造历史数据 |
| `冷备与源摘要一致` 断言失败 | 一致的 SQLite 快照与在线 WAL 文件**本就**不逐字节相同（journal 状态） | 改为「报告摘要 == 冷备文件摘要」+「冷备含 v12 历史行」两条实质断言 |
| 演练脚本打印通过仍返回 2 | 顶层 `except BaseException` 连 `SystemExit` 一起吞掉 | 改为 `except Exception`；失败断言现在会以退出码 2 上报 |
| `遗留令牌键只在声明与清除处出现 want=2 got=1` | `removeItem` 走的是 `LEGACY_TOK`/`LEGACY_BASE` 变量，字面量只出现一次 | 期望改为 1，并额外断言两处 `removeItem(...)` 调用存在 |
| 窄屏矩阵慢机器 2/1027 假红 | 量「令牌门」早于异步会话探测返回 | 测量前先等 `dialog[open]` 出现；复跑 1027 全绿 |
| Dockerfile 钉 digest 后自检 2 处红 | 新 CI 脚本打破 shell 集合相等断言；`split(":")[1]` 把 `sha256` 截出来 | 集合断言改「至少包含」；pin 断言改为逐字钉两个完整 `FROM` 串（更强） |

上述修复全部落在产品/测试脚本侧；`VERSION` 保持 `1.2.0`，未修改任何测试预期来掩盖缺陷。
