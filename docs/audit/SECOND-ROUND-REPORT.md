# Popopx Bot Studio — 第二轮独立验收与安全复核报告

- 日期：2026-12-08
- 复核对象：本地 HEAD `e8cc86c`；代码分布 P0 `657df91` / P1 `a34264b` / P2 `d0217b4` / P3 `4351ab3`，`e8cc86c` 仅含 `docs/audit/FINAL-REPORT.md`
- 基线：`4b857d4`（tag `v1.1.0`）
- 复核方式：读真实源码与 Git diff、按调用路径复核、复跑门禁、独立扫描器；修复项先复现（A/B）再落盘
- 环境：macOS 27.0.1 arm64；Python 3.11.18；Node v26.13.0 / npm 11.20.0；**无 docker / podman / nerdctl / trivy**
- 用户文件：`prompt.md`、`1207upprompt.md`、`docs/readme-liquid-glass-draft.md` 全程未修改、未提交（复核前后 SHA-256 一致）
- 未推送：本轮未执行任何 push / fetch，未 `reset --hard`、未 `git clean`

**结论摘要**：第一轮 P0/P1/P2/P3 的主体实现真实存在，测试是真实运行的自检断言，
不是报告文字。本轮以攻击路径复查后**发现并修复 3 个真实安全缺陷**（A2A 重放并发竞态、
SSRF 解析缓存策略串用、工具审批恢复未重验参数摘要），并把依赖钉版从 2 个含已知漏洞的
包（26 条 advisory 命中）升级为审计 0 条。修复均附可复跑回归测试，全量门禁在升级后的干净
虚拟环境中为 **39/39 组、12941 条断言、0 失败、RC 0**。评级 **STAGING READY**：
代码与安全边界已具备进入预发布环境做真实集成验证的条件，但容器运行时、真实
SMP CLI / IM / 模型 API、反向代理与 HTTPS 均未实测，不能评更高。

---

## 1. Git 状态

### 1.1 分支与提交

- 当前分支：`main`；复核开始时相对本地 `origin/main` 领先 5 个提交（4 个阶段提交 + 报告）。
- 最近提交（复核实测）：

```
e8cc86c docs(report): add Phase 5 final acceptance report
4351ab3 feat(delivery): P3 交付质量——容器化、健康探针、备份恢复与审计
d0217b4 feat(engineering): P2 工程化加固——Facade 拆分、限流、执行可靠性与 API 契约
a34264b feat(hardening): P1 安全加固——容器、ReDoS、Cron、路径、SSRF、数据库
657df91 feat(security): P0 安全基座——凭证、CSRF、身份边界与 A2A 审计
4b857d4 chore(release): bump VERSION to 1.1.0 and add CHANGELOG
```

### 1.2 `e8cc86c` 内容

- `git show --name-status e8cc86c` 只有 `A docs/audit/FINAL-REPORT.md`（228 行），
  不含产品代码或测试代码；父提交 `4351ab3`。详细核对见
  `docs/audit/SECOND-ROUND-GIT-REVIEW.md`。

### 1.3 代码修改分布（`4b857d4..e8cc86c`，实测）

| 提交 | 阶段 | 文件数 | 规模 | 代表文件 |
|---|---|---|---|---|
| `657df91` | P0 | 15 | +1843/−57 | `errors.py`、`logging_utils.py`、`selftest_hardening.py`、`main.py`、`config.py`、`database.py`、`field_crypto.py` |
| `a34264b` | P1 | 23 | +2688/−69 | `Dockerfile`、`safe_regex.py`、`cron_expr.py`、`net_guard.py`、`selftest_p1.py` |
| `d0217b4` | P2 | 35 | +8937/−6630 | `i18n_catalog.py`、`db_schema.py`、`guest_tokens.py`、`im_codecs.py`、`agent_types.py`、`rate_limit.py`、`console/src/*` + 重建 `lg-console.js` |
| `4351ab3` | P3 | 32 | +2062/−67 | 多阶段 `Dockerfile`、`/health` `/ready`、`--backup/--restore`、`admin_audit.py`、schema v15、10 份文档 |
| `e8cc86c` | 报告 | 1 | +228 | 仅 `FINAL-REPORT.md` |

全区间去重：**75 个文件（37 新增 / 38 修改 / 0 删除），+15701/−6766**
（`git diff --name-status 4b857d4..e8cc86c`）。第一轮报告记的 74/+15473 是
不含报告提交的区间数，已在 `FINAL-REPORT.md` 更正附节中说明。

### 1.4 未提交文件与保护结果

| 文件 | 复核前 SHA-256 | 状态 |
|---|---|---|
| `prompt.md` | `b001f9f11165dff19d087ebbee2a32987f1ae88c21582e202a0da00c8b3feab9` | 用户文件，未动 |
| `1207upprompt.md` | `35405fe7f695736e243741e8ef492ad9d7bf1d88fc84db10bc059e0b35a152e5` | 用户文件，未动 |
| `docs/readme-liquid-glass-draft.md` | `67bb07c76c86a82fab711fbaa817ca236eccbd99b658f58eedaa170063f9fe2b` | 用户文件，未动 |

- `git log --all -- prompt.md 1207upprompt.md docs/readme-liquid-glass-draft.md`
  输出为空：三份文件从未进入任何提交。
- 本轮写盘仅限：3 个产品文件的安全修复、对应自检断言、CI/README 计数针脚、
  `requirements.txt` 依赖升级、`docs/audit/` 下两份报告与 `FINAL-REPORT.md` 的追加附节。
- 最终提交只包含上述已验证改动；用户三文件仍为未跟踪状态，不进入提交。

---

## 2. P0 复核结果

> 通用说明：本仓库的「测试」是内置自检（无 pytest），由 `python3 -m app.main --self-test`
> 收集 39 组、12941 条断言；下表「测试结果」均来自本轮实跑的同一份门禁日志
> （`/tmp/secreview-gate-final.log`，RC 0）。

### P0-01 URL Query Token 移除

- **状态：PASS（有残余风险）**
- 源码路径：`studio/app/main.py:405-426`（`request_token`）、`main.py:299`（弃用标记）、
  `studio/app/config.py:188,434,538-540`（`allow_query_token` 默认 False + 启动警告）
- 关键实现：凭证来源顺序为请求头 → Bearer → Cookie；查询串仅在
  `STUDIO_ALLOW_QUERY_TOKEN=1` 时被接受，默认直接 401；命中时打弃用响应头并告警。
  入站 WebSocket 路由不存在（`grep` 无 `websocket` 路由），故 WS 查询串旁路为
  NOT APPLICABLE；出站 WS 只连本机 CLI。
- 对应测试：`hardening` 组（148 条）中 query-token 与 identity-boundary 节：
  默认 401、header/bearer 可用、显式回退模式告警、访客/管理/Bot 令牌放查询串均无效。
- 测试结果：全绿（见 §5 日志）。
- 剩余风险：显式环境变量可恢复查询串认证（运维误开即降级）；建议下一大版本移除。
  反向代理必须确保该变量未设置、访问日志不落查询串（应用侧已不记录）。

### P0-02 CSRF 全面防护

- **状态：PASS（真浏览器 E2E 未执行）**
- 源码路径：`studio/app/main.py:429-441`（`_host_matches`）、`main.py:444-468`
  （`csrf_problem`）、`main.py:875-886`（Cookie 属性）
- 关键实现：Cookie 会话 `HttpOnly` + `SameSite=strict` + 按请求判定 `Secure`；
  状态修改方法若用 Cookie 认证，必须双重提交（`studio_csrf` Cookie +
  `x-csrf-token` 头）且 Origin/Referer 主机必须等于 Host；header/bearer 认证豁免；
  全仓库无 `CORSMiddleware`（默认拒绝跨源读取）；GET 无副作用。
- 对应测试：`hardening` csrf 节：跨站 Origin/Referer 拒绝、双重提交不匹配拒绝、
  Cookie 会话缺 CSRF 拒绝、GET 不改变状态、HTTPS 下 Secure 置位。
- 测试结果：全绿。
- 剩余风险：未做真实浏览器/反向代理下的 E2E；`Secure` 依赖请求 scheme，
  TLS 终止在代理时应由 `STUDIO_ENV=production` 强制（已有配置检查）。

### P0-03 Secret Protection

- **状态：PASS**
- 源码路径：`studio/app/field_crypto.py`（AES-256-GCM + HKDF-SHA256，
  salt `popopx.field.v1`，info `aes-256-gcm` / `lookup-hmac-sha256`，
  12 字节随机 nonce，AAD `popopx.field.v1|<purpose>`，格式 `enc:v1:<nonce>:<ct>`）、
  `database.py`（v13/v14 密文列 + 指纹查询）、`config.py:292-299`（字段密钥 0600、O_EXCL）
- 关键实现：五类凭证（Bot Token、Webhook Secret、插件 Secret、Provider Key、Guest
  Token）密文落盘；用途绑定 HMAC 指纹用于等值查询；历史明文读时自动升级且幂等；
  API 响应固定掩码 `********`；日志脱敏；篡改密文/错误密钥抛 `FieldCryptoError`，
  不会静默返回空值。
- 对应测试：`agent_tooling` 组 `_field_crypto`（同明文两次 nonce 不同、密文篡改被
  GCM 认证拒绝）、`hardening` secret-storage 23 条 + legacy-migration 10 条、
  `p3:config` 掩码 3 条、轮换后旧令牌失效/新令牌可用
  （`selftest_hardening.py:211-212`）。
- 测试结果：全绿。
- 剩余风险：密钥丢失等于数据不可读（设计如此，非静默损坏），无 KMS/托管密钥；
  静态迁移会把旧明文覆盖为密文，升级前需备份（部署文档已写）。

### P0-04 Authentication / Authorization 权限矩阵

- **状态：PASS（真实浏览器/CLI 身份未实测）**
- 源码路径：`main.py` 的 `require_admin` / `require_bot` / `token_ok`、
  `capability_scope.py`、`governance.py`、`open_api.py`（路径内 Bot Token）
- 真实矩阵（已测）：

| 身份 | 管理面 | Open API | 他 Bot 路径 | 访客门户 | 工具/工作流 |
|---|---|---|---|---|---|
| Admin 令牌 | 200 | 401（不能当 Bot 令牌） | 401 | 可签发访客链接 | 经 `CapabilityDispatcher` 审计 |
| Bot 运行时令牌 | 401 | 仅自己的 `getMe`/发送 | 401/拒绝 | 不可进 | 逐工具验权，跨 Bot 派发拒绝 |
| Guest 令牌 | 401（header/Bearer/query/Cookie 四种放法均试） | 不可进 | 不可进 | 仅链接范围 | 无 |
| Plugin | 无 HTTP 身份 | — | — | — | 进程内 `dispatch` 白名单 |
| A2A Agent | 无 HTTP 身份 | — | — | — | 帧签名 + 对等身份，跨 Bot 协商拒绝 |
| Internal Service | 无 HTTP 身份 | — | — | — | 仅进程内调用 |

- 对应测试：`hardening` identity-boundary 18 条、`capability_scope` 102、
  `governance` 92、`security` 172、`agent_console` 396、`agent_tooling` 219；
  跨 Bot 断言见 `selftest_governance.py:96`、`selftest_hardening.py:422`、
  `selftest_p1.py` 审批节。
- 测试结果：全绿。
- 剩余风险：Plugin 与 Internal 属同一进程信任域（由 dispatcher 而非操作系统隔离）；
  IDOR 已覆盖路径/任务/协商维度，未做真实 HTTP 客户端全组合扫描。

### P0-05 A2A 通信安全（本轮修复）

- **状态：PASS（修复后）**
- 源码路径：`studio/app/a2a.py`（HMAC 每对等体密钥、`hmac.compare_digest`、
  时间窗、`decode_frame:565`、`NonceCache:151`）
- **本轮发现并修复的真实缺陷**：`NonceCache` 原实现是「`__contains__` 查 → `add` 记」
  两步，并发线程下同一 nonce 可被两个调用同时判定为新帧，重放防护存在竞态。
  现已改为锁内原子 `consume`（`a2a.py:172-187`），`decode_frame` 只接受
  `consume` 的结果（`a2a.py:617`）；旧的 `add` 保留为 `consume` 的薄包装。
- 对应测试：`a2a` 组 223 条，其中本轮新增：
  16 线程 `Barrier` 同时消费同一 nonce → 恰好 1 个成功、15 个判重放；
  以及只暴露 `consume` 的探针对象证明 `decode_frame` 不再走 check-then-add。
  另有 forged/missing/stale/tampered/replay/wrong-peer/cross-bot 与审计断言
  （`hardening` a2a-audit 节，审计不含密钥与帧体）。
- 测试结果：全绿。
- 剩余风险：nonce 注册表在进程内存中；若将来以多 worker/多进程部署，重放窗口会
  跨进程失效。当前架构为单进程（文档已声明），部署时应保持单 worker 或改共享存储。

---

## 3. P1 复核结果

### P1-01 Docker 非 Root 运行

- **状态：静态 PASS；运行时 BLOCKED**
- 源码路径：`Dockerfile`（两阶段，builder/runtime 命名，`python:3.11.14-slim-bookworm`
  钉版，`USER popopx`，`HEALTHCHECK /healthz`，`EXPOSE 8090`）、`docker-compose.yml`
  （仅发布 `127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`，`cap_drop: ALL`，
  `no-new-privileges`，命名卷，健康检查）
- 对应测试：`p1_hardening` 容器契约节 + `p3:containers` 静态断言（非 root、无
  chmod 777、无额外特权、fail-closed 管理令牌默认）。
- 结果：静态断言绿；本机无容器运行时，**构建、非 root 实际写入、卷属主迁移、
  healthcheck 在容器内行为均未执行**。
- 剩余风险：镜像供应链与运行时行为只能到有 Docker 的预发布环境验证。

### P1-02 ReDoS 防护

- **状态：PASS**
- 源码路径：`studio/app/safe_regex.py`（静态拒绝长度 >512、反向引用、嵌套/重复
  量词、`(a|aa)+`、重复上限 >1000；运行期 `regex` 模块 `timeout=0.05`；输入先截断
  16384 字符）
- 对应测试：`p1_hardening` ReDoS 节：危险形态静态拒绝、真实灾难性回溯在 0.05s
  被中断（不是只限长度）、16 路并发同时限时。旧库危险正则运行期跳过、新值拒绝。
- 结果：全绿。
- 剩余风险：依赖 `regex` 扩展库（已钉版）；超时只覆盖匹配阶段，替换/分组回调
  不在本引擎内使用。

### P1-03 Cron 严格验证

- **状态：PASS**
- 源码路径：`studio/app/cron_expr.py`（5 段 Vixie 语义、`zoneinfo` IANA 时区、
  `next_fire` 对 DST 的处理）
- 对应测试：`p1_hardening` cron 节：字段/范围、春季跳过 02:30、秋季折叠只触发一次、
  Asia/Shanghai、naive UTC、永不触发返回 `None`。
- 结果：全绿。
- 剩余风险：无常驻调度循环的端到端计时测试（属既有架构）；依赖系统 tzdata。

### P1-04 文件路径安全

- **状态：PARTIAL（TOCTOU 残余）**
- 源码路径：`studio/app/resource_policy.py:131`（`canonical_path`，`resolve` 后判定）、
  `:155`（`path_allowed`，`os.path.commonpath` 等值，前缀兄弟目录不放行）、
  `tool_loop.py:482`（读）、`:493`（写，`os.open(..., 0o600)` + `chmod`）
- 对应测试：`p1_hardening` 路径节：`..` 穿越、绝对路径、前缀兄弟、符号链接、
  NUL、URL 编码、交付物目录、遍历/汇总、空白名单拒绝；临时文件 0600。
- 结果：全绿。
- **剩余风险**：`canonical_path` 的 `resolve` 与后续 `open`/`read_text` 之间存在
  TOCTOU 窗口——若攻击者已能在 Bot 工作区内写入并借允许命令替换符号链接，
  可在极窄窗口把读写重定向到工作区外。文件工具当前未使用 `O_NOFOLLOW`。
  影响前提是「已获得工作区写权限 + 可执行允许命令」，属本地纵深防御缺口；
  建议后续用 `O_NOFOLLOW`/目录 fd 逐段打开（见 §9，优先级中）。

### P1-05 Shell / 命令执行

- **状态：PASS**
- 全仓普查（`studio/app`，排除自检）：`subprocess.` 仅
  `tool_loop.py:516/517`（PIPE）与 `bot_supervisor.py:283/615`（DEVNULL/类型）；
  `create_subprocess_exec` 仅 2 处：`tool_loop.py:512`（命令工具，参数数组）与
  `bot_supervisor.py:613`（启动 CLI，argv 数组）；`os.system` 0、`shell=True` 0、
  `Popen` 0、`eval(` 0、`exec(` 0。
- 关键实现：命令先经 `canonical_command`（`resource_policy.py:170`）拒绝 shell
  元字符/换行，再按空白名单前缀匹配；环境变量白名单；`cwd` 固定 Bot 目录；
  10s 超时 kill；stdout/stderr 各 8000 字节截断。
- 对应测试：`p1_hardening` 命令节（元字符/换行/引号、真实 `asyncio` 子进程、
  CWD、输出截断、超时）、`resource_policy` 空白名单默认拒绝。
- 结果：全绿。
- 剩余风险：允许命令本身的参数注入面（如 `find -exec`）取决于白名单条目，
  部署时应使用最小命令集。

### P1-06 SSRF 防护（本轮修复）

- **状态：PASS（修复后）**
- 源码路径：`studio/app/net_guard.py:78`（`ip_allowed`，先解包 `ipv4_mapped` 再判
  回环/链路本地/私网/保留/组播/全局）、`:119`（`check_url`：scheme、端口、用户信息、
  空白、云 metadata 主机名）、`:184`（`_validate_resolved`）、`:195`
  （`resolve_checked`，30s 缓存）、`:269`（`request`，把解析到的 IP 钉进连接并
  设置 Host/SNI，**不跟随 3xx**，响应上限 2 MB）
- **本轮发现并修复的真实缺陷**：解析缓存只存 IP。命中缓存时旧代码直接返回，
  跳过本次调用者的 `allow_loopback` 策略检查——先以显式放行解析一次（如本机
  测试/内部探针），后续未授权调用即可复用缓存访问回环地址。现在缓存命中时同样
  走 `_validate_resolved`（`net_guard.py:215`），策略不随缓存复用；异步入口用
  `partial` 传参（`net_guard.py:301`）。
- 对应测试：`p1_hardening` SSRF 节（本轮新增 6 条）：IPv4-mapped metadata/
  loopback 字面量、IPv6 回环、`ip_allowed` 解包后仍判私网、缓存命中不放行未授权
  回环、显式放行可复用缓存；另有 metadata 主机名、私网/链路本地/保留地址、
  非 HTTP 协议、内嵌账号、本机回环临时服务与 3xx 拒绝。
- 结果：全绿。
- 剩余风险：DNS 解析与连接之间用「解析结果钉扎」消除重绑定，但缓存 30s 内
  仍以旧 IP 为准（已重新校验类别）；HTTP 客户端必须始终走 `net_guard.request`，
  新增出站调用点若绕过它则防护失效（第一轮已全量接线，本轮抽查确认）。

### P1-07 数据库可靠性

- **状态：PASS**
- 源码路径：`studio/app/db_schema.py`（迁移 1..15，v13/v14/v15 均为增量 ALTER）、
  `database.py`（WAL、外键、`busy_timeout`、`synchronous=NORMAL`）、
  `main.py:1778`（`cmd_backup`）、`:1796`（`cmd_restore`）
- 对应测试：`p1_hardening` 数据库节（真实文件）：
  v15 迁移、12→15 既有库升级、重复迁移幂等、**失败迁移整体回滚**、
  32 并发写全落库、WAL 下写不阻塞读、第二写者被锁拦截后恢复、
  备份 0600 + 完整性 + sha256 + 保留份数 + 原子替换 + 拒绝覆盖,
  垃圾/未来版本拒绝、子进程崩溃后已提交数据仍在。**未删除任何数据库**。
- 结果：全绿。
- 剩余风险：备份/恢复在本地文件系统验证，未在容器命名卷验证；灾难恢复演练
  （跨机、跨版本恢复）未做。

### P1-08 Agent 工具权限隔离

- **状态：PASS**
- 源码路径：`tool_loop.py`（`CapabilityDispatcher.authorize` 先于执行、
  未知工具不执行、写/敏感操作挂起审批、只读自动执行并消毒输出）、
  `capability_scope.py`（能力范围）、`resource_policy.py`（资源三级白名单）
- 对应测试：`p1_hardening` 工具隔离节（4 个工具的能力/资源声明、超大结果受限）、
  `agent_tooling` 219 条（未知工具不执行、写操作挂起、审批后执行）、
  `capability_scope` 102 条。
- 结果：全绿。
- 剩余风险：工具在服务进程内运行（非独立沙箱），隔离依赖授权与路径/命令策略；
  模型提示词注入只能发起被策略允许的调用（授权在模型之外判定）。

### P1-09 人工审批加固（本轮修复）

- **状态：PASS（修复后）**
- 源码路径：`tool_loop.py:163`（`ToolApprovalBroker`）、`:300`（`consume`）、
  `resource_policy.py:670`（`ResourceGate.consume`，资源+操作规范化匹配）
- **本轮发现并修复的真实缺陷**：审批摘要在挂起时计算，但挂起状态落盘后、
  `resume` 执行前未重新比对「审批摘要 vs 当前待执行工具+参数」。若运行状态被
  篡改（数据库被写/内部缺陷），合法签名会执行被替换的参数。现在 `resume` 在
  消费回执前重算摘要并用 `hmac.compare_digest` 比对（`tool_loop.py:1140-1168`），
  不一致即记 `approval_mismatch`、消费回执、终止运行；附未篡改对照组测试。
- 对应测试：`p1_hardening` 审批节（挂起、每 Bot 上限、跨 Bot 拒绝、HMAC 通过、
  单次消费、第二次消费失败、错误请求号/签名、拒绝、过期）；`agent_tooling`
  `_tamper_loop` 9 条（篡改后不落盘、原参数也不落盘、回执被消费、审计事件、
  对照写入成功）；`security` 172 条含第二次消费必然失败与回执重放拒绝。
- 并发双消费：`consume` 的「检查→置位」之间没有 `await`，且全部调用点位于
  单事件循环的 `async` 路由/引擎（`im_bridge.py:1521/1570` 等），asyncio 任务
  无法在临界区插入；顺序双消费与回执重放已由测试锁定。
- 剩余风险：`consume` 未加线程锁，若未来从同步路由/线程池调用需补锁；未做
  显式线程级并发消费测试（当前执行模型不支持该调用方式）。

### P1-10 Guest Portal

- **状态：PASS**
- 源码路径：`guest_tokens.py`（HMAC 签名、载荷规范化、`verify_token`）、
  `guest_portal.py`（打开/撤销/限流/审计/21 语种页面）、`rate_limit.py`（访客桶）
- 对应测试：`guest_portal` 598 条：令牌格式/签名/畸形矩阵、签发 TTL 与次数、
  **并发双开恰好一个成功**、撤销立即生效、跨 Bot 撤销拒绝、突发限流与窗口恢复、
  键空间上限、claim 账本原子性；`p1_hardening` 还静态断言访客门户无上传/文件下载
  能力。
- 结果：全绿。
- 剩余风险：限流为进程内滑动窗口，多实例需共享存储（文档已写明）；未接真实
  短信/邮件分发渠道（产品本身不依赖）。

---

## 4. P2 / P3 复核结果

### 4.1 P2（`d0217b4`，`p2_engineering` 173 条）

| 项目 | 复核结论 | 证据 |
|---|---|---|
| 模块拆分与 Facade | PASS（真实） | 5 个叶子模块 `i18n_catalog/db_schema/guest_tokens/im_codecs/agent_types` 存在；旧路径对象身份相等断言（函数/类/映射 `is` 同一对象）；每个叶子用**全新解释器**验证不反向导入父模块（`selftest_p2.py:580-660`） |
| 限流真实生效 | PASS | `rate_limit.py` 滑动窗口 + 429/`Retry-After`/`request_id`；管理面/Open API/Webhook/访客四类入口均有 HTTP 级断言（`p2:rate-limit` 7 个 section）；多实例一致性边界写入文档与 `.env.example` |
| Agent 执行预算 | PASS | Provider 超时、工具/运行预算、最大调用数、取消、竞态、上下文整组裁剪均有测试（`p2:tool-reliability`） |
| Workflow 可靠性 | PASS | 节点/总超时、取消运行、幂等键、同步执行器 `to_thread`、输入上限（`p2:workflow-reliability`） |
| 性能基线 P2-07 | PARTIAL | `PERF-BASELINE.md` 数字可复跑，但为 **TestClient 进程内**测量（原文已注明），不含真实 uvicorn 网络栈；只能用于代码路径对比，不能当线上容量结论 |
| API 契约 P2-08 | PASS | `console/src/types.ts` 与后端响应字段集双向比对 27 条，含 401/fail 信封与 OpenAPI 路由（`p2:api-contract`） |
| 控制台产物 | PASS（同提交重建） | `d0217b4` 同时改了 `console/src/*` 与 `studio/static/liquid/lg-console.js`（2535 行变更）；产物内可检出 `/api/admin/overview` 等 P2 运行期字符串 |

### 4.2 P3（`4351ab3`，`p3_engineering` 174 条）

| 项目 | 复核结论 | 证据 |
|---|---|---|
| 容器交付静态契约 | PASS（运行时 BLOCKED） | 同 P1-01 |
| `/health` 与 `/ready` 语义 | PASS（进程内） | `/healthz` 在 CLI 缺失时仍 200（存活语义）；`/ready` 在 schema 不匹配时 503，且不泄露路径/令牌（`p3:health`） |
| 备份/恢复 CLI | PASS（本地真实） | 真实子进程：0600、完整性、sha256、保留份数、恢复前回滚副本、拒绝未来版本、互斥退出码（`p3:backup`） |
| 审计操作者 | PASS | `admin-sha256:<12hex>` 指纹、动作白名单、CSV 增 `actor`；`require_admin` async 化后在 `im_bridge` 的直调缺陷已修复并由 401 断言锁定（`p3:audit`） |
| 文档一致性 | PASS | 10 份文档 + 双 README；`p3:docs` 断言文档针脚/环境键与实现一致 |
| CI 包含新增测试 | PASS | `ci.yml` 含全量门禁 + 本轮新增独立 runner 冒烟步骤（`python3 -m app.selftest_agent_engine`、`selftest_guest`），本轮在钉版环境实跑均 RC 0 |

### 4.3 “函数存在 ≠ 功能存在” 抽查

- `backup()`：有真实子进程测试而非只测函数存在（P3）。
- `rate_limit`：四类敏感入口均有 HTTP 429 断言，非只有装饰器。
- 权限检查：`require_admin` 的 async 直调缺陷正是第一轮 P3 抓到并修复的实例；
  本轮复核确认 `im_bridge` 五条路由均 `await`，并有 401 断言防止回归。
- 审批：不止 broker 存在，本轮还修复了「恢复时不重验参数」的语义缺口。

---

## 5. 测试覆盖审计

### 5.1 门禁实况（本轮在钉版干净环境重跑）

```
cd studio && env -u ALL_PROXY -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  -u http_proxy -u https_proxy /tmp/secreview-upg/bin/python -m app.main --self-test
合计 12941 条断言，39/39 组，0 条失败，用时 29.9s
自检分组 39/39 组，断言 12941 条，失败 0 条
RC=0；两条 CI 精确 grep 均命中（PIN1_HIT / PIN2_HIT）
```

升级后的钉版环境 = `fastapi 0.165.2 / uvicorn 0.56.0 / pydantic 2.10.4 /
cryptography 51.0.1 / httpx 0.28.1 / websockets 14.1 / regex 2.5.148 /
starlette 1.10.0`，与 `studio/requirements.txt` 一致。

独立 runner：`selftest_agent_engine` 6108/1/0 RC 0；`selftest_guest` 598/1/0 RC 0。

### 5.2 39 组是什么（本轮实测分组计数）

`config 62 / database 110 / agent_ledger 153 / ws_protocol 103 / supervisor 86 /
provisioning 76 / rules 60 / router 78 / gateway 94 / plugins 114 / presets 594 /
open_api 119 / web_admin 152 / i18n 444 / web_live 60 / invite_codec 121 /
orchestration 406 / qrcode_diag 129 / bundle 281 / eco_cards 89 / ics 65 /
install 282 / mac_node 201 / a2a 223 / guest_portal 598 / agent_engine 6108 /
agent_console 396 / security 172 / workflow 45 / schedule_negotiate 82 /
im_bridge 200 / governance 92 / agent_tooling 219 / capability_scope 102 /
release_packaging 72 / hardening 148 / p1_hardening 258 / p2_engineering 173 /
p3_engineering 174`

（组名即功能域：配置/账本/协议/监督器/规则/路由/插件/门户/引擎/安全/治理/发布等。）

### 5.3 十个问题的回答

1. **39 组具体是什么**：见 §5.2，按业务域命名，全部由同一自检进程收集。
2. **每组覆盖哪些业务功能**：组内分 section（如 `p2:rate-limit`、`p3:backup`），
   断言直接调用产品函数或 ASGI 路由；本轮抽查了各组 section 名与实现调用路径。
3. **新增多少安全测试**：本轮 +21 条（并发 nonce 3、缓存策略 2、IPv4-mapped/IPv6 4、
   XXE 3、审批篡改 9）；第一轮 +756 条中含 `hardening` 148、`p1_hardening` 258、
   `security` 172 等安全向断言。
4. **哪些用 Mock**：外部 Provider/CLI/SMP/IM/模型均用进程内替身传输
   （`tests/fake_popopx_cli.py` 等）；网络出站用本机回环临时服务，非真实外网。
5. **哪些是真实集成**：TestClient 走真实 ASGI 生命周期；SQLite 真实文件；
   备份/恢复/迁移失败真实子进程；命令工具真实 `asyncio` 子进程；本机回环 HTTP
   服务真实套接字。
6. **哪些只验证正常路径**：性能基线、健康探针、部分文档一致性；已逐项标注。
7. **哪些覆盖攻击路径**：CSRF 伪造 Origin/Referer/双重提交、查询串令牌、
   身份矩阵与跨 Bot、IDOR、SSRF 字面量与缓存策略、审批篡改/重放/跨 Bot、
   nonce 并发重放、访客并发双开、路径穿越/符号链接/NUL/编码、ReDoS 真实中断、
   XML DOCTYPE/ENTITY、命令注入普查。
8. **共享状态假阳性**：每组用独立临时数据目录/数据库；缓存类测试显式
   `clear_cache()`；计数为精确 grep，不用模糊匹配；未发现跨组共享可变状态。
9. **是否有 skip**：自检框架无 skip 机制，39 组全部执行；未发现条件跳过。
10. **是否只在特定环境运行**：无平台条件分支；但 Cron 依赖系统 tzdata、
    子进程/权限断言在 root 与非 root 下语义不同（CI 为普通用户，本机一致）。

### 5.4 覆盖矩阵

| 风险项 | 源码实现 | 正常测试 | 攻击测试 | 集成测试 | 结论 |
|---|---|---|---|---|---|
| 查询串令牌旁路 | 默认拒绝 + 显式回退 | header/bearer/cookie 正常 | 四种放法均 401 | TestClient ASGI | PASS |
| CSRF | 双提交 + Origin/Referer + Cookie 属性 | Cookie 会话正常 | 跨站/缺 token/不匹配拒绝；GET 无副作用 | 进程内 ASGI；真浏览器未做 | PASS（集成 PARTIAL） |
| 凭证加密 | AES-256-GCM + HKDF + AAD | 加解密往返 | 密文篡改拒绝、轮换失效 | 真实磁盘/真实 DB | PASS |
| 身份/IDOR | 服务端 `require_*` + dispatcher | 各自身份正常路径 | 跨身份四通道、跨 Bot 派发/协商拒绝 | 进程内 ASGI | PASS |
| A2A 重放 | 时间窗 + 原子 nonce + 两两密钥 | 正常帧解码 | 伪造/过期/重放/并发双消费 | 进程内 + 16 线程 | PASS |
| 路径穿越 | realpath + commonpath + 0600 | 正常读写 | `..`/绝对/前缀兄弟/符号链接/NUL/编码 | 真实文件系统 | PARTIAL（TOCTOU） |
| 命令注入 | argv 数组 + 白名单 + 超时/截断 | 允许命令正常 | 元字符/换行/引号拒绝 | 真实子进程 | PASS |
| SSRF | scheme/端口/IP 类别/DNS 钉扎/禁 3xx | 本机回环显式放行 | metadata/私网/IPv4-mapped/IPv6/缓存串用 | 本机回环套接字 | PASS |
| 数据库迁移 | 增量迁移 + 回滚 + WAL | 12→15 升级、幂等 | 中断/失败回滚/锁冲突/崩溃 | 真实文件 + 子进程 | PASS |
| 工具隔离 | 逐工具验权 + 资源声明 | 只读自动执行 | 未知工具/越权/跨 Bot | 进程内 | PASS |
| 审批 | 摘要绑定 + 单次 + TTL | 签名批准/拒绝 | 篡改参数/重放/跨 Bot/过期 | 进程内 | PASS |
| 访客令牌 | HMAC + 过期 + 次数 + 限流 | 正常打开 | 并发双开/撤销/跨 Bot/突发 | 进程内 ASGI | PASS |
| XML 解析 | 单一解析路径 + DOCTYPE/ENTITY 拒绝 | 普通 XML | XXE 内联/外部实体 | 单元 | PASS |
| 限流 | 进程内滑动窗口 | 各入口 429 语义 | 突发、窗口恢复 | 进程内 ASGI | PASS（多实例 PARTIAL） |
| 备份/恢复 | 原子写 + 校验 + 回滚副本 | 真实备份/恢复 | 覆盖拒绝/未来版本拒绝/崩溃后一致性 | 真实子进程 | PASS |
| 健康/就绪 | `/healthz` 存活、`/ready` 依赖 | 200/503 | 不泄露路径/令牌 | 进程内 ASGI | PASS（容器未验） |
| 容器非 root/特权 | USER + cap_drop + no-new-privileges | 静态契约 | 静态检查无 777/额外特权 | **未执行** | BLOCKED |
| 真实 SMP CLI | supervisor/WS 协议 | 替身 CLI 握手/重连 | — | **未执行** | BLOCKED |
| 真实 IM | Telegram/WeCom/WhatsApp 编解码 | 本机 webhook 仿真 | 签名/重放/XXE | **未执行（无真实平台）** | BLOCKED |
| 真实模型 API | provider registry | 替身 Provider/故障转移 | — | **未执行（无密钥/外网）** | BLOCKED |
| 反向代理/HTTPS | Origin 主机比较/Secure 判定 | 单元 | 跨站拒绝 | **未执行** | BLOCKED |

---

## 6. 安全扫描结果

> 原则：扫描器结果不当作「代码安全审计通过」；工具缺失不记为 PASS。

| 工具 | 版本 | 范围 | 结果 | 限制/排除 |
|---|---|---|---|---|
| pip-audit | 2.10.1 | `studio/requirements.txt`（旧钉版与现钉版各一次） | 旧版：**26 条已知漏洞 / 2 个包**（cryptography 44.0.0 共 12 条，starlette 0.41.3 共 14 条，含重复解析路径）；现版：**0 条** | 只覆盖 Python 依赖 advisory；不含镜像内 OS 包；数据库快照时点为 2026-12-08 |
| Bandit | 1.8.6 | `studio/app` 全部 `.py`（含自检） | 180 条：**HIGH 1 / MEDIUM 48 / LOW 131**；唯一 HIGH 是 `selftest_bridge.py:614` 的测试用 SHA1 fixture；MEDIUM 主要为 `database.py` 的 B608（33 处）与自检中的 `0.0.0.0`/chmod；无生产 HIGH | B608 已逐处核查：字段名来自白名单元组 `*_FIELDS`，值全部 `?` 参数化；测试夹具中的假凭证为 B105/B106 |
| Ruff | 0.17.6 | `studio/app` | 3261 条（以 UP006 1905、UP045 550、UP035 236 等风格现代化为主；F401 69、F811 1；**无 F821/E9**） | F811 为 `workflow_admin.py:436` 同名的两个 FastAPI handler（路由各自注册，仅产生重复 operationId），列入待办；风格债不改变运行时语义 |
| Semgrep | 1.136.0 | `--config auto`，74 个 git 跟踪文件、201 条规则 | 11 条：insecure-file-permissions ×5（`bot_supervisor.py` 4、`config.py` 1）、SHA1 ×3（`im_codecs.py` 2 + 测试 1）、CBC 无 AEAD ×2（企业微信协议）、`use-defused-xml` ×1；另 **selftest.py 上 3 条规则超时** | 企业微信 SHA1/AES-CBC 是平台协议常量，且验签在解密前用 `hmac.compare_digest`；XML 只有一条解析路径并在解析前拒绝 DOCTYPE/ENTITY（本轮补 3 条测试）；文件权限为 0700/0755 且目录需执行位。均为「已补偿/可接受」，但**不记作扫描 PASS** |
| Gitleaks | 8.30.1 | `gitleaks dir studio` | 9 条 `generic-api-key`：`security/opaque_invite_vectors.json` 2 条（确定性测试向量，`example.invalid`）、自检 fixture 7 条 | 未扫描 git 历史；未发现生产密钥形状命中 |
| npm audit | npm 11.20.0 | `console/package-lock.json`（含 dev） | 0 条（low/moderate/high/critical 全 0） | 只覆盖 JS 依赖 |
| Trivy | 未安装 | 容器镜像 | **未执行（BLOCKED）** | 无 Docker 运行时，无法构建镜像 |
| qodersec (SAST) | 未使用 | — | 未执行 | 以 Bandit/Semgrep 代替，不声称等价 |

- 明确未扫描：镜像内 OS 包、容器运行时配置的实际效果、`.env` 真实值、git 历史、
  真实外部服务、动态渗透测试。
- 前端测试套件与 Lint 仍未配置（`tsc --noEmit` RC 0，`vite build` 在第一轮已通过），
  本轮未把类型检查当作前端测试。

---

## 7. 生产部署准备度（17 项）

| # | 项目 | 状态 | 证据/原因 |
|---|---|---|---|
| 1 | Docker Build | **BLOCKED** | 本机无 docker/podman/nerdctl；仅静态契约 |
| 2 | Docker Compose Config | **BLOCKED**（静态 PARTIAL） | compose YAML 与安全项静态断言通过；`docker compose config` 未执行 |
| 3 | Non-root Runtime | **BLOCKED** | `USER popopx` 已声明；容器内实际 UID/写权限未验证 |
| 4 | Volume Persistence | **BLOCKED** | 命名卷已声明；属主迁移与重启持久化未验证 |
| 5 | SQLite WAL | **PASS** | 真实 DB：WAL 开启、读不阻塞写、并发写、崩溃后一致性 |
| 6 | Healthcheck | **PARTIAL** | `/healthz`/`/ready` 语义进程内验证；镜像 `HEALTHCHECK` 指令未在容器执行 |
| 7 | Restart | **PARTIAL** | supervisor 指数退避重连用替身 CLI 验证；systemd/launchd/Docker 重启未实测 |
| 8 | Backup | **PASS（本地）** | 真实子进程、0600、原子、保留、校验；未在容器卷验证 |
| 9 | Restore | **PASS（本地）** | 回滚副本、版本拒绝、互斥；未在容器卷验证 |
| 10 | Upgrade | **PARTIAL** | 数据库 12→15 与历史库升级已测；应用版本升级（v1.1.0→当前）未做端到端演练 |
| 11 | Rollback | **PARTIAL** | 迁移失败回滚、备份恢复已测；发布级回滚未演练 |
| 12 | Reverse Proxy | **BLOCKED** | 未部署 nginx/Caddy；Origin/Host 逻辑仅单元级 |
| 13 | HTTPS Cookie | **PARTIAL** | `Secure` 判定与 HTTPS 断言通过；真实 TLS 终止未测 |
| 14 | WebSocket | **PARTIAL** | 帧编解码/断线重连（替身）通过；真实 CLI WS 与原版协议未联调；入站 WS 为 N/A |
| 15 | 真实 SMP CLI | **BLOCKED** | 无真实 `popopx-cli` 二进制与 SMP 网络；仅替身进程 |
| 16 | 真实 IM | **BLOCKED** | 无 Telegram/企业微信/WhatsApp 真实凭据与公网回调 |
| 17 | 真实模型 API | **BLOCKED** | 无真实 Provider 密钥；故障转移仅替身验证 |

---

## 8. 最终评级

**STAGING READY**

理由（只依据本轮证据）：

- 代码、测试与安全边界达到可部署预发布环境做真实集成验证的水平：
  12941 条断言全绿（升级后的钉版干净环境，RC 0）；3 个真实缺陷已修复并附回归；
  依赖审计 0 条；SAST/Secret 扫描无生产级未处置告警。
- 不能评 PRODUCTION CANDIDATE / PRODUCTION READY：**没有任何真实部署证据**——
  容器从未构建运行，反向代理/HTTPS 未部署，真实 SMP CLI、IM、模型 API 全部未联调；
  文件工具存在 TOCTOU 纵深防御缺口；限流与重放缓存为单进程语义。
- 不能评 DEVELOPMENT READY 或更低：实现不是「函数存在」级别，本轮已按攻击路径
  验证并修复了语义缺口，且本地备份/恢复、迁移、并发写等是真实文件与子进程测试。

进入 PRODUCTION CANDIDATE 的最低门槛：在预发布环境完成上表第 1–4、7、12–17 项，
并复跑本文档§5 门禁与§6 依赖审计。

---

## 9. 剩余问题（影响 + 优先级）

| # | 问题 | 影响 | 优先级 |
|---|---|---|---|
| 1 | 容器构建/运行、Compose 真校验未执行 | 无法证明非 root、卷、健康检查在容器内成立 | 高（发布阻塞，环境限制） |
| 2 | 真实 SMP CLI / IM / 模型 API 未联调 | 协议对齐与故障转移只在替身层验证 | 高（发布阻塞，外部依赖） |
| 3 | 反向代理 + HTTPS + 真实浏览器未验证 | CSRF/Secure/Host 逻辑缺少端到端证据 | 高（预发布必做） |
| 4 | 文件工具 TOCTOU 窗口（resolve→open 无 `O_NOFOLLOW`） | 已获工作区写权限的本地攻击者可极窄窗口越界读写 | 中（纵深防御；建议 dirfd + O_NOFOLLOW） |
| 5 | 限流与 nonce/审批注册表为进程内 | 多 worker/多实例下限额与重放防护失效 | 中（部署须单进程或共享存储） |
| 6 | 查询串令牌显式回退仍存在 | 运维误开即安全降级 | 中（建议下一大版本移除） |
| 7 | 前端无测试与 Lint；`lg-console.js` 仅类型检查 | UI 回归只能靠人工 | 中 |
| 8 | `workflow_admin.py:436` 同名 handler（F811） | OpenAPI operationId 重复，影响客户端生成 | 低 |
| 9 | Semgrep 在 `selftest.py` 上 3 条规则超时 | 该文件部分规则未扫描 | 低（测试文件，非产品路径） |
| 10 | Ruff 3261 条风格债 / Bandit 测试夹具告警 | 维护成本与告警噪声 | 低 |
| 11 | 应用版本升级/发布级回滚未演练 | 升级窗口的操作风险 | 中（预发布环境一并验证） |
| 12 | 审计日志无长期保留/轮转策略验证 | 取证窗口受磁盘策略影响 | 低 |

---

## 附录 A：本轮发现并修复的缺陷（A/B 证据）

| 缺陷 | 修复前行为（A/B 复现） | 修复 | 回归测试 |
|---|---|---|---|
| A2A `NonceCache` check-then-add | 并发线程可同时通过同一 nonce（16 线程复现 >1 个 True） | 锁内原子 `consume`（`a2a.py:151-187`），`decode_frame` 只认 `consume` | `a2a` 组：「并发消费同一 nonce 恰好一个成功」「其余并发消费全部判重放」「decode 走原子 consume 判重放」 |
| `resolve_checked` 缓存只缓存地址、不重验策略 | 先 `allow_loopback=True` 解析后，未授权调用命中缓存成功 | 缓存命中时重跑 `_validate_resolved`（`net_guard.py:184,215`） | `p1_hardening`：「缓存命中不放行未授权的回环目标」「显式放行的调用仍可复用缓存」 |
| 审批恢复未重验摘要 | 篡改 `state.queue[0].arguments` 后签名仍执行 `swapped.txt` | resume 前重算摘要 + `compare_digest`，不一致拒绝并消费回执（`tool_loop.py:1140-1168`） | `agent_tooling`：「审批后改参数被拒绝」「原参数不落盘」「对照写入落盘」等 9 条 |
| 依赖钉版含已知漏洞 | `pip-audit -r` 旧钉版：26 条（cryptography/starlette） | 升级 fastapi/uvicorn/cryptography（`requirements.txt`） | 新钉版 pip-audit 0 条；升级环境全量门禁 12941/39/0 RC 0 |

## 附录 B：复跑命令

```bash
# 全量门禁（钉版干净环境）
cd studio && env -u ALL_PROXY -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  -u http_proxy -u https_proxy /tmp/secreview-upg/bin/python -m app.main --self-test

# 独立分组（CI 同款）
cd studio && /tmp/secreview-upg/bin/python -m app.selftest_agent_engine
cd studio && /tmp/secreview-upg/bin/python -m app.selftest_guest

# 依赖审计（当前与旧钉版）
pip-audit -r studio/requirements.txt
git show HEAD:studio/requirements.txt > /tmp/old-requirements.txt && pip-audit -r /tmp/old-requirements.txt

# SAST / Secret / 风格
bandit -r studio/app -q -f json -o /tmp/bandit.json
ruff check studio/app --statistics
semgrep scan --config auto studio/app
gitleaks dir studio --redact
cd console && npm audit && npx tsc --noEmit
```
