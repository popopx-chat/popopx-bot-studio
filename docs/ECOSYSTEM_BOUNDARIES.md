# 生态职责边界（Bot Studio / Service Suite / Mac Node / Embedded / 客户端）

本仓（POPOPX Bot Studio）只对**自己**的行为负责。跨产品能力按 PAP v1 或
HTTP/Open API 对接；对端未接线时，本仓的本地能力仍然可用。本文用于回答两个
常见问题：“我该装哪一个？”、“出问题时该找哪一端？”。

> 边界口径：本仓的模块、路由与数据模型以代码与 `docs/` 为准；Service Suite /
> Mac Node / Embedded / 客户端的内部实现不在本仓，具体版本能力以各自仓库与门户
> 为准。本文不把“协议级通过”写成“真机已验证”。

## 1. 一张表看懂职责

| 产品 | 一句话职责 | 主要数据 | 典型部署 | 不负责 |
| --- | --- | --- | --- | --- |
| **Bot Studio**（本仓） | 自托管 Bot 工厂与 Agent 工作台：多 Bot 监管、规则/路由、工作流、工具与审批、统一任务账本、Operations Center | SQLite 账本（Bot、任务、审批、审计、工作流、工具注册、限流）、Bot 隔离目录、本机密钥 | 单机单进程，loopback 监听 + 反代 | 不提供平台身份、不托管公共消息库、不捆绑 `popopx-cli`、不做跨机调度中心 |
| **Service Suite** | 服务号/频道/商店与调度网关：对外服务目录、订阅/订单、任务调度与回调 | 平台侧服务与订单数据 | 可达的 hub（HTTPS） | 不代替 Bot Studio 做本地编排/审批；不持有本机 Bot 密钥 |
| **Mac Node** | 本机算力节点：推理、摘要、媒体处理等重型任务 | 本机模型/媒体、节点私钥与公钥 | macOS 本机/局域网节点 | 不保存 Bot 账本、不做业务规则、不决定审批 |
| **POPOPX Embedded** | 端侧/嵌入式接入形态：在受限环境中提供协议/身份/轻量代理 | 端侧身份与本地缓存 | 设备/嵌入环境 | 不承担 Bot Studio 的多 Bot 编排与完整账本 |
| **POPOPX 客户端** | 聊天与会话入口：消息收发、卡片/回执展示 | 本地会话与消息 | 手机/桌面客户端 | 不运行 Bot 逻辑、不持有平台管理员令牌、不做任务编排 |

## 2. Bot Studio 的边界（本仓承诺）

**做**：

- 在本机进程 + SQLite 内闭环：建 Bot、规则/路由、工作流 Draft/Published/Run、
  统一 16 态任务、审批、取消、恢复、审计；
- 统一执行器（local / provider / mcp / plugin / remote_node / external_service）
  与派发 Worker（租约/心跳/退避/DLQ/恢复）；
- Operations Center 六面板与只读 `status()` / 显式 `probe()` 的适配器状态；
- PAP v1 四条可选通道（Chat / Node / Service / External PAP）。任一条断连只影响
  该通道，本地执行路径不引用适配器；
- 把外部正文/IM 入站当不可信数据，外发默认人审。

**不做 / 不承诺**：

- 不做平台身份与中心化消息库；不代替 Service Suite 的目录/订单；
- 不代替 Mac Node 的模型推理与媒体处理；
- 不把 `popopx-cli` 打包进发行物；没有 CLI 时 Bot 生命周期操作降级；
- 不做多实例共享数据目录；不支持横向扩容；
- 不保证与真实对端的在线互通，直到 `docs/PAP-V1.md` §7 的 Unblock Criteria
  逐条满足。

## 3. 三条主要接缝

### 3.1 Bot Studio ↔ Service Suite（PAP v1，JSON 信封）

- 本端是**调用端**：`PapSuiteClient` 用 `X-Admin-Token: ECO_SUITE_TOKEN` 调
  hub 的 `register` / `dispatch` / `tasks/{id}` / `callback`；
- hub 也可向本端投 `POST /api/pap/v1/bot/tasks`（只接受
  `bot-studio.status.read`、空 payload、可信来源钉扎公钥）；
- 信封九键、canonical JSON、Ed25519 raw b64url；nonce 单次消费，重放 409；
- payload 在 hub 是明文：只放引用与短状态，**不放密钥或聊天正文**；
- 对端 PAP 接收端已在 `popopx-service-suite` `main @ 1f9d3e4` 合入；真实
  register/dispatch/callback 往返仍 **BLOCKED**，解除条件见 `PAP-V1.md` §7.2。

### 3.2 Bot Studio ↔ Mac Node（PAP v1，`field=value` 信封）

- 本端派发 12 键任务信封（`llm.inference` / `text.summarize` /
  `media.process`），`X-PPX-Token: ECO_NODE_TOKEN`；
- 节点回调只允许摘要/计数（`output_sha256` / `output_bytes` /
  `output_characters` / `fields`），**永不回传正文**；
- 回调用钉扎 `ECO_NODE_PUBKEY`、±120 s 时间窗、`message_id` 去重；
- 连接主路径是 `ECO_NODE_URL` + 钉扎公钥（`ECO_NODE_PUBKEY`）；mDNS 只给可选
  候选，不自动信任、不自动连接；当前 Mac Node `main @ cb454ef` 仍无 Bonjour 广播；
- 对端 PAP 接收端已在 `popopx-mac-node` `main @ cb454ef` 合入；真实节点派发/回调
  与 mDNS 发现仍 **BLOCKED**，解除条件见 `PAP-V1.md` §7.3 / §7.4。

### 3.3 Bot Studio ↔ 客户端 / Embedded

- 客户端/Embedded 通过 Chat 通道或 Open API 接入；身份、会话、卡片展示在客户端，
  任务状态与审批事实在 Bot Studio 账本；
- Bot Studio 不把管理员令牌交给客户端；客户端回执必须可被服务端验证，不能被
  模型或前端的“已点击”自述替代；
- Embedded 的具体协议版本与能力以该产品文档为准；本仓只在 PAP/Chat 边界上
  与其对接，不假设其内部实现。

## 4. 故障归属速查

| 症状 | 先看哪一端 | 说明 |
| --- | --- | --- |
| 本地建 Bot/工作流/审批失败 | Bot Studio | 看 `/ready`、审计与 Operations Center；与外部对端无关 |
| PAP hub 一直不可达 | Service Suite hub 与本端 PAP 配置 | `status().suite.configured`、URL 策略、token、回调可达性 |
| 节点无响应/回调验签失败 | Mac Node 与本端钉扎配置 | 公钥是否一致、时钟 ±120 s、地址策略、pending 记录 |
| mDNS 发现为空 | Mac Node 广播实现 | 当前 `main @ cb454ef` 仍无 Bonjour 广播；连接必须用 `ECO_NODE_URL` + 钉扎公钥，不要伪造候选 |
| 客户端看不到卡片/回执 | 客户端与本端 Chat 通道 | 先确认服务端任务状态；不要用前端自述改账本 |
| 外部 IM 收不到/发不出 | IM 平台与本端桥配置 | 看 429/403 拒绝码、原始 body 是否被反代改写、出站是否停在 `awaiting_user` |

## 5. “我该装哪一个？”

```text
只想在本机跑 Bot、规则、工作流、审批、任务账本        → Bot Studio
需要服务目录/订阅/订单/平台调度                      → Service Suite（另行部署）
需要本机模型/媒体算力                                → Mac Node（另行部署）
需要在设备/嵌入环境提供轻量协议与身份                 → POPOPX Embedded（按其文档）
只想聊天/看卡片                                     → POPOPX 客户端
```

可以只装其中一个：三者不是强制中央控制面。Bot Studio 在 Chat / Node / Suite
全部离线时，建单、编排、执行、取消、恢复仍应可用；反过来，Service Suite 或
Mac Node 也不依赖 Bot Studio 才能启动。跨产品联动是**可选增强**，不是运行前提。

## 6. 版本与兼容

- PAP 协议版本是 `PAP_PROTOCOL_VERSION = "pap.v1"`，与产品 `VERSION`
  （当前 `1.2.0`）解耦；
- 本仓 `v1.2.0`（schema v15）**不含** PAP v1 调用端；PAP 从 `main`
  （v1.3.0-ready，schema v17，调用端自 `ad55933` 起）开始提供。对端基线：
  Service Suite `main @ 1f9d3e4`、Mac Node `main @ cb454ef`，两端 PAP 接收端均
  已合入各自 `main`（均未打对应 Tag）；
- 端口、回调端点与逐方向 payload 边界见 `PAP-V1.md` §6.1 的兼容性矩阵；
- 产品版本升级不自动改变信封字节；协议字段/签名规则变化必须单独审计并更新
  规范与测试向量；
- 对端版本不兼容时，只应影响对应适配器的 `status()`/`probe()`，不允许拖垮本地
  执行路径；
- 真实互通验证必须以两端版本 + 提交 SHA + 可复现证据记录，解除 BLOCKED 前不得
  在 README/门户写成“已完成”。
