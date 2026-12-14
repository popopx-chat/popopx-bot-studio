# POPOPX Bot Studio

[English](./README.md) | 简体中文

自托管的 POPOPX Bot 工厂 + 零代码自动回复 + 消息路由 + 开发者 Open API + 插件网关。
一个进程管理任意多个 `popopx-cli` Bot 实例，全部通过本机回环 WebSocket 控制，
配套 Web 控制台（21 语种，含阿拉伯语 RTL）与离线冷备工具。

从这一版起，每个 Bot 还能开一个 **24 小时全天候替身**：端侧小模型抽意图、大模型只写话术、
日历永远等主人点确认；两个替身之间走**只交换掩码时段**的端到端加密 A2A 协商，
外部访客则用一条零安装、零注册、不留邮箱的一次性网页链接约时间。

## 30 秒开箱即用（零配置）

前提只有一个：Python 3.11+（或 Docker）。不需要 `.env`、不需要事先准备任何密钥或令牌，
也不需要外部模型和 `popopx-cli`，就能创建并跑起第一个智能体。

```bash
git clone https://github.com/popopx-chat/popopx-bot-studio.git
cd popopx-bot-studio
./scripts/quickstart.sh
```

首次启动会自动创建 `~/.popopx-studio/`（可用 `POPOPX_STUDIO_DATA_DIR` 覆盖），以 `0600`
权限生成全部密钥——`field.key`（AES-GCM 字段主密钥）、`eco.key`（PAP 生态根密钥，每个 Bot 的
Ed25519 身份由它域分离派生）与管理员令牌，**不往仓库里写任何东西**——并把 SQLite 账本迁移到
当前 **schema v17**，随后打印控制台地址和**只打印一次**的管理员令牌。打开
`http://127.0.0.1:8090/` 粘贴令牌，控制台会展示 **3 步向导**：名称与人设 → 行业模板 → 生成 Bot。
`studio/seed_templates/` 内置五套模板（`customer_support`、`knowledge_qa`、`workflow_assistant`、
`content_creator`、`ops_monitor`），每套都带人设、最小工具白名单和一张已发布的 Workflow v2 图。
生成后页面给出连接串 `popopx://bot/<bot_id>?fp=…&pap=…` 与二维码，以及 Live Playground：
回答由 `builtin_starter` 执行器在本进程内生成，每一次外发都会先暂停等你放行或拒绝。

一键后台部署用 `./install.sh`：校验 Python ≥ 3.11、创建隔离 `.venv`、注册用户级守护进程
（macOS LaunchAgent / Linux systemd --user，默认只绑回环，显式 `--lan` 才开放），等
`/healthz` 就绪后直接打印 `http://127.0.0.1:<端口>/setup`（另有 `--check` 预检、
`--dry-run` 只打印不动盘、`--uninstall` 卸载守护进程但保留数据目录）。**`/setup` 网页
初始化向导**引导你设置管理员密码、选择网络模式（本地回环 / Cloudflare Tunnel 零公网穿透 /
自有域名 HTTPS），并把 `<数据目录>/studio.env` 与 `<数据目录>/admin.token`（均 0600）
原子落盘，无需重启即时生效。完成后向导**永久锁定**——接口恒返回
`403 setup_already_completed`、页面重定向首页；只有人工删除 `setup.state.json` 才会重新
武装。向导与控制台「设置」面板内嵌同一份中英双语、可一键复制的 Cloudflare Tunnel 分步指南。

Docker 同样零配置：

```bash
docker compose up -d
docker compose logs studio | head -40   # 控制台地址 + 一次性管理员令牌
```

- 许可：代码 AGPL-3.0-only（见 `LICENSE`）；内置的 Needle 3 权重是第三方 Apache-2.0 资产，
  许可原文与署名见 `studio/assets/models/`（第 12 节）。
- 零二进制捆绑：本仓库不包含、不下载分发任何 `popopx-chat` 编译产物；运行期只通过
  `ws://127.0.0.1:<port>` 驱动外部 `popopx-cli` 进程，二进制由安装脚本按需拉取到
  `/usr/local/bin/popopx-cli`，或用 `--no-node-download` 完全跳过。
- 模型零下载：`needle3.cact`（33.7 MiB，<50 MB）随仓库内置，加载前做 SHA-256 完整性校验，
  部署启动后即刻可用；没有 C 运行时或 SDK 时自动退回本仓自带的确定性抽取器（第 5 节）。
- 自检门禁：`python3 -m app.main --self-test` → **50 组 / 14564 条真实断言 / 0 失败 / 约 40 秒 / 退出码 0**，
  只依赖 `studio/tests/fake_popopx_cli.py`（同样讲真协议、且把 profile 存在 `bot_chat.db` 里的有状态替身），不联网、不连 SMP。
- 独立 Agent 平台：统一执行器契约（本地 / Provider / MCP / 插件 / 远端节点 / 外部服务）、单一权威的
  16 态任务账本与带租约/心跳/退避/DLQ 的派发 Worker、版本化工作流引擎（草稿 → 不可变发布 → 运行，
  审批暂停与检查点续跑）、带每 Bot 作用域/配额/限流/加密 Secret 封装柜的工具注册表，以及六面板运维中心。
  所有外部通道都是可选项：Chat / Mac Node / Service Suite 全部离线时，本地 Agent 仍能建单、执行、
  取消与恢复——见 [PLATFORM-ARCHITECTURE](./docs/PLATFORM-ARCHITECTURE.md) 与
  [INDEPENDENT-PLATFORM-AUDIT](./docs/INDEPENDENT-PLATFORM-AUDIT.md)。
- PAP v1 生态调用：以签名信封调用 `popopx-service-suite` 的调度/网关能力，并把重型推理、媒体
  任务派发到局域网 `popopx-mac-node`。连接主路径写死为 **`ECO_NODE_URL` + 钉扎公钥
  （Pinned Public Key，`ECO_NODE_PUBKEY`）**；mDNS 只提供可选候选列表，当前 Mac Node
  （`main @ cb454ef`）没有 Bonjour 广播，发现不会自动建立连接——见 [PAP-V1](./docs/PAP-V1.md)。
  两端的 PAP 接收端均已合入各自 `main`（Service Suite `main @ 1f9d3e4`、Mac Node
  `main @ cb454ef`）；当前唯一阻塞是一次有记录的真实服务/真机往返（**BLOCKED**），
  验收入口为 `scripts/verify_pap_interop.py`。
- 签名自更新：GitHub Release 对 `SHA256SUMS.txt`、`release-manifest.json` 与归档做 Ed25519
  detached 签名；旧更新器执行两次 rename 的目录交换，而 `popopx-studio update` CLI 会先排空
  Worker 租约、物理备份 SQLite、在版本目录间原子切换符号链接、探测 `/healthz`，失败时把版本
  与数据库一起回滚——见 [SELF-UPDATE](./docs/SELF-UPDATE.md)。
- 文档索引：[SECURITY.md](./SECURITY.md)（信任边界、能力契约、审计保留）、
  [CONTRIBUTING.md](./CONTRIBUTING.md)，以及 `docs/` 下的
  [DEPLOYMENT](./docs/DEPLOYMENT.md)（Docker、systemd/launchd、反代）、
  [ENVIRONMENT](./docs/ENVIRONMENT.md)（全部环境变量）、
  [API-AUTH](./docs/API-AUTH.md)、[BACKUP](./docs/BACKUP.md)（账本备份/恢复与冷备包）、
  [TROUBLESHOOTING](./docs/TROUBLESHOOTING.md)、
  [OPERATIONS-RUNBOOK](./docs/OPERATIONS_RUNBOOK.md)（冷备份、单实例 `flock`、探针、
  原子回滚与重启后 fail-closed 语义）、
  [PLUGINS-AND-IM-BRIDGES](./docs/PLUGINS_AND_IM_BRIDGES.md)（六个总线插件与
  Telegram/WhatsApp/企业微信官方桥）、[ECOSYSTEM-BOUNDARIES](./docs/ECOSYSTEM_BOUNDARIES.md)
  （Bot Studio 与 Service Suite / Mac Node / Embedded / 客户端的职责边界）、
  [PLUGIN-DEV](./docs/PLUGIN-DEV.md)、[WORKFLOW-DEV](./docs/WORKFLOW-DEV.md)、
  [AGENT-TOOL-DEV](./docs/AGENT-TOOL-DEV.md)、[PAP-V1](./docs/PAP-V1.md) 与
  [SELF-UPDATE](./docs/SELF-UPDATE.md)，以及
  [PLATFORM-ARCHITECTURE](./docs/PLATFORM-ARCHITECTURE.md)、
  [INDEPENDENT-PLATFORM-AUDIT](./docs/INDEPENDENT-PLATFORM-AUDIT.md)。
- 工作流模板库：`studio/workflow_templates/` 提供两个可直接导入的行业 DAG
  （`ecommerce_order_exception`、`manufacturing_quality_alert`），只使用已实现节点；
  用 `GET /api/admin/workflows/templates` 列出、`POST /api/admin/workflows/import` 导入。
  模板里的示例域名上线前必须替换。
- 发布说明：[RELEASE_NOTES_v1.3.0](./docs/RELEASE_NOTES_v1.3.0.md)
  以结构化对比表列清 `v1.2.0`（schema v15）与 `v1.3.0`（schema v17）的差异，
  并写明升级前必须 `--backup`、不支持降级。

---

## 1. 架构

```
浏览器控制台 / 开发者客户端
        │  http://127.0.0.1:8090        X-Studio-Token / Cookie
┌───────▼────────────────────────────────────────────────────────────┐
│ POPOPX Bot Studio (Python 3.11 + FastAPI, 单进程)                  │
│  main.py        路由、鉴权、生命周期                                            │
│  config.py      .env / 环境变量 / 权限校验（0700·0600）                          │
│  database.py    SQLite(WAL) 账本 + schema_migrations（当前 v17）                 │
│  bot_supervisor.py  每 Bot 独立数据目录 + 回环端口 + 包装脚本 + 重连退避          │
│  ws_protocol.py 与 popopx-cli 的行协议帧、/_address /_create /_send 等指令       │
│  gateway.py     入站事件 → 规则/路由/插件 → 出站发送，更新缓冲（≤500 条）         │
│  rule_engine.py 自动回复（exact / prefix / regex / default）                    │
│  router_engine.py 关键词路由与工单转接                                          │
│  orchestrator.py 11 态任务生命周期、审批闸、执行画像、扇出聚合、审计回放         │
│  orchestrator_local.py 只读能力投影（回复/路由/忙闲/摘要/画像），按目标 Bot 隔离 │
│  plugin_manager.py 插件总线：发现、生命周期、隔离派发、脱敏配置                   │
│  open_api.py    Telegram 风格开发者 API（/getMe /sendMessage …）                │
│  i18n.py        21 语种词条、协商、欢迎语模板与完整性断言                        │
│  workflows.py   零代码 DAG 工作流：图谱校验、保存加载、导入导出、离线执行        │
│  schedule_negotiator.py  双人日程协商 popopx.schedule.negotiate.v1 状态机        │
│  workflow_admin.py  /api/admin/workflows 与 schedule 管理路由                   │
│  tool_loop.py   受控多步 ReAct：逐工具验权、审批挂起、输出消毒与步数上限        │
│  provider_registry.py 多 Provider 注册表：加密 Key、掩码、故障转移与探测         │
│  agent_versioning.py 不可变版本快照、摘要与一键回滚审计                         │
│  session_replay.py 按 correlation_id 的零明文回放与 JSON 导出                   │
│  field_crypto.py AES-256-GCM 字段加密、掩码与旧明文就地迁移                     │
│  capability_scope.py capp_t 范围词表、规范化匹配与 fail-closed 校验             │
│  version.py     VERSION 读取、语义版本校验与内置回退                            │
│ ── 替身机器人 ──────────────────────────────────────────────────────────────  │
│  agent_runtime.py   编排：意图→偏好过滤→提案→卡片→确认→回执，全程写审计         │
│  needle3_runtime.py 端侧小引擎（只抽取 5 个工具调用）+ 确定性回退抽取器          │
│  needle_assets.py   内置权重的发现与 SHA-256 门禁，运行期零下载                 │
│  agent_preferences.py 每 Bot 的偏好规则：工作时间/缓冲/屏蔽段/关键词/协商策略   │
│  agent_copy.py      22 类话术 × 21 语种目录 + 占位符/文字族完整性门禁           │
│  reasoner_bridge.py 大模型只写话术（Ollama / OpenAI 兼容，严格回环或 https）     │
│  mac_node_bridge.py 本机 Mac Node 桥：状态、忙闲读取、approve 落库              │
│  eco_cards.py       ::POPOPX_ECO:: 确认卡片与 ::CB:: 回执的编解码               │
│  a2a.py             通道 A：两个替身之间的掩码时段协商帧                        │
│  guest_portal.py    通道 B：HMAC 一次性链接、脱敏空档、.ics 领取                │
│  ics.py             RFC 5545 日历条目生成（转义、UTC 时刻、 METHOD/UID）        │
│  agent_admin.py     /api/agent 管理路由 + /book/<token> 访客页                  │
└───────┬───────────────────────┬─────────────────────────────────────┘
        │  ws://127.0.0.1:5230..5299（严禁监听 0.0.0.0）
   popopx-cli ×N   每个 Bot 一个进程，数据目录 <data_dir>/bots/<bot_id>/cli-data
        │
   内置双栈 SMP 集群（示例主机 smp1..8.example.invalid，可用 BOT_SMP_SERVERS 覆写）
        ▲ 通道 A：::POPOPX_A2A:: 帧（对端会话密钥签名，只带掩码时段）
        │
   http://127.0.0.1:18920   Mac Node（通道本机侧）：X-PPX-Token、只此回环、非回环直接拒
   http(s)://<studio>/book/<one_time_token>   通道 B：访客页，无会话、无 Cookie、无外链
```

独立平台层（schema v17）：

```
TaskRuntime → dispatch_jobs（租约 · 心跳 · 退避 · DLQ · 崩溃恢复）
            → ExecutorRegistry：local · provider · mcp · plugin · remote_node · external_service
WorkflowRuntime v2：草稿 → 不可变发布 → 运行（记版本、节点记录、检查点）
ToolRegistry：每 Bot 授权 · 文件/域名作用域 · 配额 · 限流 · 加密 Secret 封装柜
AdapterHub：PAP v1，Chat/Node/Service/ExternalPAP 四条可选通道，status() ≠ probe()
运维中心：/ops 六面板，/api/admin/ops/{panels,trace,adapters,adapters/probe,adapters/toggle}
```

隔离契约（由 `supervisor` / `config` / `install` / `mac_node` / `guest_portal` / `a2a` 分组断言把关）：

| 项目 | 取值 |
| --- | --- |
| 控制台监听 | 默认 `127.0.0.1:8090`，`STUDIO_ALLOW_LAN=1` 或显式 `--lan` 才允许非回环 |
| Bot 控制端口 | `BOT_WS_PORT_BASE` 起（默认 5230，上限 5299），只绑回环 |
| Bot 数据目录 | `<STUDIO_DATA_DIR>/bots/<bot_id>/cli-data`，目录 `0700`、文件 `0600` |
| 替身偏好目录 | `<STUDIO_DATA_DIR>/bots/<bot_id>/agent/preferences.json`，同 `0700`/`0600`，每 Bot 一份互不可见 |
| Mac Node 桥 | 只允许 `http://127.0.0.1:18920` 或 `http://localhost:18920`，非回环在 `load_settings()` 阶段直接拒绝（防 SSRF），请求带 `X-PPX-Token` |
| 大模型话术端点 | 明文 `http` 只允许回环；远端必须 `https`；URL 里不许内嵌用户名/密码；密钥只从 `.env` 读并以 `********` 掩码回显 |
| 访客链接 | `<base>/book/<token>`，令牌是自校验 HMAC 签名（`{v,lid,iat,exp,mus,dur}`），服务端不建会话、不发 Cookie |
| 启动包装 | `run-cli.sh`（`#!/bin/sh` + 逐 token `shlex.quote`，防 systemd/launchd 剥引号拆词），保留 `0755`；仅当 cli-data 为空库时额外带 `--user-display-name <名片>`，避免无 TTY 卡在交互提问 |
| Bot 名片 | 开通与重启都先 `/user` → `/users` → `/_user <id>` 复用既有 profile，绝不重复 `/_create user` |
| SMP 集群 | 继承二进制内置双栈集群（示例 `smp1..8.example.invalid`），`BOT_SMP_SERVERS` 可覆写 |
| 凭据 | `STUDIO_ADMIN_TOKEN` 只从 `.env`（0600）或环境读取，绝不写进 plist/unit 明文 |

## 2. 目录

```
install_ubuntu22.sh        Ubuntu 22.04 安装器（native=系统用户+/opt+systemd / dev=只建 venv）
install_macos.sh           macOS 安装器（LaunchDaemon im.popopx.botstudio）
start_macos.sh             macOS 日常启动器（自动 venv + 随机令牌 + --check/--self-test）
docker-compose.yml         容器编排（只发布 127.0.0.1，cap_drop + no-new-privileges）
VERSION                    唯一版本号来源（/api/health、--version、发行包共用）
scripts/build-release.sh   离线发行包构建（只收 git 跟踪文件 + 清单 + SHA256SUMS）
.github/workflows/         CI：自检、控制台构建与单测、安全扫描、演练、布局与容器；v* 标签发行（资产不可变）
console/                   液态玻璃控制台源码（React 19 + TypeScript + Vite，glisse@1.0.2）
site/index.html            产品站与教程
.env.example               30 个键的配置模板（含替身机器人、Mac Node、访客门户、大模型话术端点）
official_tools/
  export_bot_bundle.py     离线冷备：export / list / verify / restore / invite（明文与 AES-256-GCM 包）
  verify_needle_assets.py  内置 Needle 3 权重的 SHA-256 清单校验器（安装与 --check 都会跑）
studio/
  app/                     引擎源码（见上图模块分工）
  assets/models/           内置模型资产：needle3.cact + 清单 + config + 许可原文 + 说明
  plugins/                 六个内置插件
  presets/                 内置 Bot 预设（welcome_guide_bot：21 语种破冰引导）
  static/index.html        Web 控制台页面：零构建经典单页 + 内联玻璃引导脚本
  static/liquid/           玻璃控制台构建产物（lg-console.js 入库；CI 只做重建比对）
  tests/fake_popopx_cli.py 自检用的协议替身
  requirements.txt         依赖锁定
```

## 3. 安装

### macOS

```bash
./install_macos.sh --check          # 只诊断，不改动
./install_macos.sh --dry-run        # 打印计划动作与 plist 全文（plutil -lint 已验证）
sudo ./install_macos.sh             # 安装到 /opt/popopx-bot-studio 并注册 LaunchDaemon
```

日常开发可直接用启动器（免 root，自动建 `.venv`、按需装依赖、生成随机令牌写入 `.env` 0600）：

```bash
./start_macos.sh                    # 127.0.0.1:8090
./start_macos.sh --check            # 配置/权限/依赖校验
./start_macos.sh --self-test        # 全量自检门禁
```

### Ubuntu 22.04

```bash
sudo ./install_ubuntu22.sh --mode native --check
sudo ./install_ubuntu22.sh --mode native --dry-run
sudo ./install_ubuntu22.sh --mode native
systemctl status popopx-bot-studio
```

`native` 模式创建 `popopx-studio` 专用系统用户、Python 3.11 venv 与
`/etc/systemd/system/popopx-bot-studio.service`（`Environment=STUDIO_HOST=127.0.0.1`）。
服务用户的主组一律取 `--group`（默认与 `--user` 同名）：`groupadd --system --force` 预建组，
`useradd --system --gid <group>` 建用户；用户已存在但主组不符时用 `usermod -g` 纠正，
一致时不动。这里不用 `useradd -U/--user-group`——它会另建一个与用户名同名的组做主组，
`--group` 被绕开后，单元的 `Group=` 与数据目录属组就成了该用户不属于的组，
而 systemd 只要组存在就不报错，错配完全是静默的。`--check` 会复核主组、`/etc/group`
里的组存在性以及 `STUDIO_DATA_DIR` 属组，并在不符时给出纠正命令。
`dev` 模式只做 venv + `.env`，非 root 可跑。两个安装器都支持：

| 旗标 | 作用 |
| --- | --- |
| `--dry-run` / `-n` | 打印全部计划动作，不写文件、不联网下载 |
| `--check` | 只诊断布局、python、依赖、`.env` 权限、CLI、监听地址、服务单元，以及服务用户主组与数据目录属组是否与 `--group` 一致 |
| `--uninstall` | 摘除服务（保留 `.env`、数据目录与 CLI） |
| `--no-node-download` | 不下载 `popopx-cli`；缺二进制时 Studio 离线降级运行 |
| `--lan`（macOS） | 显式绑定 `0.0.0.0` 并置 `STUDIO_ALLOW_LAN=1` |

按需下载逻辑：本机没有 `/usr/local/bin/popopx-cli` 且未传 `--no-node-download` 时，
探测 OS 与 CPU 架构，从 `popopx-chat/popopx-chat` 的 GitHub Releases 取最新资产，
校验 SHA-256 后安装到 `/usr/local/bin/popopx-cli` 并 `chmod 755`。

模型权重不参与下载：两个安装器都会用 `official_tools/verify_needle_assets.py` 复核仓库内置的
`studio/assets/models/needle3.*`（清单、字节数、逐文件 SHA-256、许可文本齐全）。`--check` 只报
问题不中断，正式安装时校验不过直接终止——手改清单或权重被截断，比没有端侧模型更糟。

### Docker

```bash
docker compose up -d                       # 零配置：不需要 .env，也不需要令牌
docker compose logs studio | head -40     # 控制台地址 + 一次性管理员令牌
```

Compose 只在宿主机回环发布端口（`127.0.0.1:${STUDIO_HOST_PORT:-8090}:8090`），
Bot 控制端口不对外发布，源码卷只读挂载，状态存命名卷 `studio-data`——自动生成的
`0600` 密钥与管理员令牌就在卷内（容器内 `/var/lib/popopx-studio`）。如需固定令牌或
自定义端口，把 `.env.example` 复制为 `.env`（`chmod 600`）后重新 `docker compose up -d`。

## 4. Web 控制台与 API

控制台 `http://127.0.0.1:8090/` 有两套皮肤：默认是液态玻璃控制台，`?classic=1` 回到零构建的经典
控制台（见 4.1 节）。两者调用的是同一批接口：Bot 工厂（创建/启停/冷备）、自动回复规则、消息路由、
插件配置、消息日志、Open API 文档页，外加三块新面板——**替身机器人**（抽取引擎与端侧权重状态、
「试一句」抽取器、五个工具槽位、每 Bot 偏好规则编辑器、对端配对、待确认提案、协商启动、
全流程审计日志）、**访客链接**（一次性链接生成与列表、撤销、按需取回完整链接、访问/领取计数）
与**工作流画布**（六类节点拖拽连线、节点设置、资源白名单、校验/运行/审批/导入导出，无需写代码）。
管理令牌来自 `STUDIO_ADMIN_TOKEN`，
浏览器侧走 Cookie（`studio_token`）或 `X-Studio-Token` 头。

管理 API 前缀 `/api/admin`：`session` `overview` `bots` `bots/{id}`（含 `qrcode` `qr.png`
`send` `contacts` `groups` `rules` `routing` `start` `stop` `restart`）`rules/{id}`
`rules/preview` `routing/{id}` `routing/preview` `plugins` `plugins/{id}` `presets` `logs` `updates`
`backup/export` `backup/import` `backups` `config` `i18n/parity`。

跨产品任务面（E1–E3）：`/api/admin/tasks`（创建/列表/详情，`stats`、`outbox`、
`outbox/drain`、`sweep`，以及单任务 `approve` `reject` `revoke` `cancel`
`confirm-cancel` `dispatch`）、`/api/admin/nodes`（`register` `discover` `trust`
`heartbeat` `revoke`）与 `/api/admin/services`（`trust` `rotate` `revoke`），外加两条
签名自证的机器回调 `POST /api/pap/v1/tasks/node-callback` 与
`POST /api/pap/v1/tasks/suite-callback`（不读管理令牌）。审批以 Ed25519 绑定任务
权限范围；Chat 确认卡片为 `popopx.taskcard.v1`，回执沿用既有
`::CB::ppxok/ppxno` 通道。两套 PAP v1 信封在代码层保持物理隔离；详见
`docs/engineering/TASK-LIFECYCLE.md` 与 E1/E2/E3 文档。

`qrcode` 与 `qr.png` 默认返回 `https://popopx.chat/i/v1/<Base64URL密文>` 隐私封装邀请链接
（HKDF-SHA256 + ChaCha20-Poly1305，隐藏真实 SMP 节点域名；密钥参数
IKM/salt/info/AAD 与 `popopx-service-suite` 的 `opaque_invite_codec.py @ a6c1632`
逐字节一致，客户端只维护一套解密密钥；封装入参的协议白名单同为
`popopx:/`、`popopx://`、`https://`，`smp://` 与旧封装向量只作为拒绝用例保留），二维码面板底部的
折叠区与 `qr.png?raw=1` 才用于原始 `smp://` 地址的高级诊断。两个接口的失败口径是分开的：
Bot 不存在是 404，存在但还没有永久联系地址是 409，封装被白名单或字节上限拒绝也是 409；
控制台据此在取不到图时照样打开对话框，把失败原因写进「原始诊断地址」抽屉，而不是留一片空白。
另有一条实测边界：编解码器收 2048 字节明文（与服务套件一致），而二维码 version 40 + 纠错 Q
的字节容量只有 1663 字符，所以这条带里的地址「能封装、画不出图」——接口回 409 说明容量不足，
绝不回 500。

替身机器人管理 API 前缀 `/api/agent`（同样要 `require_admin`）：
`summary` `engine`（GET 读状态 / POST 切换引擎）、`extract`（试一句）、
`prefs/{bot_id}`（GET/POST）与 `prefs/{bot_id}/reset`、`peers`（GET/POST）与 `peers/remove`、
`proposals` 与 `proposals/{id}/decision`、`negotiations` 与 `negotiate`、`audit`、
`guest/links`（GET/POST）、`guest/links/{id}/revoke`、`guest/links/{id}/url`（一次性取回完整链接，
带 nonce 防重放）、`node`（GET）与 `node/probe`（POST）。

跨 Agent 编排管理 API 同样挂在 `/api/agent`（同样 `require_admin`）：
`orch`（策略与任务快照）、`orch/grants`（GET/POST）、`orch/grants/{id}/toggle`、
`orch/grants/{id}/delete`、`orch/dispatch`、`orch/fanout`、`orch/tasks`、
`orch/tasks/{id}`、`orch/tasks/{id}/cancel`、`orch/replay?correlation_id=`。

工作流画布管理 API 前缀 `/api/admin`：`workflows`（GET 列表 / POST 新建）、`workflows/template`
（示例模板）、`workflows/templates`（行业模板目录）与 `workflows/templates/{template_id}`
（未知 id 回 404）、`workflows/import`、`workflows/{id}`（GET/POST/DELETE）、`workflows/{id}/validate`、
`workflows/{id}/export`、`workflows/{id}/run`、`workflows/{id}/runs`、
`workflows/{id}/runs/{run_id}/decision`。图谱是标准 JSON（`popopx.workflow.v1`：六类节点、
有向边、画布坐标），保存前做环路/自环/悬空/可达性校验，工具节点在保存与执行两处都要过
`ExecutionProfile` 三级白名单（默认拒绝），执行结果经 `output_guard` 清洗后才进交付物。
日程协商管理 API：`schedule`（列表）、`schedule/start`、`schedule/{id}`、`schedule/{id}/approve`、
`schedule/{id}/decline`、`schedule/{id}/handle`、`schedule/tick`。

访客通道（无需管理令牌，令牌自身即凭据）：`GET /book`、`GET /book/<token>`、
`POST /book/<token>`（提交时间偏好）、`GET /book/<token>/invite.ics`（主人确认后才发得出 .ics）。

开发者 API（Telegram 风格，前缀 `/api/v1`，裸路径与 `/bot<TOKEN>/` 两种挂载各一份）：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/getMe` | Bot 身份、地址、在线状态 |
| POST | `/sendMessage` | 单聊/群聊发送，支持引用回复与幂等 `message_id` |
| POST | `/broadcastGroup` | 多群广播，带节流与失败清单 |
| POST | `/setWebhook` | 注册入站消息回调（仅 https 或回环 http） |
| GET | `/getUpdates` | 长轮询读取缓冲更新（`offset` `limit≤500` `timeout≤30s`） |

入站 Webhook 派发：`POST /api/v1/hooks/<bot_id>/<secret>`，由声明该 `secret` 的插件认领。

### 4.1 液态玻璃控制台（默认）与经典皮肤

`/` 启动的是**液态玻璃控制台**：React 19 + TypeScript + Vite，视觉层用 `glisse@1.0.2`，构建成单个
ES2020 模块 `studio/static/liquid/lg-console.js`，由同一个 Python 进程从 `/static/liquid/` 提供。
运行不需要 Node.js；CI 会装 Node（`npm ci && npm test && npm run build`）重建产物并逐字节比对，
入库的 bundle 与源码不一致即失败。因此重新构建的 bundle 必须与源码进同一个提交。

玻璃分段工具栏后面是三块视图：

- **总览** —— Bot 卡片（`GET /api/admin/bots`、`POST /api/admin/bots/{id}/start|stop|restart`）、
  端口与事件计数、收发消息总量，以及每个 Bot 的 `capp_t` 标签：未声明范围时显示 *Default-deny*
  （`GET /api/admin/bots/{id}/scope`）。
- **编排** —— 授权表与策略上限（跳数、并发、扇出、超时窗口）、任务派发、任务账本与 correlation
  回放（`/api/agent/orch`、`orch/grants`、`orch/dispatch`、`orch/replay?correlation_id=`、
  `/api/v1/tasks/…`）。
- **安全** —— 控制台配置、插件启停、密钥只回显末 4 位的模型 Provider、需确认对话框的 Bot 令牌
  轮换/撤销，以及服务端生成 CSV/JSON 的审计导出（`/api/admin/config`、`plugins`、`providers`、
  `tokens/…`、`audit-logs`、`audit-logs/export`）。

工具栏下方的状态胶囊显示的 `host:port`、回环状态、`v<VERSION>` 与 `schema v<N>` 全部
**取自 `/api/admin/overview` 与 `/api/admin/status`**，不会与进程实际状态漂移；此外还有运行/总数、
消息计数与 `popopx-cli` 是否就位。数据每 8 秒刷新一次，每 Bot 的范围读取跟随 Bot 列表。

令牌只需在玻璃对话框里输入一次，并当场换取会话：`POST /api/admin/session/cookie` 把
`X-Studio-Token`（只在这个请求头里）换成 HttpOnly `studio_token` Cookie（`SameSite=Strict`）
与可读的 `studio_csrf` 双提交令牌；令牌不进入 `localStorage`/`sessionStorage`/URL/DOM，
任何 401 都会重新打开对话框。两套控制台唯一写入的存储键是 `popopx.locale`。文案复用服务端注入的
同一份 21 语种目录（`ar` 是唯一 RTL 语种），解析顺序为 `localStorage` → `navigator.languages` →
目录回退。页面对外零请求：React、glisse 与全部样式都在包内，极光背景由 `<canvas>` 现画而不是加载
图片，页面带 `referrer: no-referrer`，`studio/static/index.html` 里没有任何外部 `src`/`href`。

**经典皮肤没有被删掉。** 两套皮肤在同一个文档里：内联的 `lg-boot` 脚本提供 `?classic=1` 退出开关，
只在 bundle 挂载成功时隐藏经典标记，若 6 秒内没有挂载成功会自动回到 `?classic=1`。玻璃视图尚未吸收
的面板——自动回复规则编辑器、消息路由、消息日志、Open API 文档页、替身机器人面板、访客链接、
工作流画布与离线冷备——都在经典皮肤里。

构建：`cd console && npm ci && npm run build`（`tsc --noEmit && vite build`，`base: "/static/liquid/"`，
动态 import 内联、不出 sourcemap）。`process.env.NODE_ENV` 必须在 `vite define` 里钉死，因为 glisse
在运行时读它，而浏览器包里没有 `process` 对象。

## 5. 替身机器人（24 小时全天候）

一条消息进来分成两半：**端侧小模型只抽意图，大模型只写话术**，日历改动一律等主人点确认。

### 5.1 抽取引擎与双引擎路由

- `needle3_runtime.py` 加载 `Cactus-Compute/needle3`（`needle3.cact`，33.7 MiB，1.21 亿参数，
  engine 3.1.0）在毫秒内产出五个工具调用之一：`calendar.get_availability`、
  `calendar.propose_create`、`calendar.propose_reschedule`、`calendar.propose_cancel`、
  `workspace.summarize_file`。五个工具函数全是**只读回声桩**（`TOOL_STUBS`）：只记参数，
  绝不写日历、绝不读文件正文。
- 权重经 `needle_assets.ensure_weights()` 做 SHA-256 门禁后从仓库内置路径加载，**运行期不下载任何模型**；
  清单与重抓步骤在 `studio/assets/models/needle3.manifest.json`，独立校验：
  `python3 official_tools/verify_needle_assets.py`（`--check` 与两个安装器都会跑，安装时不通过即终止）。
- 没有 C 运行时 / SDK 未装 / 校验失败 / 加载抛错，一律降级到本模块自带的**确定性抽取器**：
  中英双语的约会议、问空档、改期、取消、看纪要句式，加相对日期（明天、周四、next week）、
  钟点（下午三点、3pm、15:00）、时长（半小时、45 min）与时区提示，都解析成结构化参数；
  时钟通过 `hints={"now": …}` 注入，因此自检结果与运行当天无关。降级原因、引擎真身、抽取计数
  都在 `status()` 里，后台一眼能看出这台机器到底有没有在用端侧模型。抽取永不向调用方抛异常。
  本机口径（回退路径、2400 条混合句子连测）中位数 0.05 ms/条，即 `extract()` 返回的 `latency_ms`。
- `reasoner_bridge.py` 负责话术：Ollama 原生（`/api/generate`、`/api/chat`）与 OpenAI 兼容
  （`/v1/chat/completions`）两种方言按 URL 自动归一。系统提示词写死“不得新增、修改或猜测任何
  时间、日期、时区、时长、人名或地点；不得声称已经写入日历”。任何失败（开关未开、地址非法、
  超时、非 200、响应没有话术字段）都退回 `agent_copy` 模板并记下原因，非 200 同样计入 `errors`；
  外发的错误串一律过 `redact()`——键名形态（`Authorization: Bearer …`、`"api_key": "…"`、
  `REASONER_API_KEY='…'`、裸 `key=…`）与令牌本体形态（`sk-`/`ghp_`/`xoxb-` 等）都洗。
  明文 `http` 只允许回环，远端必须 `https`，URL 内嵌用户名/密码直接拒绝。
- 忙闲与落库结果来自 Mac Node；Node 不可用时读本地掩码缓存 `calendar_cache`，缓存只存时段，不存标题。

### 5.2 每 Bot 偏好规则引擎

规则存在 `<STUDIO_DATA_DIR>/bots/<bot_id>/agent/preferences.json`（目录 `0700`、文件 `0600`，
每 Bot 一份、互不可见），`version` 与代码不一致即拒绝并回退默认，回退会留一条恢复记录。
可编辑段落：`working_hours`（工作日与上下班，`end` 允许 `24:00`）、`buffers`（会前/会后缓冲，
缓冲只用于夹工作时间边界）、`blocked_periods`（固定屏蔽段，按候选时段本身判定）、
`keywords.boost/block` 与 `match_fields`、`meeting`（默认时长、最大时长、最小间隔）、
`negotiation`、`copy`。硬约束与上限：`require_owner_approval` 必须为 `true`——日程最终确认
只能由主人亲自点，规则改不了；关键词每侧最多 40 条，屏蔽段 id 最长 24 字符，时长与缓冲有上下界。
每条被筛掉的候选都带回可读理由（「周四不是工作日」「含缓冲后超出工作时间 09:00-18:00
（需 10:00-11:00±15/10 分钟）」「命中固定屏蔽时段「午休」」「时段已过去」「跨天的候选时段需要主人另行确认」），
理由进审计日志而不是被吞掉。

### 5.3 确认卡片与本机落库

移动/桌面端渲染 `::POPOPX_ECO::` 动态确认卡片（编码与回执规则见 `eco_cards.py`，
与 `::CB::` 上行帧同一套客户端约束）→ 主人点「确认」→ 编排层调用
`mac_node_bridge.MacNodeBridge.approve`（严格回环 `http://127.0.0.1:18920` 或
`http://localhost:18920`，携带 `X-PPX-Token`，非回环地址在 `load_settings()` 阶段就拒）→
提案转 `approved` 落库 → 双方各得一份 `ics.py` 生成的 RFC 5545 邀请。复启与冷备复活都是幂等的。

### 5.4 通道 A：双边加密 A2A 协商

帧格式 `::POPOPX_A2A::<base64url(json)>.<base64url(hmac-sha256)>`，签名用**对端会话密钥**
（SMP 通道本来就有），校验走 `hmac.compare_digest`，再叠版本号、时间窗与 nonce 重放防护。
「只交换掩码候选时段」不靠约定，靠三道独立的闸：`mask_slots` 白名单投影重建时段对象
（只可能留下 `start/end/tz/free/ref`，上游塞进来的 `title` 活不过这一行）；`encode_frame`
在签名之前递归检查帧体，命中 `FORBIDDEN_KEYS` 任何键名直接拒发；`intersect_slots` 收发都是
绝对 epoch，墙上时间只作为文本呈现，跨时区与夏令时因此不可能算错。状态机
`open → converged/rejected/expired/aborted` 落在 `a2a_negotiations`，每次迁移写一条审计，
detail 只允许出现 id、计数和原因码；`converged` 之后**只产出一条 `pending` 提案，日历一个字节都不写**，
改期是显式 `counter` 重开（旧提案置 `superseded`），`expired/rejected/aborted` 一律拒绝复活。

同一套隐私纪律还有一份独立的 Bot 侧双人日程协商引擎（`schedule_negotiator.py`，开放协议
`popopx.schedule.negotiate.v1`，与手机端及 Mac Node 完全互通）：状态机
`propose_slots → counter_slots → consensus_reached → confirmed / declined` 全部落
`schedule_negotiations` 与 `schedule_events`，nonce 单次消费防重放；代表主人接待预约时
按配置的空闲规则自动比对候选时段、冲突就回 `counter_slots` 重算交集。对外载荷只有脱敏后的
UTC 起始/结束时间戳与时区标签（帧体键白名单 + 禁键闸 + 自检里的正文/标题/邮箱/地点零泄漏断言），
达成共识后推一张 Approval Card，**双方各签一次回执才算 `confirmed`**，单边确认不落日历。

### 5.5 通道 B：零安装访客预约门户

主人铸造 `<base>/book/<one_time_token>`：令牌是自校验 HMAC 签名，内容只有
`{v,lid,iat,exp,mus,dur}`——主人身份与日历内容一个字节都不进令牌。访客打开时按
「签名 → 版本 → 过期 → 撤销 → 次数 → 领取」顺序校验，访问计数在 `threading.Lock` 内
一次性 check-and-set（否则两个并发协程会同时穿过预算判断）；预算取
`min(令牌 mus, 库里 max_uses)`，事后把库里的次数改大不能让已用完的单次令牌复活，管理员收紧立即生效。
访客写下时间偏好后，门户向注入的空档来源要**脱敏后的空闲时段**（拿不到就诚实说
「暂时无法确认空档」，绝不编造），收敛到唯一时段即写 `source="guest"` 的 `pending` 提案并把
`::POPOPX_ECO::` 卡片推给主人；主人确认之前，`GET /book/<token>/invite.ics` 拿不到 .ics。
`VEVENT` 只带会议房间链接或「POPOPX Chat 通话」说明，绝不含主人真实地址、真名、邮箱或完整日程。
页面是自包含 HTML：不建会话、不发 Cookie、无 `<script>`、无外链、表单 `action=""`、访客输入一律
HTML 转义，21 语种文案齐全且占位符完全一致，阿拉伯语页面自动带 `dir="rtl"`。

### 5.6 通道 C：本机多 Agent 任务编排

一个 Bot 的能力可以按策略借给另一个 Bot，但只在 Studio 进程内、只走五个只读投影
（`orchestrator_local.py`：`reply.compose` `router.plan` `calendar.availability`
`workspace.summarize` `ledger.profile`）——不新开端口，不直连 SMP，也不碰别人的账本行。

* **默认拒绝**：`agent_task_grants` 里必须存在 `(origin, target, capability)` 授权，
  否则派发判 `no_grant`；`target` 允许 `*` 通配，但通配同样要显式建条，可随时停用与删除。
* **边界**：跳数上限 3（沿 `parent_id` 回溯，成环即拒）、并发上限 32、单任务超时
  0.5–300 秒（`asyncio.wait_for` 熔断），扇出目标先去重、最多 8 个，用
  `shield(gather(...))` 保证部分成功照常聚合、不因一个失败丢掉其余结果。
* **11 态生命周期**：`created → authorized → scheduled → allocated → running →
  awaiting_user → completed → workspace_cleanup`，另有失败侧 `failed` / `cancelled` /
  `refused` 三个终态。存储状态只回答「卡在哪一步」，派生 `outcome` 才回答「最后成没成」
  （`succeeded` / `failed` / `cancelled` / `pending`）：成功终态统一收在 `workspace_cleanup`，
  无论从哪条终态收口都同步触发一次工作区清理回调，摘要落 `cleanup_detail`，清理失败只记录、
  绝不改判结果；真实装配栈把它接到 Mac Node 的 `task-scratch/<task_id>` 目录。
* **执行画像**：每个 Bot 一份 `ExecutionProfile`（`agent_runtime.py`，由
  `orchestrator.normalize_profile` 统一收敛）：算力（偏好节点、`process|sandbox` 隔离、
  0.5–300 秒运行上限）、隐私（`zero_retention|ephemeral|user_owned` 留存模式、写记忆是否
  需审批）、权限白名单（文件/浏览器/网络）。画像只收紧不放宽：运行上限与授权超时取更小者；
  `zero_retention` 在落库前就把结果换成 `{"redacted": true}`，`ephemeral` 在清理时抹除结果
  正文并留 `;result_purged` 痕迹；未知枚举、越界数字、伪布尔一律夹回保守默认。
* **审批闸**：授权行 `require_approval` 或目标 Bot 画像的 `memory_write_approval` 任一为真，
  任务在 `running` 之后停在 `awaiting_user` 并继续占用并发额度；主人批准则原地续跑，
  拒绝落 `cancelled/declined`，挂起中也可直接取消。审批只是**额外的**人工闸，绝不绕过授权：
  没有授权行的任务连挂起的机会都没有，直接 `refused/no_grant`。
* **任务卡片**：`agent_task_cards.py` 一条消息同时给两层 —— 第一行是标准 `::POPOPX_ECO::`
  `sc` 卡片（JSON 顶层带 `task` 扩展，完整本地化的 `fields/actions` 兜底），第二行是客户端
  原生 `::POPOPX_AGENT::v1::` 帧（`popopx.agent.task.v1`），进度/审批/选择/结果四种 `kind`
  由新客户端直接渲染；老客户端找不到第二行，照旧渲染第一行。新客户端点批准/拒绝/选项时
  发 `::POPOPX_AGENT_RCPT::v1::` Ed25519 签名回执（`popopx.agent.receipt.v1`），Studio
  验签后走同一道审批闸；老客户端的 `::CB::ppxok_<task_id>` / `::CB::ppxno_<task_id>` /
  `::CB::ppxalt_<task_id>.<option>` 仍然兼容。状态更新帧只带 `m:"u"`，不重复可见正文。
* **任务 API**：控制台与客户端共用四个稳定端点 —— `POST /api/v1/tasks`、
  `GET /api/v1/tasks/{task_id}`（行 + 子任务）、`POST /api/v1/tasks/{task_id}/approve`、
  `POST /api/v1/tasks/{task_id}/cancel`，全部走同一圈鉴权与同一本账，被策略拒绝是
  `200 + refused 行`，不是 HTTP 错误。
* **审计与回放**：每次派发都在 `agent_tasks` 落一行，带 `correlation_id`、耗时、
  结果摘要与拒绝原因；子任务沿用父任务的关联号，所以 `orch/replay` 能拼出整棵任务树，
  控制台「多 Agent 编排」面板据此画时间线与树。硬删除 Bot 时授权与任务一并失效，投影立刻报
  `unknown_target`。
* **脱敏**：任何进入 `agent_tasks.detail` 或审计文本的值都先过形状脱敏（`sk-…`、
  `Bearer …`、`key: …`、URL、多段域名），执行器异常文本同样处理，节点域名不会被日志带走。

### 5.7 新增配置键

| 键 | 默认 | 作用 |
| --- | --- | --- |
| `AGENT_ENABLED` | `1` | 替身机器人总开关（关闭后消息只走原有规则/路由/插件链） |
| `REASONER_ENABLED` | `0` | 是否让大模型写话术；关闭即全部走 `agent_copy` 模板 |
| `REASONER_BASE_URL` | 空 | 推理端点；明文 http 只允许回环，远端必须 https |
| `REASONER_MODEL` | 空 | 模型名（Ollama 方言取 `model`，OpenAI 方言同） |
| `REASONER_API_KEY` | 空 | 只进请求头，读写两侧掩码，绝不进日志与提示词 |
| `REASONER_TIMEOUT_SECONDS` | `20.0` | 单次话术请求超时 |
| `MAC_NODE_ENABLED` | `0` | 是否启用 Mac Node 桥（忙闲读取与确认落库） |
| `MAC_NODE_URL` | `http://127.0.0.1:18920` | 只接受 `127.0.0.1` / `localhost` 回环 |
| `MAC_NODE_TOKEN` | 空 | 以 `X-PPX-Token` 头携带 |
| `MAC_NODE_TIMEOUT_SECONDS` | `8.0` | 桥接超时 |
| `GUEST_ENABLED` | `1` | 访客门户开关 |
| `GUEST_SECRET` | 空 | 令牌 HMAC 密钥；缺失时无法铸造新链接 |
| `GUEST_PUBLIC_BASE_URL` | 空 | 对外可访问的基址（反代场景必填） |
| `GUEST_DEFAULT_TTL_HOURS` | `72` | 一次性链接默认有效期 |
| `AGENT_MEETING_BASE_URL` | 空 | 写进 .ics 的会议房间链接基址 |

## 6. 内置插件

| plugin_id | 优先级 | 作用域 | 功能 |
| --- | --- | --- | --- |
| `welcome_guide` | 20 | message | 官方破冰引导（`welcome_guide_bot` 预设）：首触推 `popopx.agent.task.v1` 三选一卡片，离线给出专属邀请码、10 秒阅后即焚演示与无手机号隐私图解；零 LLM Key、零正文落库，仅预设 Bot 启用 |
| `personal_agent` | 30 | message | 24 小时替身：把入站消息交给 Needle 3 抽取意图，按每 Bot 偏好规则筛时段，产提案与 `::POPOPX_ECO::` 确认卡片（详见第 5 节） |
| `webhook_relay` | 40 | message | 外部监控 `POST /api/v1/hooks/<bot>/<secret>` 告警推送到群/联系人；入站消息回调 Bot 的 `webhook_url` |
| `auto_reply` | 60 | message | 关键词与指令自动回复、多级指令菜单、定时公告群发（规则存插件 config，UI 可编辑） |
| `msg_router` | 65 | message | 跨会话/跨群路由：客户单聊按关键词建工单转群，群内以工单号回帖自动转回客户 |
| `llm_bridge` | 80 | message | OpenAI 兼容 `/chat/completions` 桥接，自定义 Base URL / Key / Model / System Prompt 与会话上下文记忆 |

插件总线纪律：一个模块一个目录（`studio/plugins/*.py`）暴露 `StudioPlugin` 子类；
每个生命周期调用与派发都被包裹、计数、记录，插件抛异常只累加 `errors` 并写一条
`status="error"` 日志，绝不让网关崩掉；按 `priority` 升序派发，第一个
`handled=True` 的结果终止链路；密钥字段（`password`）在读写两侧都以 `********` 掩码。

## 7. 国际化

- 21 个语种：iOS 对齐的 18 个（`en, zh-Hans, zh-Hant, ja, bg, cs, de, es, fi, fr, hu, it, nl,
  pl, ru, th, tr, uk`）加 Web 扩展的巴西葡萄牙语 `pt-BR`、韩语 `ko`、阿拉伯语 `ar`；`pt` /
  `pt-PT` 归一到 `pt-BR`，`ko-KR`、`ar-EG` 等按主语言收敛，缺失词条一律回退 `en`。
- 阿拉伯语是唯一 RTL 语种：根节点写 `dir="rtl"` 与 `lang="ar"`，切回其余 20 种语言恢复
  `dir="ltr"`；侧栏、抽屉、徽标、表格间距全部走 `margin-inline` / `padding-inline` /
  `inset-inline` 等逻辑属性，方向翻转由浏览器镜像完成。
- 技术字段强制 LTR 隔离：`127.0.0.1:8090`、控制端口 `5230–5299`、`/api/agent/orch*` 路由、
  SQLite 状态字段、SHA-256 哈希和终端代码块都以 `dir="ltr"` + `unicode-bidi:isolate`
  （或 `direction:ltr`）固定从左向右阅读，RTL 语种下不会被双向算法重排。
- 零构建：结构化 JSON 目录在渲染时内联进页面（`__I18N_CATALOG_JSON__`），前端字典引擎
  结合 `localStorage` 与 `navigator.languages` 检测语种，顶部切换器免刷新换语言并持久化选择。
- 后端按 Bot 的 `default_locale` 填充默认欢迎语模板（FastAPI 渲染），
  占位符 `{bot_name}` 等在此展开。
- `--self-test` 的 `i18n` 分组断言每个语种与 `en` 的键集合 100% 对齐、占位符无漂移、
  无空词条，并提供 `/api/admin/i18n/parity` 在线自检。
- 替身机器人另有一套独立话术目录：`agent_copy.py` 的 22 类话术 × 21 语种，键集、占位符集合、
  数字（时间窗/天数/时长都来自事实而非译文）与文字族（拉丁句里蹦出汉字即判定串语种）四项
  全部由 `agent_copy.assert_catalog()` 把门；访客页文案同样要求 21 语种齐全且占位符完全一致。
- 窄屏与 RTL 另有一份可跳过的浏览器实测：`node studio/tests/narrow_layout_check.mjs`，在 320px 下
  逐语种切换官网与控制台首页（`/`，即默认的玻璃皮肤），校验无横向溢出、`dir`/`lang` 与本地存储持久化。
  其中的 `direction:ltr` + `unicode-bidi:isolate` 读的是经典标记——玻璃页面把同一批节点留在文档里只是
  隐藏——因此不覆盖 `.lg-*` 字段。
- 玻璃控制台通过 `#i18n-catalog` 这段 JSON 读同一份目录，不另建第二套词条。方向相关的间距一律用逻辑
  属性（`margin-inline-end`、`padding-inline-end`），样式表里没有 left/right 的 margin/padding；唯一
  的物理偏移是 toast 的 `left: 50%` + `translateX(-50%)` 居中，它左右对称、不随方向翻转；根元素的
  `dir`/`lang` 跟随所选语种。

## 8. 离线冷备

```bash
cd studio && ../.venv/bin/python ../official_tools/export_bot_bundle.py list
../.venv/bin/python ../official_tools/export_bot_bundle.py invite --bot <id> --qr /secure/invite.png
../.venv/bin/python ../official_tools/export_bot_bundle.py export --bot <id> --out /secure/backups
../.venv/bin/python ../official_tools/export_bot_bundle.py verify /secure/backups/<name>.botbundle
../.venv/bin/python ../official_tools/export_bot_bundle.py restore --bundle <包> --data-dir <新目录>
```

`list` 与 `invite` 默认只输出 `https://popopx.chat/i/v1/<Base64URL密文>` 隐私封装邀请链接，
另有 `--raw` / `--raw-links` 供管理员查看原始 `smp://` 地址与 SMP 节点列表。

产物 `.botbundle`（gzip tar）+ 边车 `<name>.botbundle.json`；加 `--passphrase`（或
`--passphrase-stdin`）得到 AES-256-GCM 加密包（魔数 `PBSB`）。manifest 的逐成员
SHA-256 是自指的，只有边车的 `payload_sha256` 能锚定它，因此**缺少边车即校验失败**。
还原是幂等的：回复规则按 `(bot_id, trigger_type, pattern)` upsert，路由规则按内容签名去重，
同址 Bot 复用既有行；`--replace-rules` 表示“清掉目标多余规则”。还原后的 `cli-data`
文件一律收紧到 `0600`（`run-cli.sh` 保留可执行位）。

退出码：`0` 成功 / `1` 运行期错误 / `2` 用法错误 / `3` Bot 不存在 / `4` Bot 已删除 /
`5` 目标目录不可写 / `6` 包损坏或校验失败 / `7` 口令问题 / `8` 账本写入失败。

## 9. 能力范围（capp_t）与离线发行包

### 9.1 capp_t：把委派令牌收窄成显式范围

`capp_t` 是逗号分隔的 `domain:action:target_pattern` 授权清单（≤ 2048 字符、≤ 32 条）：

```
file:read:/workspace/*            # 只读工作区
net:https:api.telegram.org        # 只准 https 到该主机（支持 *.telegram.org）
im:send:telegram                  # 只通过 Telegram 外发
command:exec:git *                # 只准 git 子命令
calendar:write:*                  # 粗粒度动作通配
*:*:*                             # 显式全权（等于不设范围）
```

- 域与动作：`file:read|write`、`net:http|https`、`im:read|send`、`command:exec`、
  `plugin:event|hook`、`calendar:read|write`、`workflow:run`、`config:write`、
  `memory:write`、`agent:dispatch`。目标按规范化后的 realpath / 小写 host / IM 平台前缀
  匹配，`net` 的动作必须与 URL scheme 一致。
- **范围是天花板，不是增量拒绝**：先按画像与三级白名单判定，放行后再与范围取交集。
  画像白名单、`resource_gate` 一次性签名、插件优先级都不能复活范围外调用；被阻断的
  调用返回 `scope_violation`，工具循环直接终止，不会生成审批卡。
- 非法声明 fail closed：未知域/动作、相对路径、`..`、shell 元字符、超长或超条数一律
  拒绝；运行时遇到坏声明记 `invalid:<code>` 并按拒绝处理，不当作“没设范围”。
- 令牌级范围存 `bots.capability_scope`，管理员用
  `GET|PUT /api/admin/bots/{bot_id}/scope` 读写（写操作审计 `token.scope.update`）；
  工具循环的 `run(..., capp_t=...)` 可再附一层会话级范围，两者取交集。
- 越界审计动作 `capability.scope_violation` 只写能力名、`domain:action` 与 Bot id，
  不落路径、命令或聊天正文。没有携带 `capp_t` 的部署行为完全不变。

### 9.2 版本号与自动发行包

- 根 `VERSION`（语义版本，初始 `1.0.0`）是唯一来源：`/api/health`、`/healthz`、
  `/api/admin/status` 与 `python3 -m app.main --version` 都读它。
- `scripts/build-release.sh [--out DIR]` 只从 `git ls-files` 收集跟踪文件，排除 `.git/`、
  Python 缓存、`.venv`、`node_modules`、`.env`、密钥、SQLite 运行态与全部未跟踪文件；
  产物为 `popopx-bot-studio-<VERSION>.tar.gz`、`BUILD-MANIFEST.json`
  （`popopx.release.manifest.v1`：版本 / commit / describe / dirty / 文件数 / 字节数）与
  `SHA256SUMS.txt`。脚本自检必需文件、禁止条目与归档内 `VERSION` 一致性。
- `.github/workflows/release.yml`：推送 `v*` 标签触发；先跑全量自检（计数门禁），
  再校验标签等于 `v$(cat VERSION)` 与 `GITHUB_SHA`，构建后 `sha256sum -c`，最后用
  `gh release create/upload` 发布三个产物。
- 发版流程：改 `VERSION` → 提交 → `git tag v1.2.3` → `git push origin main --tags`。

```bash
scripts/build-release.sh --out /tmp/release
ls -l /tmp/release   # tar.gz + BUILD-MANIFEST.json + SHA256SUMS.txt
```

## 10. 自检

```bash
cd studio
../.venv/bin/python -m app.main --self-test                 # 全量
../.venv/bin/python -m app.main --self-test --group bundle  # 单组
../.venv/bin/python -m app.main --check                     # 只看配置/权限/依赖
```

| 分组 | 断言 | 覆盖 |
| --- | --- | --- |
| `config` | 62 | 环境解析、回环约束、权限告警、Mac Node/话术端点非法值拒绝 |
| `database` | 110 | 账本 CRUD、v1..v17 迁移、软删除、插件配置、提案/协商/访客表、工作流与日程协商表 |
| `agent_ledger` | 153 | 提案与协商状态机持久化、审计写入、忙闲缓存、幂等，以及 v7 的 11 态任务行与 v6 旧行逐条映射（含 11 态词表、派生 `outcome`、`timeout` 错误码补齐） |
| `ws_protocol` | 103 | 行协议帧、指令语法、探活命令与错误帧唤醒、异常与超时 |
| `supervisor` | 86 | 端口分配、隔离目录、包装脚本与首启名片、重连退避 |
| `provisioning` | 76 | 建 Bot、`/_address`、名称与头像保留、复启与冷备复活幂等 |
| `rules` | 60 | exact/prefix/regex/default 匹配与优先级 |
| `router` | 78 | 关键词路由、工单号、模板与冷却 |
| `gateway` | 94 | 入站管线、插件派发、更新缓冲 |
| `plugins` | 114 | 发现、生命周期、掩码、隔离与计数（含 `personal_agent`、`welcome_guide`） |
| `presets` | 594 | `welcome_guide_bot` 预设白名单（策略逐字、21 语种占位符/外语检查、篡改拒绝）、落地 Bot 与每 Bot 插件配置、三选一原生卡片、`::CB::ppxalt` 与 Ed25519 签名回执（篡改/换钥/跨会话拒绝）、`demo_burn` 的 ttl 贯通，以及零留存按 Bot 脱敏（同网关普通 Bot 原文入库作对照） |
| `open_api` | 119 | 五个方法、鉴权、幂等、长轮询、webhook |
| `web_admin` | 152 | 控制台路由、CSRF/Cookie、越权与审计 |
| `i18n` | 444 | 21 语种完整性、RTL 元数据、协商、欢迎语、页面注入 |
| `web_live` | 60 | 真实 ASGI 生命周期、WebSocket、冷备往返、隐私二维码 |
| `invite_codec` | 121 | HKDF/ChaCha20 标准向量、service-suite 密钥与编解码参数逐字节对齐、两条跨仓向量在脱敏示例主机下重新封装、`URI_SCHEMES` 白名单（旧 `smp://` 向量拒绝解码/编码）、`/i/v1/` 路径主机校验、随机 nonce、明文不泄漏、篡改拒绝 |
| `orchestration` | 406 | 进程内跨 Agent 派发的策略闸（默认拒绝、跳数、成环、并发）、11 态生命周期与派生 `outcome`、审批闸（批准续跑/拒绝/挂起取消）、执行画像（夹取、零留存/`ephemeral`、三级资源白名单与旧键兼容、画像源故障降级）、工作区清理回调（映射/抛错/非映射、拒绝侧同样触发）、超时熔断、异常脱敏、子 Agent 结果落库前清洗、结果聚合与部分成功、取消、回放与任务树、`task_stats`、四个 `/api/v1/tasks` 端点，以及五个投影（profile/reply.compose/router/calendar mask/workspace.summarize）在真实装配栈上的非桩验证 |
| `qrcode_diag` | 129 | `/qrcode` 与 `/qr.png` 的 404/409/401 封套分家、2048 字节封装上限与 1663 字节二维码容量上限的边界、nonce 每次不同、`contact_address` 回落、`box` 参数夹住、落盘权限 0700/0600，以及控制台降级抽屉的装配顺序（先清残留→请求→409 仍开抽屉） |
| `bundle` | 281 | 冷备导出/校验/篡改/跨账本迁移/幂等、CLI `invite` 与 `--raw-links` |
| `eco_cards` | 89 | `::POPOPX_ECO::` 卡片与 `::CB::` 回执编解码、越界字段拒绝 |
| `ics` | 65 | RFC 5545 转义、UTC 时刻、UID/DUMPSTAMP、时长与跨天 |
| `install` | 288 | 脚本语法与旗标、干跑、服务用户主组与 `--group` 一致性（含真跑 `create_service_user` 的无桩探针）、回环与零二进制捆绑、内置权重清单校验、无桩残留 |
| `mac_node` | 201 | 严格回环与 SSRF 阻断、`X-PPX-Token`、状态/忙闲/approve、超时与降级 |
| `a2a` | 223 | 掩码投影、`FORBIDDEN_KEYS` 闸、HMAC 签名与重放、时区求交、状态机 |
| `guest_portal` | 598 | 令牌签发/验签/过期/撤销/次数预算、并发领取、脱敏空档、.ics 门槛、页面转义与 RTL |
| `agent_engine` | 6108 | Needle 3 抽取与确定性回退、权重 SHA-256 门禁、偏好规则、22 类 × 21 语种话术、任务卡四型载荷与去重/回调、推理桥降级、密钥卫生 |
| `agent_console` | 396 | `/api/agent/*` 与 `/book/*` 路由、鉴权、面板数据结构（含执行画像与任务段）、21 语种词条 |
| `security` | 172 | 工具输出零宽/ANSI/双向覆盖剥离、`::POPOPX_SYS::` / `::POPOPX_AGENT::` / `::CB::` 等伪帧中和、不可信边界与截断预算、结构化递归清洗；文件/命令/域名三级白名单（穿越、符号链接、shell 元字符、URL userinfo 与通配语义）、越界转审批卡、Ed25519/HMAC 验签与单次消费、过期与待审上限、审计只留 SHA-256；成果扫描/暂存/清单复核、结果卡文件元数据与清单哈希、`zero_retention` 投递后清场、哈希不符拒发 |
| `workflow` | 62 | 图谱校验（环路/自环/悬空/无触发/无输出/不可达）、保存与加载回显、更新连图谱带画像一起落库、`ExecutionProfile` 默认拒绝与白名单放行（保存与执行两处）、审批挂起与恢复、运行轨迹按拓扑序、导出/导入模板摘要一致，以及行业模板目录（恰为两个 DAG、只用已实现节点、默认可执行、401/400/404 与经导入接口落库） |
| `schedule_negotiate` | 82 | `popopx.schedule.negotiate.v1` 状态机（propose/counter/consensus/confirmed/declined）、冲突重算与交集、脱敏载荷零泄漏（正文/标题/邮箱/地点/篡改重签拒绝）、双方双签回执闭环 |
| `im_bridge` | 200 | Telegram secret token、WhatsApp `X-Hub-Signature-256`、企业微信 SHA1/AES-CBC 四条入站验签路径与 URL 验证；伪造帧/零宽/边界逃逸消毒；出站未批零发送、`::CB::` 无签名点击不放行、HMAC/Ed25519 单次放行、篡改正文与重放回执拒收；管理员视图/审批卡/审计零明文凭据与 0600 落盘 |
| `governance` | 92 | 统一能力闸门的逐工具分层（未知/写/敏感默认拒绝、拒绝清单优先、资源目标三级白名单、一次性 `resource_gate` 放行、回环网络例外）；插件总线在执行前拦截并计数、拒绝只写空正文日志、普通插件不受连带影响；定时公告与运行时卡片/回执直发同样先验权再外发；Needle 识别意图与 Dispatcher 验权分离（拒绝仍留抽取审计且零外发）；令牌轮换/吊销后旧令牌下一请求即 401；管理员审计覆盖 Bot 创建/更新/删除、插件配置、三级白名单、工作流保存与令牌操作，只落字段名，导出无明文密钥、画像值或聊天正文 |
| `agent_tooling` | 221 | 受控多步循环：只读白名单自动执行、工具输出剥离伪帧/零宽并加不可信边界、写/外发挂起、HMAC 与 Ed25519 一次性放行、公钥 TOFU、拒签/超时/显式红线安全终止、步数上限；多 Provider 注册表：AES-GCM 落库、`****` 末 4 位、5xx 切换与不含密钥的审计、回环/域名探测策略；版本快照递增与回滚审计；correlation 回放聚合与零明文导出；字段加密旧明文就地迁移与坏密文 fail-closed |
| `capability_scope` | 102 | capp_t 词法与规范化、非法声明 fail closed（未知域/动作、相对路径、`..`、shell 元字符、超长/超条数）、Dispatcher 交集语义（画像白名单与 `resource_gate` 都不能复活范围外调用）、工具循环硬阻断且不推审批卡、会话级范围与库内范围取交集、审批期间收窄范围后恢复被拒、非法 `capp_t` 拒绝启动、越界审计只落能力名与 `domain:action` |
| `release_packaging` | 72 | `VERSION` 语义校验与回退、`/api/health` `/healthz` `/api/admin/status` 版本一致与 schema 17、scope 管理路由（401/404/400、规范化、清空、审计字段名）、发行脚本语法与可执行位、只收 git 跟踪文件（未跟踪哨兵/`prompt.md`/缓存/密钥/库文件不进包）、清单计数等于归档文件数、`SHA256SUMS` 用 hashlib 二次复核、归档内版本一致 |
| `hardening` | 148 | P0 加固（真实路由与账本）：Query Token 策略、CSRF、凭证加密、身份边界与 A2A 审计 |
| `p1_hardening` | 305 | P1 加固（真实实现）：Docker 非 Root/回环/零捆绑静态契约、ReDoS 安全正则、Cron 语法、路径沙箱、命令执行限制、SSRF 阻断、崩溃安全 SQLite、工具隔离、审批安全与访客门户边界 |
| `p2_engineering` | 173 | P2 工程化：滑动窗口限流（真实 429 与 `Retry-After`）、工具/工作流可靠性、模块 Facade 与 API 契约断言 |
| `p3_engineering` | 200 | P3 工程化：多阶段容器契约、配置加固（掩码、生产环境弱令牌拒绝）、`/health` `/ready` 语义、真实 CLI 备份/恢复往返（0600/完整性/保留策略/拒绝降级）、审计操作者指纹与工作流/工具审计行，以及文档/社区契约（运维 Runbook、插件与 IM、生态边界、PAP 解除清单、手工联调脚本、Issue 模板、发布说明） |
| `pap_eco` | 223 | Service Suite PAP v1 逐字节向量（canonical JSON、签名前像、Ed25519、§4.1 签名）、信封拒绝码、URL 策略、注入传输的 register/dispatch/task/callback；Mac Node `field=value` 签名体、12 键任务信封、钉钥回调与 ±120 s/重放/结果白名单；mDNS 报文解码（压缩指针、畸形包）与派发端 nonce 单次消费、0600 挂起/结果文件与审计字段名；管理端/机器端路由鉴权与拒绝路径 |
| `auto_update` | 225 | 版本/预发布排序、`SHA256SUMS` 形状、分离签名轮换/篡改、URL 白名单与 ≤4 次校验重定向、tar 解包攻击（绝对路径/`..`/链接/设备/前缀不符/VERSION 与清单不符、setuid 剥离）、check/prepare 失败清理 staging、两次 rename 的热替换保留 `.env/.venv/var/dist`、重启失败回滚、`recover_on_start` 全相位，以及真实 `sign-release-asset.py` CLI（0600 keygen、拒绝覆盖、env seed、verify/篡改/错钥） |
| `task_lifecycle` | 63 | 非法跃迁与终态锁（已拒绝/过期/吊销不再回到执行链）、幂等键、Ed25519 绑定审批（异种子/篡改范围/目标集不符/过期/撤销/一次性）、事务 Outbox 离线补发与退避、回调幂等，以及全账本列的零明文审计普查 |
| `eco_adapters` | 71 | mDNS 候选保持 `DISCOVERED` 直至指纹钉扎信任、派发前 SSRF 重验、PAP Node 信封/回调验签（±120 秒时间窗与持久化 nonce）、Service Suite 数据最小化（正文键拒收、密钥掩码、穿越引用拒绝）与密钥轮换/吊销、任务卡片与 `::CB::ppxok/ppxno` 审批回执 |
| `platform_runtime` | 87 | 执行器契约以 `LocalExecutor` 加注入传输的远端替身做端到端验证（远端回执绝不算成功、`supports_cancel=False` 如实上报；provider/mcp/plugin 是生产注册实现，本轮未接真服务）、16 态任务事实源、派发载荷贯通、一次性审批只消费一次、重复提交幂等、作业租约/心跳/指数退避/最大次数/DLQ/崩溃恢复、真实取消与迟到结果对账、重启后仍有效的限流历史，以及跨编排器实例的 nonce 重放拒绝 |
| `workflow_engine_v2` | 89 | 草稿 → 不可变发布 → 回滚，运行记录版本/输入输出/执行器/耗时/错误/`trace_id`，节点记录以 `(run,node,attempt)` 为主键，串行/并行/条件/有界循环/子流程/数据映射，Retry/Fallback/Catch，审批暂停与检查点续跑，Cron 桶去重与事件触发，工具拒绝收敛为 `tool_denied` 而非 `workflow_crashed` |
| `tool_registry` | 50 | 统一工具 schema（权限、超时、风险级、版本）、每 Bot 授权交集、文件与域名作用域解析后 fail-closed、配额与滑动窗口限流、每 Bot 加密 Secret 封装柜与跨 Bot 拒绝、Ed25519 签名执行回执 |
| `ops_center` | 81 | 六面板数据形状（Bot Fleet、Workflow Monitor、Task Center、Integration Center、Security Center、Resource Center）、按 `trace_id`/`task_id`/`correlation_id` 串联的 `trace`、适配器 enabled/configured/reachable 如实展示、一次性探测与开关语义，以及 401/422 边界 |
| `signed_update` | 380 | `release-manifest.json` 模式/签名矩阵（通过、篡改、错钥、垃圾数据、逐字段非法值）、受信公钥 env/内置解析与指纹、manual/security_only/auto 策略判定、双目录启动/staging/切换/回滚/清理与外来符号链接、权限拒绝、0600 journal 合并语义、Worker 排空等待与超时审计及停止认领、物理数据库备份（精确文件名、0600、完整性、复用、坏备份拒绝）、网络篡改矩阵（SUMS/清单/归档/BUILD-MANIFEST 签名、版本与摘要漂移、穿越、重定向、staging 清理）、切换成功、健康失败数据库还原与启动/停止/备份失败、服务端 apply/rollback 的 journal 与 spawn 失败恢复、运营中心更新 API（鉴权、confirm、grace、trace 时间线、无更新器 503），以及真实 CLI（`status --json`、无 `--yes` 拒绝 apply） |
| `quickstart` | 121 | 空数据目录零配置引导（一次性高熵管理员令牌 0600 落盘且幂等复用、field/eco 密钥生成、严格模式不生成任何密钥且不落令牌文件）、5 套行业模板、用生成令牌冷启动直达管理 API、模板绑定的 `builtin_starter` 回答（意图、来源、可读兜底）、带人设/工具/已发布工作流的 Bot 创建、连接 URI（`popopx://bot/…?fp=sha256:…&pap=…`）与方形二维码矩阵，以及 Live Playground 审批闭环（待决绑定、放行与拒绝、事后无待决项） |
| `setup_wizard` | 131 | `/setup` 真实路由状态机：回环直连且无转发头时免令牌，反代/远程来源必须携带现有令牌（401 与限流），三种模式（loopback / `tunnel` / `domain`）的域名/host/端口校验与弱口令拒绝，配置优先级（进程环境 > 向导托管 `studio.env` > 仓库 `.env`），`studio.env` + `admin.token` + `setup.state.json`（提交点最后写）三文件 0600 原子落盘，永久防重装锁（二次提交 `403 setup_already_completed`、文件字节不变、`GET /setup` → 302）与免重启的活令牌轮换，外部配置拒绝（production / 严格密钥 / 显式令牌 → `403 setup_requires_external_config`），带端口/域名插值的中英双语七步 Cloudflare Tunnel 指南，以及 `install.sh` 契约（`bash -n`、`--help`、`--check`、零副作用的 `--dry-run`、`--port` 边界）与向导页离线资源、一键复制保证 |
| 合计 | **14564** | 50/50 组 0 失败，退出码 0 |

## 11. 运维与安全注意

- 控制台口令是唯一门槛，请始终只绑回环或用反代加 TLS；`--lan` 是可显式审计的决定。
- `.env` 必须 `0600`，`STUDIO_DATA_DIR` 必须 `0700`；`--check` 与启动时都会告警。
- 软删除的 Bot 仍占用其名称与控制端口，详情接口返回 `status:"deleted"` 而非 404。
- 备份目录请自行加密与限权；冷备包内含 Bot 身份材料。
- 严禁使用不存在的 `/address`、`/auto_accept` 指令；地址与接受隐身一律走
  `/_address 1`、`/_address_settings 1 {...}`，且 `acceptIncognito` 保持 `false`
  以保留 Bot 自身名称与头像。
- 名片归属只以 `/users` 列表裁定，不采信错误文案：`/user` 在无活动 profile 时可能回
  `noActiveUser` 错误帧，也可能回 `activeUser` 且 `user: null`，两种形态都必须退到
  `/users` + `/_user <id>` 复用既有名片。库里已有 profile 时绝不发 `/_create user`
  （`CreateActiveUser` 会回 `userExists`），改名也不会静默覆盖既有名片。
- 冷备还原后的 cli-data 带的是原 profile，Studio 重启（`boot()`）与 Web 端重启同一个 Bot
  都必须直接复用；`--user-display-name` 只在空库首启注入，常驻会让「改名」变成「CLI 起不来」。
- 替身数据不在冷备包里：`export_bot_bundle.py` 只打包 `cli-data/` 与账本里的规则/路由，
  每 Bot 的 `agent/preferences.json` 要单独备份——它和 `cli-data` 一样是 `0700/0600`，
  但丢了只能重配。
- **访客链接本身就是凭据**：谁拿到 `/book/<token>` 谁就能占一次名额。只走私信或加密渠道分发，
  按需 `revoke`；轮换 `GUEST_SECRET` 会让全部已发出的链接立刻失效（这是预期行为，不是 bug）。
- 轮换 `MAC_NODE_TOKEN` 后必须同步 `.env`，否则 `approve` 全部失败；桥的失败只会退回模板话术
  并在审计里记 `approve_failed`，日历不会被悄悄改坏，但提案会停在 `pending`。
- A2A 不引入新的信任根：能在 SMP 队列里写出那帧的，本来就只有已配对的对方，因此签名密钥
  就是对端会话密钥。协商审计只写 id、计数和原因码，正文与标题不落审计。
- 想让替身彻底离线：`REASONER_ENABLED=0` 即可（话术全走 21 语种模板，链路不联网）；
  `MAC_NODE_ENABLED=0` 时确认落库与忙闲读取都退到本地掩码缓存，卡片流程仍然完整。

## 12. 许可

AGPL-3.0-only，详见 `LICENSE`。本仓库不分发任何 `popopx-chat` 二进制。

内置的第三方模型资产：`studio/assets/models/needle3.cact` 及其 `config-needle3.json`，来自
Cactus-Compute 的 Needle 3 权重，SHA-256 `c9d915eca282ed42d1a09b143b592adb4cc6744ffe2d294adf5cfc5548170c38`
（35,335,380 字节），许可为 **Apache-2.0**，原文 `studio/assets/models/LICENSE-needle3.txt`
（SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`）。署名沿用清单原文：
*Needle 3 weights (c) Cactus Compute, Apache License 2.0. Not authored or endorsed by the POPOPX project.*
本仓库随附该权重与清单、不下载分发；删掉 `studio/assets/models/needle3.cact` 后 Studio 仍能工作——
`needle_assets` 校验不过会退回内置的确定性抽取器（第 5.1 节），只是不再使用端侧模型。

联系方式：chat@popopx.chat · https://popopx.chat
