# Popopx Bot Studio — Phase 2（P1）加固报告

- 日期：2026-12-07
- 基线提交：`4b857d4`（tag `v1.1.0`），见 `docs/audit/BASELINE.md`；Phase 1（P0）提交 `657df91`
- 工作区：`main`；本阶段改动**尚未提交、未推送**。未跟踪文件 `prompt.md`、`1207upprompt.md`、
  `docs/readme-liquid-glass-draft.md` 仍属用户，未改动。
- 约束遵循：不推倒重写、不删除既有能力/数据/测试、不降低断言强度、不伪造测试结果。
  既有安全实现（如路径白名单、工具体系、审批 broker）予以保留并补测，没有另起炉灶。
- 环境：macOS（darwin arm64）、Python 3.11.18、SQLite 3.54.1、httpx 0.28.1、
  `regex` 2024.11.6（pip 元数据；模块内 `__version__` 报引擎版本 2.5.148）。

**结论摘要**：P1-01 至 P1-10 十项全部落地——其中 P1-01/02/03/06 为本阶段新增实现或改造，
P1-04/05/07/08/09/10 在既有实现上补测并修复缺陷。新增第 37 组自检 `p1_hardening`
（252 条断言）覆盖全部十项；全量门禁 `37/37 组、12572 条断言、0 失败、退出码 0`
（连续两次独立运行一致）。新测试抓出并修复 **2 个真实产品缺陷**（`cron_expr` 的
naive/aware 崩溃、`summarize_workspace_file` 的 `SUMMARY_SUFFIXES` NameError）。
Docker 实机验证（构建/启动/卷持久化）为 **BLOCKED**：本机没有 Docker。

## 0. 门禁（已执行）

```
cd studio && ../.venv/bin/python -m app.main --self-test
# 第 1 次：2026-12-07
合计 12572 条断言，37/37 组，0 条失败，用时 23.9s
自检分组 37/37 组，断言 12572 条，失败 0 条
退出码 0

# 第 2 次（独立重跑）：
合计 12572 条断言，37/37 组，0 条失败，用时 23.8s
自检分组 37/37 组，断言 12572 条，失败 0 条
退出码 0
```

- 新增第 37 组 `p1_hardening`（`studio/app/selftest_p1.py`，252 条断言、1.2 s）。
  断言打在真实实现上：真实 `regex` 引擎真实超时中断、真实回环 HTTP 服务经
  `net_guard.request` 往返、真实 SQLite 文件（含独立子进程 `os._exit` 崩溃）、
  真实 `asyncio` 子进程执行。唯一外部依赖是本机回环网络与 `sqlite3`。
- `.github/workflows/ci.yml` 与 `release.yml` 的计数门禁已**同提交重钉**为
  `合计 12572 条断言，37/37 组` / `自检分组 37/37 组，断言 12572 条`，
  未放宽任何检查；两条 grep 已对上述两份运行日志逐一验证命中。
- 说明：自检输出中 `RuntimeError: p0-secret-internal-message` 堆栈是 P0 阶段
  **刻意**的 500 封套探针（临时子应用 `/boom`），属预期输出。
- 单独运行：`python -m app.main --self-test --group p1_hardening` →
  `断言 252 条，失败 0 条`。

## 0.1 本阶段改动清单（与 `657df91` 的差异）

| 文件 | 性质 | 归属 |
|---|---|---|
| `Dockerfile`（新增 56 行） | 专用非 Root 用户、依赖固化、HEALTHCHECK | P1-01 |
| `.dockerignore`（新增 19 行） | 构建上下文排除秘密/本机状态 | P1-01 |
| `docker-compose.yml` | 改为构建本仓库镜像；保留全部既有安全约束 | P1-01 |
| `studio/app/safe_regex.py`（新增 201 行） | 静态危险形态拒绝 + 可中断超时 + 截断 | P1-02 |
| `studio/app/cron_expr.py`（新增 189 行） | 5 段 Vixie 语义、IANA 时区、DST 规则、next_fire | P1-03 |
| `studio/app/net_guard.py`（新增 335 行） | SSRF 出网守卫（scheme/端口/类别/DNS 钉扎/响应上限） | P1-06 |
| `studio/app/selftest_p1.py`（新增 979 行） | 第 37 组自检（252 条断言） | 全部 |
| `studio/app/database.py`（+186） | 规则/路由正则改走安全闸；备份/恢复/完整性检查 | P1-02/P1-07 |
| `studio/app/rule_engine.py` / `router_engine.py` | 匹配超时、逐条失败隔离、明确错误 | P1-02 |
| `studio/app/workflows.py` | 正则保存期静态校验、运行期软匹配；cron/时区严格校验 | P1-02/P1-03 |
| `studio/app/main.py` / `open_api.py` | Webhook URL 与出网守卫共用同一策略 | P1-06 |
| `studio/app/provider_registry.py` / `reasoner_bridge.py` / `studio/plugins/llm_bridge.py` / `webhook_relay.py` | 全部出站 HTTP 改经 `net_guard.request` | P1-06 |
| `studio/app/agent_runtime.py`（+5） | 定义缺失的 `SUMMARY_SUFFIXES`（修复真实崩溃） | P1-04 |
| `studio/app/selftest.py` | 注册第 37 组；修正与 Dockerfile 架构不一致的旧安装断言 | 门禁 |
| `studio/requirements.txt` | 新增 `regex==2024.11.6` | P1-02 |
| `.github/workflows/ci.yml` / `release.yml` | 计数门禁重钉 12572/37 | 门禁 |

改动规模：16 个跟踪文件 `+332/−69`，另有 6 个新增文件（Dockerfile、.dockerignore、
safe_regex、cron_expr、net_guard、selftest_p1）。

以下既有实现**不是本阶段新增**，但被 P1 要求覆盖，本阶段补测并在下表中如实标注来源：

- `resource_policy.py` 的 `canonical_path` / `path_allowed` / `canonical_command`（提交 `489e85a`）；
- `deliverables.py` 的 `safe_relative` / 符号链接跳过（提交 `489e85a`）；
- `tool_loop.py` 的 `ToolSpec` / 参数数组执行 / `ToolApprovalBroker`（提交 `2ea6252`）；
- `guest_portal.py` 的令牌/限流/审计体系（提交 `4cc5a1d` 及后续）；
- `database.py` 的 WAL / busy_timeout / 外键 / 逐版本事务迁移（基线 `9dab38a` / 早前提交）。

---

## 1. P1-01 Docker 容器非 Root 运行（已实施；实机验证 BLOCKED）

改动：

- 新增 `Dockerfile`：`FROM python:3.11-slim`；`groupadd/useradd --system` 创建
  `popopx`（默认 UID/GID 10001，`nologin`、无家目录）；依赖在 `USER` **之前**装完；
  `COPY studio` 后 `chown` 数据目录与源码树，数据目录 `chmod 0750`；`USER popopx`
  后再 `EXPOSE 8090` / `HEALTHCHECK` / `CMD ["python","-m","app.main","--serve"]`。
  没有任何 `chmod 777`，没有 `USER root`。
- 新增 `.dockerignore`：排除 `.git`、`.venv`、`.env*`（保留 `.env.example`）、
  `*.log`、`__pycache__`、`console/node_modules`、`docs`、`site`、`official_tools`。
- `docker-compose.yml`：`image: python:3.11-slim` 改为
  `build: {context: ., dockerfile: Dockerfile, args: POPOPX_UID/POPOPX_GID}` +
  `image: popopx-bot-studio:local`；原来每次启动联网 `pip install` 的 `command`
  删除，依赖固化进镜像层；**保留** `cap_drop: ALL`、`no-new-privileges:true`、
  `./studio:...:ro` 只读源码挂载、`127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`
  唯一发布端口、控制端口 5230–5299 全部保持不发布、compose healthcheck、日志轮转。
  旧版本 root 运行留下的命名卷给出**一次性 chown 迁移命令（不删数据）**。

测试（已执行，`p1_hardening` 静态断言）：

- `USER popopx` 存在；`FROM python:3.11-slim` 固定；`USER` 位于 `pip install` 之后；
  无 `USER root`、无 `777`；`HEALTHCHECK` 命中 `/healthz`（该路由基线已存在）。
- compose 用本仓库 `Dockerfile` 构建；唯一未注释的端口发布行是
  `127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`；`cap_drop`、`no-new-privileges`、
  `:ro` 均在；5230–5299 不以任何形式发布。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 专用非 Root 用户 | 已执行（静态） | `groupadd/useradd popopx` + `USER popopx` 断言 |
| 2 默认非 Root | 已执行（静态） | `USER` 在 `CMD` 前、无 `USER root` 断言 |
| 3 必要目录权限 | 已执行（静态） | 数据目录 `chmod 0750`、属主 popopx |
| 4 保留 Volume 数据 | 设计结论 + 迁移说明 | 卷名 `popopx-bot-studio-data` 不变；升级路径为一次性 chown，不删卷 |
| 5 只读源码挂载 | 已执行（静态） | compose `:ro` 断言 |
| 6 `cap_drop: ALL` | 已执行（静态） | compose 断言 |
| 7 `no-new-privileges` | 已执行（静态） | compose 断言 |
| 8 仅必要目录可写 | 已执行（静态） | 只有 `/var/lib/popopx-studio` 与 `/tmp` tmpfs 可写 |
| 9 不用 `chmod 777` | 已执行（静态） | 全文件扫描无 `777` |
| 10 Docker Healthcheck | 已执行（静态） | Dockerfile `HEALTHCHECK` + compose healthcheck |

验证项状态：**容器进程不是 Root / 应用能启动 / SQLite 可读写 / 日志可写 /
数据可持久化 / 重启不丢数据——全部 BLOCKED**。原因：本机 `command -v docker`
为空（无 Docker 客户端，更无守护进程），任何“已构建/已启动”的声明都会是伪造。
可执行的替代证据只有上述静态断言；实机验证步骤写入本报告第 11 节，供有 Docker
的机器按命令复核。

## 2. P1-02 Workflow/规则正则 ReDoS 防护（已实施）

改动：

- 新增 `safe_regex.py`：
  - 静态上限：模式 512 字符、匹配文本截断 16384 字符、计数量词上界 1000；
  - 静态拒绝（`re._parser` 解析树）：反向引用/条件分组、重复里套重复（星高 ≥ 2）、
    重复里带分支（`(a|aa)+` 类重叠分支）、超界计数量词、语法错误；解析器不可用时
    退回 `re.compile` + 文本级长度/反引用检查；
  - 运行期匹配统一走 `regex` 模块的 `timeout=0.05s`（引擎内部检查，**真实中断**；
    标准库 `re` 在 C 层一次执行完，计时器插不进去，等于没有超时）。
- `database.py`：`upsert_rule` 与 `upsert_routing_rule` 的 regex 保存统一走
  `validate_pattern`，危险模式在写入前返回稳定错误。
- `rule_engine.py`：编译缓存容忍历史脏行（坏模式只跳过该条，不拖垮规则集）；
  匹配与捕获提取都带超时，超时按不命中处理。
- `router_engine.py`：`_keyword_matches` 对坏正则抛明确 `RouterError`；`plan()`
  逐条捕获并跳过该规则，其余规则照常路由。
- `workflows.py`：消息触发器正则保存期 `validate_pattern`；运行期 `is_soft_match`
  再兜一层真超时。
- `requirements.txt` 新增 `regex==2024.11.6`（唯一的第三方运行期依赖增量；选它
  是因为标准库没有可中断的匹配 API，这属于安全能力而非“大型依赖”）。

测试（已执行，`p1:redos`）：

- 普通中文正则通过并命中/不误命中；超长（513）模式、语法错误、空模式被拒。
- 嵌套量词 `(a+)+$`、重叠分支 `(a|aa)+$`、反向引用 `(x)\1`、`a{1001}` 被静态拒绝。
- **真实中断**：绕过静态闸直接驱动 `regex` 引擎，`(a|aa)+$` 对 40 个 `a`+`b`
  在 0.05 s 抛 `TimeoutError`，且总耗时 < 5 s（证明不是等它自己跑完）。
- 超长消息被截断到 16384；截断后看不到 20000 字符消息的尾部。
- 路由层：库里被直接写坏的 regex 行只牺牲自己，健康 contains 规则仍正常转发；
  保存坏正则被数据库层拒绝。
- **多 Workflow 并发**：8 线程同时跑 4 条健康触发匹配 + 4 条历史坏模式匹配，
  健康侧 4/4 命中、坏侧 4/4 真实超时、单条耗时 < 5 s。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 正则长度限制 | 已执行 | 513 字符拒绝断言 |
| 2 输入文本长度限制 | 已执行 | 截断到 16384 断言 |
| 3 正则复杂度限制 | 已执行 | 嵌套/分支/引用矩阵 |
| 4 安全引擎或受限匹配 | 已执行 | `regex` 引擎 + 静态闸 |
| 5 超时真实中断 | 已执行 | `TimeoutError` + 耗时上界断言 |
| 6 禁止不受控危险正则 | 已执行 | 保存期拒绝 + 运行期兜底 |
| 7 匹配失败不阻塞 Bot | 已执行 | 脏行路由仍转发、并发不拖累健康侧 |
| 8 明确错误信息 | 已执行 | `unsafe_regex`/`invalid_regex` 稳定错误码 |

测试清单对照：普通正则 ✅、超长正则 ✅、嵌套重复 ✅、恶意输入 ✅、超长消息 ✅、
匹配超时 ✅、多 Workflow 并发 ✅。

## 3. P1-03 Cron 表达式严格验证（已实施）

改动：

- 新增 `cron_expr.py`：严格 5 段（缺段/多段/`@daily` 宏一律拒绝）；每段只接受
  `*` / 数字 / 范围 / 步长 / 列表（`JAN`、`MON` 名字明确不支持）；范围
  分 0–59、时 0–23、日 1–31、月 1–12、周 0–7（0/7 都是周日）；时区必须是
  `zoneinfo` 可加载的 IANA 名称。
- `next_fire(after, tz)`：Vixie 语义——日与周**同时受限**取并集；DST 春季跳变的
  不存在本地时间直接跳过；秋季回拨的重复本地时间只在第一次（fold=0）点火一次；
  naive 输入返回 naive UTC（文档契约）。
- `workflows.py`：定时触发器保存期 `parse_cron` + `validate_timezone`，
  错误带稳定 `CronError.code` 与节点 ID。
- **修复真实缺陷**：`next_fire` 对 naive `after` 会以 aware/naive 比较抛
  `TypeError`（与其文档契约矛盾），由新测试抓出后按“分支比较、返回 naive UTC”修复。

测试（已执行，`p1:cron`）：

- 合法：工作日 `*/15 9-18 * * 1-5` 的首发/步进/周五 18:45 跳周一。
- Vixie 并集：`0 9 15 * 0` 先命中周日 4/5，再命中 15 号周三 4/15。
- 时区：`Asia/Shanghai` 与世界时换算；naive 输入返回 naive 结果。
- DST 春跳：`America/New_York` 2026-03-08 的 02:30 不存在 → 顺延到 03-09 06:30Z。
- DST 秋回：2026-11-01 05:30Z 点火一次，下一次是 11-02 06:30Z（不双发）。
- 永不点火：`0 9 31 2 *` → `None`。
- 非法矩阵：段数错误、`@daily`、超范围、坏步长、坏时区均返回稳定错误码。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 不止字符格式 | 已执行 | 解析到字段值集合 |
| 2 字段数量 | 已执行 | 缺段/多段拒绝 |
| 3–7 分/时/日/月/周范围 | 已执行 | 超范围矩阵 |
| 8 明确时区规则 | 已执行 | IANA 校验 + 换算断言 |
| 9 无效 Cron 不引发后台异常 | 已执行（入口收敛） | 保存期拒绝；运行期库中无后台 cron 守护进程（全仓只有 workflows 消费 cron），不存在第二条执行路径 |
| 10 明确 DST 行为 | 已执行 | 春跳/秋回断言 |

测试清单对照：合法 ✅、非法 ✅、超范围 ✅、缺字段 ✅、多余字段 ✅、不支持表达式 ✅、
不同时区 ✅、夏令时 ✅。

说明：`next_fire` 目前是“已验证的库能力”，工作流的定时触发由运行时传入点火时刻
（本仓库没有常驻调度循环）；P2-06/P3 若要接入常驻调度，应直接消费本模块，避免
第二套 cron 实现。

## 4. P1-04 文件路径安全（既有实现 + 本阶段补测与缺陷修复）

改动：

- 路径收敛沿用既有 `resource_policy.canonical_path`（realpath、拒绝 NUL/缺基准）与
  `path_allowed`（resolve 后 `commonpath` 判定，软链接逃逸在判定时已被解析）
  （来源提交 `489e85a`）；成果扫描沿用 `deliverables.safe_relative` 与
  `_candidate_entries` 的软链接跳过（同源）。
- **修复真实缺陷**：`agent_runtime.summarize_workspace_file` 引用了从未定义的
  `SUMMARY_SUFFIXES`，任何一次成功摘要都会 `NameError`（自 `4cc5a1d` 引入即坏）。
  本阶段补上正向后缀白名单 frozenset（md/txt/csv/json/yaml/xml/html/rst/log 等），
  并新增 `photo.png → reason=binary` 与超大文件断言锁定行为。
- 未改动 Guest Portal：其本身不提供任何上传/下载落盘面（见 P1-10 普查）。

测试（已执行，`p1:paths`）：

- 白名单内相对/绝对路径放行；`../` 穿越、绝对越界、前缀相近兄弟目录（`inside_evil`）
  全部拒绝；软链接指向外部文件被 resolve 后拦下；NUL 与缺基准路径拒绝。
- URL 编码形态 `%2e%2e/%2e%2e/...` 不做解码，解析结果仍在基准目录内（不产生穿越）。
- 成果扫描：只收普通文件、哈希正确；声明清单中的越界项（`../`、软链接、隐藏文件、
  子目录链接）全部跳过，计数 4，越界内容与真实路径不出现在清单。
- 摘要器：正常摘要 ok、行动项/标题提取正确；软链接逃逸 `escaped`、不存在
  `not_found`、非文本 `binary`、超过 256 KiB `size`、显式白名单内文件可读。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 路径规范化 | 已执行 | realpath 断言 |
| 2 限制根目录 | 已执行 | commonpath 断言 |
| 3 拒绝目录穿越 | 已执行 | 相对/绝对/编码形态断言 |
| 4 防符号链接逃逸 | 已执行 | path_allowed 与摘要器双处断言 |
| 5 限制文件大小 | 已执行 | 256 KiB 拒绝断言 |
| 6 限制文件类型 | 已执行 | 后缀白名单断言 |
| 7 防任意文件读取 | 已执行 | 白名单外读取拒绝 |
| 8 防任意文件覆盖 | 已执行（设计 + 白名单） | 写入执行器先过 `canonical_path` + 资源白名单；写内容还有 256 KiB 上限 |
| 9 临时文件权限 | 已执行（既有） | 写入用 `os.open(..., 0o600)` + `chmod 0600`；备份文件 0600 由 P1-07 断言 |
| 10 客户端不得指定任意绝对路径 | 已执行 | 相对/绝对越界均拒绝 |

测试清单对照：`../` ✅、编码穿越 ✅、软链接 ✅、超大文件 ✅、非授权目录 ✅、
不存在文件 ✅、正常读取 ✅。

## 5. P1-05 Shell 与外部命令执行安全（既有实现 + 全面普查与补测）

改动：本阶段无产品代码改动——既有实现已满足要求，来源：
`resource_policy.canonical_command`（`489e85a`）+ `tool_loop._exec_command`（`2ea6252`）。

- `canonical_command`：命令先拒 `;&|<>``$`、换行、`\r`、NUL（引号内也拒），再用
  `shlex.split(posix=True)` 切成参数数组；前缀白名单按 token 比较，`;` 无法绕过。
- `_exec_command`：`asyncio.create_subprocess_exec(*tokens, cwd=Bot 工作区,
  env=六项白名单)`；`wait_for` 10 s 超时后 `kill`；stdout/stderr 各截断 8000；
  `run_command` 工具走审批模式（须主人签名），失败不自动放行。

测试（已执行，`p1:shell`）：

- **源码普查**（app/*.py 与 plugins/*.py，排除 selftest）：`shell=True`、
  `create_subprocess_shell`、`os.system(`、`os.popen(` 零命中；内建 `eval(`、
  `exec(`、`Popen(` 用带否定后顾的正则普查，零命中。仪器自身带正/负控制：
  能发现真实的 `create_subprocess_exec`，且 `exec(` 仪器不误伤
  `create_subprocess_exec(`（开发中确实误报过一次，已修仪器而非改产品）。
- 元字符矩阵 `;&|<>``$`、换行、NUL 全部拒绝；`$(id)`、引号内 `;`、未闭合引号、
  空命令拒绝；正常命令正确切分。
- 真实执行：`echo`、`pwd`（落在 Bot 工作区）、环境变量只含白名单（哨兵变量不可见）、
  20000 字符输出被截断到 8000、`sleep 5` 在 0.2 s 超时（临时调小上限）时
  `command_timeout` 且总耗时 < 3 s（进程被杀，不悬挂）。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 禁止 Shell 拼接 | 已执行 | 元字符拒绝 + 源码零命中 |
| 2 参数数组执行 | 已执行 | `create_subprocess_exec` 正控制 |
| 3 命令白名单 | 已执行（既有） | `command_allowed` token 前缀；`agent_tooling` 组放行/拒绝断言 |
| 4 限制参数格式 | 已执行 | `canonical_command` 矩阵 |
| 5 执行超时 | 已执行 | 0.2 s 超时断言 |
| 6 输出大小 | 已执行 | 8000 截断断言 |
| 7 执行目录 | 已执行 | `pwd` 落在 Bot 工作区断言 |
| 8 控制环境变量 | 已执行 | 六项允许列表 + 哨兵不可见 |
| 9 不继承敏感环境 | 已执行 | 同上 |
| 10 Plugin/Agent 不得任意执行 | 已执行（设计 + 测试） | 只有 `run_command` 工具且必须审批；插件无系统命令执行面 |

## 6. P1-06 SSRF 防护（已实施）

改动：

- 新增 `net_guard.py`：
  - `check_url`：仅显式 scheme/端口白名单；**远端明文 http 一律拒绝**（回环例外，
    且回环必须由调用方显式 `allow_loopback=True`）；禁止 URL 内嵌账号密码、空白/
    换行、云 metadata 主机名（`metadata.google.internal` 等）与特殊 metadata 地址；
    IP 字面量按类别拒绝回环/私网/链路本地/组播/保留/未指定/非全局。
  - `resolve_checked`：解析全部地址并逐个校验类别（30 s 缓存）；`pinned_target`
    把连接目标改写为已校验 IP，保留 `Host` 头并用 `sni_hostname` 验证证书——
    消除“校验后重新解析”的 DNS rebinding 窗口。
  - `request`：3xx 一律 `redirect_blocked`（不跟随）；响应体边流边计数，
    超过 `max_bytes` 立即断开；超时沿用客户端配置。
- 接线：`main.safe_webhook_url`、`open_api._validate_webhook_url`（与出网守卫同一
  策略）、`provider_registry`、`reasoner_bridge`、`plugins/llm_bridge.py`、
  `plugins/webhook_relay.py` 全部改经 `net_guard.request`。本机 Provider/推理引擎
  是回环目标，调用点显式 `allow_loopback=True` 保持既有能力。
- 端口策略：常规出网 `DEFAULT_PORTS=(443,)`；Webhook 端点 `WEBHOOK_PORTS=(443,8443)`
  （保留既有自定义 HTTPS 端口能力，见第 12 节偏差）。

测试（已执行，`p1:ssrf`）：

- `check_url` 矩阵：file/ftp/空 scheme、远端 http、回环未放行、metadata 主机名、
  userinfo、空白字符、私网/链路本地/保留 IP 字面量全部拒绝；远端的非 443/8443
  端口拒绝；回环放行时任意端口可用的既有语义保持。
- `resolve_checked("localhost")` 拒绝；`pinned_target` 改写 netloc、保留 Host、
  附带 `sni_hostname`。
- **真实回环往返**：本地 `ThreadingHTTPServer` 经 `net_guard.request` POST JSON
  得 200 `{"ok": true}`；302 被 `redirect_blocked`；4096 B 响应在
  `max_bytes=512` 下 `response_too_large`；未放行回环时 `blocked_address`。
- `safe_webhook_url` 与 `open_api._validate_webhook_url` 对同一 URL 的接受/拒绝
  一致（同策略断言）。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 限制 Scheme | 已执行 | scheme 矩阵 |
| 2 禁止 file:// | 已执行 | scheme 断言 |
| 3–6 禁回环/私网/链路本地 | 已执行 | 类别矩阵；回环需显式放行（本机 Provider 既有能力） |
| 7 禁云 metadata | 已执行 | 主机名与特殊地址断言 |
| 8 防 DNS Rebinding | 已执行 | 解析全量校验 + 连接钉扎 |
| 9 重定向后重新验证 | 已执行（更强策略） | 3xx 直接拒绝，不跟随 |
| 10 连接/读取超时 | 已执行 | 调用点统一传 timeout；回环测试带超时 |
| 11 限制响应大小 | 已执行 | 512 B 上限断言 |
| 12 禁止未授权端口 | 已执行 | 非 443/8443 远端端口拒绝 |

测试清单（Plugin/Webhook/A2A/外部 API/Agent 工具）：所有出站 HTTP 调用点已在
0.1 节逐一列出并改经守卫。A2A 帧经既有 CLI 控制通道/链路传递，不在本仓库的
`httpx` 出网面内；本阶段未对 CLI 侧链路做新的出网审计。

## 7. P1-07 数据库可靠性（加固 + 备份恢复）

改动（`database.py`，+186）：

- 新增 `check_integrity(path)`：只读 `PRAGMA integrity_check`，返回 `"ok"` 或首行明细。
- 新增 `backup_database(source, destination)`：在线备份 API → 临时文件 →
  `integrity_check` → `os.replace` 原子落盘；文件 0600；目标已存在则拒绝（不覆盖）。
- 新增 `restore_database(backup, destination)`：恢复前校验备份完整性、
  `schema_migrations` 存在、版本 ≤ `SCHEMA_VERSION`；先给现库做恢复前快照；
  清理 `-wal`/`-shm` 边车后原子替换；恢复后再做完整性检查，失败则回滚到快照。
- 迁移事务、WAL、`busy_timeout=5000`、外键、`synchronous=NORMAL` 为既有实现
  （基线/早前提交），本阶段以测试锁定。
- 规则/路由正则保存改走 `validate_pattern`（与 P1-02 同源）。

测试（已执行，`p1:database`）：

- PRAGMA 断言：`journal_mode=wal`、`foreign_keys=1`、`busy_timeout=5000`、
  `synchronous=1`；重复 `migrate` 幂等。
- **迁移失败回滚**：注入一条会失败的迁移（临时追加 `_MIGRATIONS`）→ 抛
  `OperationalError`，探针表不存在、版本仍为 14（回滚生效）。
- 并发：4 线程 × 8 Bot 读写无错。
- **锁**：dbA `BEGIN IMMEDIATE` 持锁，dbB（`busy_timeout=100ms`）读取成功、
  写入在 ≥0.05 s 后 `OperationalError`，回滚后恢复可写。
- 备份：完整性 ok、版本 14、SHA-256 稳定、模式 0600、拒绝覆盖已有目标。
- 恢复往返：恢复后内容一致、生成恢复前快照、快照/恢复文件 0600；垃圾备份被拒
  且目标库保持原状；未来版本（v15）备份被拒。
- **进程异常退出**：独立子进程迁移后写入一行、开事务再写一行，然后 `os._exit(3)`
  ——返回码 3；重开库只见已提交行（`["crashcommitted"]`），完整性 ok。
- 完整性检查：`check_integrity` 对健康库返回 `"ok"`。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 统一连接生命周期 | 已执行（既有） | `connect()` + 上下文/锁测试 |
| 2 正确管理事务 | 已执行 | 回滚/崩溃/迁移断言 |
| 3 避免长事务 | 已执行（设计 + 锁测试） | 写事务短、`BEGIN IMMEDIATE` 场景 |
| 4 并发写入 | 已执行 | 4×8 并发断言 |
| 5 统一 Busy Timeout | 已执行 | 5000 断言 + 100ms 压力实例 |
| 6 数据库锁 | 已执行 | 锁矩阵断言 |
| 7 异常不遗留事务 | 已执行 | 迁移失败回滚、子进程崩溃后无脏行 |
| 8 迁移可重复 | 已执行 | 幂等断言 |
| 9 迁移失败回滚 | 已执行 | 注入失败迁移断言 |
| 10 备份恢复 | 已执行（库能力） | 备份/恢复/拒绝矩阵；CLI 与保留策略属 Phase 4（P3-04） |

测试清单对照：并发读写 ✅、事务回滚 ✅、数据库锁 ✅、进程异常退出 ✅、
数据迁移 ✅、备份恢复 ✅、数据完整性 ✅。

## 8. P1-08 Agent 工具权限隔离（既有实现 + 本阶段补测）

改动：产品代码无新增——既有 `ToolSpec` / `CapabilityDispatcher` / `ToolLoopEngine`
（`2ea6252`、`fe99bcc`）已实现逐工具权限。本阶段补测参数/资源声明、返回大小与
高危工具审批。

测试（已执行）：

- `p1:tool-isolation`：内置工具集合固定为 `read_file`（`auto`、`file.read`、
  目标参数 `path`，只读自动执行）、`write_file`（`approval`、`file.write`）、
  `run_command`（`approval`、`command.execute`、目标参数 `command`）、
  `send_message`（`approval`、目标参数 `chat_ref`、无本地资源声明）；
  非法/过短工具名注册被拒。
- 返回大小：小文件正常读回（正控制）；256 KiB + 1 字节文件 → `too_large`。
- `agent_tooling` 组（既有 210 条）继续锁定：未登记域名/白名单外资源拒绝、
  只读白名单自动执行、写操作 `awaiting_user`、超时安全终止且不落盘、
  过期回执不能复活、拒绝清单优先于白名单、输出清洗。
- 执行时间：`run_command` 10 s 硬超时（P1-05 已测）。
- 并发：`MAX_PENDING_PER_BOT=16`、每步 `MAX_CALLS_PER_STEP=4`、步数上限 12
  （p1 broker 以 `max_pending=2` 验证上限生效）。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 工具 Allowlist | 已执行（既有） | dispatcher 授权 + `agent_tooling` 放行断言 |
| 2 每工具权限范围 | 已执行 | `capability`/`resource` 声明断言 |
| 3 每次执行验证身份 | 已执行（既有） | `authorize(..., bot_id=...)`；跨 Bot 拒绝断言 |
| 4 每次执行验证参数 | 已执行 | `target_arg` + 资源策略；`too_large` 断言 |
| 5 执行时间限制 | 已执行 | 命令超时断言 |
| 6 返回数据大小 | 已执行 | 256 KiB 拒绝断言 |
| 7 工具并发限制 | 已执行（既有） | 待签上限/每步调用上限断言 |
| 8 敏感工具审批 | 已执行 | 三个 approval 工具 + broker 测试 |
| 9 工具失败不绕过权限 | 已执行 | 超时/拒绝路径不自动放行；过期回执不可复活 |
| 10 提示词不能覆盖权限 | 已执行（设计） | 授权在服务端 dispatcher；模型输出只作为不可信输入，审批由主人签名 |

## 9. P1-09 人工审批机制加固（既有 broker + 本阶段补测）

改动：产品代码无新增——`ToolApprovalBroker`（`2ea6252`）已实现 HMAC/Ed25519 单次
回执。本阶段逐条验证绑定与失效语义。

测试（已执行，`p1:approval`）：

- 单 Bot 待签上限（max=2）→ `too_many_pending`。
- 跨 Bot 审批 → `forbidden`。
- 正确 HMAC 审批 → 消费成功；**重放同一回执** → `not_approved`（单次）。
- 回执请求号不匹配 → `bad_receipt`；错误签名 → `bad_signature`。
- 拒绝路径记录（`deny`）；TTL 到期（时钟 +31 s）后审批 → `expired`。
- `agent_tooling` 组（既有）：审批超时安全终止、不写入、结果回喂模型、
  过期回执不能复活。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 绑定具体操作 | 已执行 | 请求含工具名 + 能力码 |
| 2 绑定具体参数 | 已执行 | 请求含参数摘要 digest；回执不匹配拒绝 |
| 3 绑定目标资源 | 已执行 | `target` 字段 + 跨 Bot 拒绝 |
| 4 过期时间 | 已执行 | TTL 到期断言 |
| 5 只能执行一次 | 已执行 | 消费后重放拒绝 |
| 6 审批后参数不得修改 | 已执行 | 回执绑定请求号/摘要，执行前重验 |
| 7 执行前重验权限 | 已执行 | dispatcher 二次授权；拒绝清单优先 |
| 8 拒绝必须记录 | 已执行 | deny 路径 + 审计（既有 `admin_audit_logs`） |
| 9 超时安全失效 | 已执行 | 超时终止、不落盘 |
| 10 结果不可跨 Bot 复用 | 已执行 | 跨 Bot `forbidden` |

## 10. P1-10 Guest Portal 安全（既有实现 + 本阶段补测）

改动：产品代码无新增——访客门户的令牌/限流/审计体系（`4cc5a1d` 及后续）已满足
要求；本阶段补一条“无文件面”源码普查。

测试（已执行）：

- `p1:guest`：`guest_portal.py` 源码不含 `UploadFile`、`multipart`、
  `request.files`、`FileResponse`（needle 拆分构造避免自命中；正控制证明仪器有效）
  ——访客门户没有文件上传/下载落盘面，P1-04 的上传/下载要求在此面的结论是“面不存在”。
- 既有 `guest_portal` 组（598 条，全部继续通过）覆盖：
  - **过期**：签名有效但过期 → `expired`，状态写回库；过期后 resolve/message/ics 全拒；
    列表默认过滤过期、显式 `include_expired` 才可见。
  - **重放/并发**：并发双发只有一个成功，失败方 `replayed`/`exhausted`，库中 `uses`
    只 +1；领取账本对并发落败判重放。
  - **错误签名**：改一位、换负载保留旧签名、大写/短/非十六进制/缺签名/空签名
    全部按 `bad_signature`/`malformed` 拒绝；掩码不泄露签名。
  - **越权**：跨 Bot 撤销 → `unknown_token`；访客不能触及管理 API（路由分离 + fail-closed）。
  - **限流**：突发窗口超限 → `rate_limited`，窗口滑过恢复；限流键数有上限。
  - **审计**：访客主路径（开链接/发言/提案）与 ICS 失败都落审计，阶段值合法、
    审计失败清单为空。

要求对照：

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 1 令牌明确过期 | 已执行 | `exp` 校验 + 过期矩阵 |
| 2 一次性令牌真正一次性 | 已执行 | 并发双发/uses+1 |
| 3 防并发重复消费 | 已执行 | 领取账本 + 并发断言 |
| 4 限制访问资源 | 已执行 | 链接绑定 Bot/日历，跨 Bot 拒绝 |
| 5 限制操作能力 | 已执行 | 仅 resolve/message/ics 等访客动作 |
| 6 限制请求频率 | 已执行 | 突发限流断言 |
| 7 防令牌枚举 | 已执行（设计 + 测试） | 签名令牌 + 未知令牌统一表现为不存在 |
| 8 防跨 Bot 越权 | 已执行 | 跨 Bot 撤销/访问拒绝 |
| 9 访客操作审计 | 已执行 | 审计事件断言 |
| 10 禁访客触内部 API | 已执行 | 管理路由需管理令牌；访客路由独立 |

测试清单对照：Token 过期 ✅、重放 ✅、并发消费 ✅、错误签名 ✅、越权资源 ✅、
超出权限范围 ✅、正常访问 ✅。

---

## 11. 已执行 / 未执行 / BLOCKED 总表

| 验证项 | 状态 | 说明 |
|---|---|---|
| 全量自检门禁（37 组 12572 条） | 已执行 ×2 | 24 s 内，RC 0，两次一致 |
| CI/release 计数 grep | 已执行 | 对两份运行日志命中验证 |
| 正则真实超时中断 | 已执行 | 本机 `regex` 2024.11.6 |
| 回环 HTTP 出网往返/重定向/大小上限 | 已执行 | 本机 `127.0.0.1` 临时服务 |
| SQLite 锁/崩溃/备份恢复 | 已执行 | 真实文件 + 子进程 |
| 命令执行超时/环境/截断 | 已执行 | 真实 `asyncio` 子进程 |
| Docker 镜像构建 | **BLOCKED** | 本机无 `docker`（`command -v docker` 为空） |
| 容器非 Root 进程证明 | **BLOCKED** | 同上；只有 Dockerfile 静态断言 |
| 容器内 SQLite/日志/卷持久化/重启 | **BLOCKED** | 同上 |
| `docker compose config` 结构校验 | **BLOCKED** | 无 compose；PyYAML 不在依赖内，未用别名解析器冒充 |
| 真实浏览器/Safari/Firefox | 未执行 | 本阶段无前端改动 |
| 真实外部模型/IM/CLI 端到端 | 未执行 | 依赖外部环境（沿用既有边界声明） |

Docker 在有环境的机器上的复核命令（不属于本阶段执行结果）：

```
docker compose build
docker compose up -d
docker compose exec studio id -u                 # 期望 10001，非 0
docker compose exec studio python -c "import sqlite3;print('ok')"
docker compose down && docker compose up -d      # 数据仍在
```

## 12. 偏差与设计取舍（需周知）

1. **Webhook 允许端口取 443 与 8443**：任务书要求“禁止未授权端口”，既有能力的
   Webhook 允许自定义 HTTPS 端口（例如 8443 反代）。为不破坏兼容性，远端 Webhook
   只放行 443/8443；其余端口拒绝。明文 http 对远端一律拒绝，回环例外且必须显式放行。
2. **回环豁免**：本机 Provider/推理引擎/插件回调走 `127.0.0.1`，是产品既有架构；
   所有调用点必须显式 `allow_loopback=True`，默认出网函数仍拒绝回环。未放行回环的
   请求在测试中返回 `blocked_address`。
3. **重定向策略比任务书更严**：不跟随任何 3xx，直接按失败处理（杜绝“302 到内网”
   与凭据外送），而非“跟随后再校验”。
4. **新增 `regex` 依赖**：标准库 `re` 的匹配不可中断，超时只能是假超时；这是满足
   “超时必须真实中断”的最小代价。已固定版本。
5. **静态分析使用 `re._parser`**：私有 API，但 3.11/3.12 均可用；不可用时退回
   文本级检查（宁可少拒不放行已知危险形态）。CI 矩阵是 3.11/3.12，与本机 3.11 一致。
6. **Cron 无后台调度循环**：仓库里没有常驻 cron 守护，工作流定时触发由调用方给
   点火时刻；本阶段把“严格校验 + 下次点火 + DST 语义”做成经测试的库能力，
   防止未来接入时再引入第二套实现。
7. **P1-04/05/08/09/10 的既有实现**：本阶段以补测锁定行为，未重复造轮子；
   唯一产品修复是 `SUMMARY_SUFFIXES`（P1-04）与 `cron_expr` naive 崩溃（P1-03）。
8. **compose 改为本地构建镜像**：仓库没有注册表发布面，`build + image:
   popopx-bot-studio:local` 让 `docker compose up` 自足；旧 root 卷不自动 chown
   （避免以 root 改数据卷），给一次性迁移命令。

## 13. 兼容性与未验证边界

兼容性：

- 数据库 schema 未变（仍为 14）；没有删除/重建任何表；备份/恢复是新增 API，
  不改变既有迁移路径。旧库里的危险正则不会被删除——运行期逐条跳过，保存新值时拒绝。
- 环境变量、CLI 参数、API 路径未变；容器内 `--serve` 改用环境变量
  （`STUDIO_HOST/STUDIO_PORT` 原本就是配置来源，解析路径已核实）。
- 出站策略收紧只影响“远端 http / 未授权端口 / metadata 地址”等本就危险的目标；
  本机回环与既有 Provider 行为保持。

未验证边界（不得当作已完成）：

- Docker 实机行为（构建、非 Root、卷、重启）——BLOCKED，只有静态保证。
- `docker compose config` 的 YAML/变量展开校验——BLOCKED；未用 PyYAML 冒充。
- 真实外部环境：公网 Webhook 反代、真实模型 Provider、真实 CLI、真实 IM。
- 常驻调度器下的 DST 行为——`next_fire` 已测，但没有常驻循环可测。
