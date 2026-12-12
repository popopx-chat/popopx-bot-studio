# PAP v1 生态调用

Bot Studio 作为**调用端**接入 PAP（POPOPX Agent Protocol）v1，同时面向两个
互不兼容的线协议实现。两者共用 `ECO_*` 配置前缀，但信封、签名体与路由都不同；
代码层**不做桥接**，调用方必须显式选择通道。环境变量清单见
[ENVIRONMENT.md](./ENVIRONMENT.md) §7。

| 通道 | 对端 | 协议形状 | 本端代码 |
| --- | --- | --- | --- |
| Service Suite hub | `popopx-service-suite`（`main @ 1f9d3e4`，PAP 接收端已合入） | 九键 JSON 信封，canonical JSON 签名 | `pap_suite.py` |
| Mac Node worker | `popopx-mac-node`（`main @ cb454ef`，PAP 接收端已合入） | 12 键 JSON 信封，`field=value` 文本签名体 | `pap_node.py` |

> 对端状态（2026-12-13 复核）：Service Suite（`main @ 1f9d3e4`）与 Mac Node
> （`main @ cb454ef`）的 PAP 接收端均已合入各自 `main`。本仓当前唯一阻塞是
> **跨端真机/实服务往返验收尚未执行**（**BLOCKED**），不是对端缺少接收代码；
> 协议级自检、注入 transport 与替身进程都不能解除 BLOCKED。验收入口见 §7 与
> `scripts/verify_pap_interop.py`。

门面是 `eco_dispatcher.py` 的 `EcoDispatcher`：管理路由只写能力名、task_id 与
结果码到审计，payload/token/正文一律不落账。

## 1. Service Suite 通道

### 信封与签名

九键闭集，缺一或增多都拒绝（`envelope_field_missing` / `envelope_field_unknown`）：

```json
{
  "pap_version": "1.0",
  "task_id": "pap_vector_0001",
  "source_product": "bot-studio",
  "target_capability": "mac-node.llm.inference",
  "payload": {"max_tokens": 64, "model": "popopx-small", "prompt": "hello"},
  "issued_at": 1793000000000,
  "expires_at": 1793000300000,
  "nonce": "vector_nonce_00000001",
  "signature": "…64 字节 base64url…"
}
```

- 签名前像：`b"popopx.pap.v1\n"` + `canonical_json(去掉 signature 的信封)`；
  canonical JSON 为排序键、紧凑分隔符、`ensure_ascii=False`。
- Ed25519 为 **raw 32/64 字节 base64url、无 padding**（`pap_crypto.py`）。
- 规范 §4.1 的测试向量（种子 `AAECAwQ…Hh8`、公钥
  `A6EHv_POEL4dcN0Y50vAmWfk1jCbpQ1fHdyGZBJVMbg`）在
  `pap_suite.TEST_VECTOR_*` 中逐字节固定，签名
  `oaCvcRH_…mLCA` 与签名前像 SHA-256 都有断言；任何实现差异都会在自检里翻红。

### 逐条校验

| 字段/规则 | 约束 | 拒绝码 |
| --- | --- | --- |
| `pap_version` | 必须 `1.0` | `pap_version_unsupported` |
| `task_id` | `^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$` | `task_id_invalid` |
| `source_product` | 闭集 `bot-studio` / `service-suite` / `mac-node` / `client` | `source_product_unknown` |
| `target_capability` | 2–8 段小写点分 | `target_capability_invalid` |
| `payload` | JSON 对象、深度 ≤12、禁浮点、canonical ≤64 KiB | `payload_*` |
| 有效期 | `0 < expires_at - issued_at ≤ 15 min` | `envelope_lifetime_invalid` |
| 时钟 | `issued_at` 不得超前 5 min；`now ≥ expires_at` 即过期（HTTP 409） | `envelope_issued_in_future` / `envelope_expired` |
| `nonce` | `^[A-Za-z0-9_-]{16,64}$`，本端按（来源, nonce）单次消费 | `nonce_invalid` / `replayed_nonce` |
| `signature` | 64 字节 base64url | `signature_invalid` |

构造端在签名前先用同一套 `validate_envelope` 自检，坏形状不会发上线。

### 本端发起的调用

`PapSuiteClient` 使用 `X-Admin-Token: ECO_SUITE_TOKEN`，路由：

- `POST /api/v1/pap/register`：上报 `agent_id`、`product`、`public_key`、
  能力 `["bot-studio.status.read"]` 与回调
  `ECO_CALLBACK_BASE_URL + /api/pap/v1/bot/tasks`；
- `POST /api/v1/pap/dispatch`：带签名信封派发能力任务；
- `GET /api/v1/pap/tasks/{task_id}`：查询任务；
- `POST /api/v1/pap/callback`：本端作为被调度方的签名回执。

URL 策略：远端必须 `https` 且端口 443，回环允许 `http`；拒绝 userinfo、
fragment 与控制字符。真实 transport 不跟随重定向（3xx = `redirect_blocked`），
响应上限 2 MiB。

### 本端作为被调度方

hub 投到 `POST /api/pap/v1/bot/tasks` 的信封只接受能力
`bot-studio.status.read` 且 `payload` 必须为空。校验顺序：形状 → 可信来源
（`ECO_TRUSTED_SOURCES` 里该 `source_product` 的钉扎公钥）→ 签名 →
nonce 单次消费。随后本端用同一身份异步发送 `succeeded` 回执，回执 payload
只允许 `status` / `result` / `error`（`failed` 必须带 `error`）。

hub 不做发现、也不做加密：payload 在 hub 是明文，因此调用方只放引用与短状态，
不放密钥或聊天正文。

## 2. Mac Node 通道

### 12 键任务信封

```json
{
  "pap_version": "1.0",
  "message_id": "pap-msg-…",
  "task_id": "pap-task-…",
  "sender": "bot-studio",
  "sender_key": "<base64url 公钥>",
  "target_node": "",
  "capability": "llm.inference",
  "issued_at": "2026-12-10T00:00:00Z",
  "callback_url": "https://…/api/pap/v1/node/callback",
  "payload": {"prompt": "…", "text": "", "model": "", "media_base64": ""},
  "payload_sha256": "…64 位小写十六进制…",
  "signature": "…"
}
```

- `payload` 必须且只能包含 `prompt` / `text` / `model` / `media_base64`
  四个字符串键；`prompt`/`text` 各 ≤65,536 字符，canonical payload ≤8 MiB。
- 载荷摘要 `payload_sha256` 是 Swift `NodeJSON` 排序键紧凑输出的 SHA-256，
  并把 `/` 转义成 `\/`（`canonical_payload`）；空 payload 的摘要
  `1e4a3c56…7e64` 有固定断言。
- 签名体是逐行 `field=value` 文本（`pap-task.v1` 起头，`\`、换行按 worker
  规则转义），与 Service Suite 的 canonical JSON 完全不同。
- 能力闭集：`llm.inference` / `text.summarize` / `media.process`。
- HTTP 头 `X-PPX-Token: ECO_NODE_TOKEN`；路由
  `/api/pap/v1/tasks`、`/capabilities`、`/status`、`/registration`。

### 地址策略

回环永远允许。私网 IP 字面量必须同时满足：`ECO_NODE_ALLOW_PRIVATE=1`
**且** `ECO_NODE_PUBKEY` 已钉扎；link-local / multicast / unspecified 永远拒绝。
明文 `http` 只允许回环或已钉扎私网。`callback_url` 只允许 `https`（回环 http 除外）。

### 回调校验

节点回调投到 `POST /api/pap/v1/node/callback`，本端按以下顺序验证，全部通过才落盘：

1. 有对应的 pending 派发记录（否则 404 `task_not_found`）；
2. 12 键闭集、`task_id`/`capability` 与派发一致；
3. `sender_key` 必须等于 `ECO_NODE_PUBKEY`（403 `callback_key_mismatch`）；
4. `issued_at` 为 ISO-8601 UTC 整秒且在本端 ±120 秒内（403 `callback_outside_window`）；
5. `message_id` 未处理过（409 `callback_replayed`）；
6. `succeeded` 带 `result`、`failed` 带 `error_code` 且不带 `result`；
7. `result` 只能是 `output_sha256` / `output_bytes` / `output_characters` / `fields`，
   `fields` 的键限定为 `model`、`input_characters`、`summary_sentences`、
   `format`、`width`、`height`、`media_bytes`——**回调只带摘要与计数，永不携带正文**；
8. `metrics` 六字段齐全且时间戳/毫秒数合法；
9. 回调签名用钉扎公钥验证（403 `callback_signature_invalid`）。

同一任务已有终态回调时，新 `message_id` 的回调返回 409 `task_state_conflict`；
同一 `message_id` 重复投递视为幂等成功。pending 与 results 都是
`<data_dir>/pap/{pending,results}/<task_id>.json`，目录 0700、文件 0600，
写入走临时文件 + `os.replace`。

## 3. 发现与连接

**连接主路径只有一条**：显式配置 `ECO_NODE_URL`（以及 `ECO_NODE_TOKEN`），并在
`ECO_NODE_PUBKEY` 钉扎节点公钥。派发前会重新校验地址策略与钉扎位；未钉扎的候选
不会被自动信任，也不会自动建立连接。

`ECO_NODE_MDNS=1` 时，`POST /api/admin/pap/nodes/discover` 才会发一次 2 秒的
`_popopx._tcp.local` 查询并聚合 PTR/SRV/TXT/A/AAAA 记录（压缩指针有环检测），
但**只返回候选列表**。候选不会自动成为连接：操作员必须手工把选中的节点写进
`ECO_NODE_URL` 并钉扎 `ECO_NODE_PUBKEY`。`base_url()` 只挑回环或私网地址字面量，
`.local` 主机名不直接用于请求。

**当前对端不广播**：`popopx-mac-node` 的 `main @ cb454ef`（v1.1.0 草案）源码中
没有 Bonjour/NWBrowser 广播，因此真实环境里的 `discover()` 只会返回空表（或畸形
自测记录）。空列表不是配置错误，也不会自动连上任何节点；连接仍以
`ECO_NODE_URL + 钉扎公钥` 为准。

## 4. 本端 HTTP 面

管理路由（管理令牌；Cookie 会话需 `X-CSRF-Token`）：

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | `/api/admin/pap/status` | 配置概况（host、钉扎位、结果数），不含凭据 |
| POST | `/api/admin/pap/register` | 向 hub 注册 |
| POST | `/api/admin/pap/dispatch` | 派发 hub 能力任务（`capability`/`payload`/`ttl_ms`） |
| GET | `/api/admin/pap/tasks/{task_id}` | 查询 hub 任务 |
| POST | `/api/admin/pap/node/dispatch` | 派发 Mac Node 任务（`prompt`/`text`/`model`/`media_base64`） |
| GET | `/api/admin/pap/results?limit=` | 最近回调结果（上限 200） |
| POST | `/api/admin/pap/nodes/discover` | 一次 mDNS 发现（只给候选） |

机器路由（**不读管理令牌**，按平台+IP 限流、1 MiB 上限、
`application/json` 强制）：

- `POST /api/pap/v1/bot/tasks`：hub 入站任务，签名自证 + 可信来源表；
- `POST /api/pap/v1/node/callback`：Mac Node 回调，钉扎公钥 + 时间窗 + 重放表；
- `POST /api/pap/v1/tasks/node-callback`：**任务账本**的节点回调（body
  `{"node_id", "callback"}`；钉扎公钥验签 + ±120 s 时间窗 + `message_id` 持久化
  重放表），记账到统一任务状态机；
- `POST /api/pap/v1/tasks/suite-callback`：**任务账本**的 Suite 回调（body
  `{"service_id", "callback"}`；9 键信封验签 + `pap.callback` 能力归一 + nonce
  持久化重放表），记账到统一任务状态机。

任务账本路由与上文 legacy 路由**并行存在**：legacy 路由保持原有语义不变，
新路由只做「验签通过后的状态记账」，不改变任何信封或签名字节。

## 5. 任务集成面（统一编排）

跨产品的任务（Node / Suite）可走统一的 16 态任务账本；内部模型只负责编排与
审批，出站传输仍分别经 `PAPNodeAdapter` / `PAPSuiteAdapter` 按本文两套原协议
封包（绝不复用对方的签名算法）。管理路由位于 `/api/admin/tasks/*`、
`/api/admin/nodes/*`、`/api/admin/services/*`（管理令牌；legacy
`/api/admin/pap/*` 不变）。审批为 Ed25519 密码学绑定（域前缀
`popopx.task-approval.v1`），Chat 端确认卡片为 `popopx.taskcard.v1`，
回执沿用 `::CB::ppxok/ppxno_<task_id>`。细节见
[`docs/engineering/TASK-LIFECYCLE.md`](engineering/TASK-LIFECYCLE.md)、
[`E1-MAC-NODE.md`](engineering/E1-MAC-NODE.md)、
[`E2-SERVICE-SUITE.md`](engineering/E2-SERVICE-SUITE.md)、
[`E3-CHAT-INTEGRATION.md`](engineering/E3-CHAT-INTEGRATION.md)。

### 平台适配器（协议版本独立）

`PAP_PROTOCOL_VERSION = "pap.v1"` 只描述协议承诺，与产品 `VERSION` 解耦。
`ChatAdapter / NodeAdapter / ServiceAdapter / ExternalPAPAdapter` 四条通道
各自独立启停，任一通道断开、未配置或协议不兼容都只反映在自己的
`status()` 里（`enabled / configured / reachable / last_error`），
**本地 Agent 执行路径从不引用适配器**。`status()` 不建 socket，只有显式
`probe()` 才发一次带 5 秒超时的只读探测；探测失败不抛出、不阻塞调用方，
`reachable` 只会在 `not_configured / unknown / ok / failed / skipped` 中取值。
Operations Center 的 Integration Center 面板原样展示这些字段，
不会把「探测没做过」显示成「在线」。适配器不改任何 PAP 信封或签名字节。

## 6. 已验证与未验证

已验证（离线自检 `pap_eco` 223 条断言 + `platform_runtime` / `ops_center`
的适配器状态与探测断言 + 真实 CLI 签发）：规范 §4.1 向量
逐字节一致、信封拒绝码、URL 策略、注入 transport 的注册/派发/回执全链、
回调验签/重放/白名单、mDNS 报文编解码、管理/机器路由鉴权与拒绝路径、
pending/result 文件权限与审计字段名；四条平台适配器的独立开关、
状态如实展示与一次性探测语义。平台整体设计见
[`PLATFORM-ARCHITECTURE.md`](PLATFORM-ARCHITECTURE.md)。

**BLOCKED（未做真机/实服务互通，不得当作已完成）**：两端的 PAP 接收端都已合入
各自的 `main`，阻塞点只剩“还没在真实服务上跑过一次可复现往返”。

- 与真实 `popopx-service-suite` 进程的端到端调用——对端接收端已在
  `main @ 1f9d3e4`；本仓仍只有注入 transport 的协议级验证，需要可达的 hub 地址
  与 `X-Admin-Token` 才能做真实 register/dispatch/callback；
- 真实 `popopx-mac-node` 的 mDNS 发现——对端接收端已在 `main @ cb454ef`，但该
  版本源码仍没有任何 Bonjour 广播（无 NetService/NWBrowser），`discover()` 只能
  返回空表；
- 真实 Mac Node 任务派发与回调闭环——需要节点地址、`X-PPX-Token` 与钉扎公钥。

这些边界在 README 与 CHANGELOG 中同样标注为 BLOCKED；对端已合入接收代码不等于
互通已完成，只有拿到真实对端并能复现一次成功往返后，才可以把它们改为已验证。

### 6.1 跨产品兼容性与端口/回调路径

下表是 2026-12-13 对三方 `main` 的静态核对结果，**不是互通见证**。三端默认端口
只是出厂值；远程部署必须经反向代理 + `https`，并满足 §7.1 的传输与脱敏要求。

| 方向 | 本端最低基线 | 对端最低基线 | 对端入口（默认端口） | 回调端点 | 隔离 payload 边界 |
| --- | --- | --- | --- | --- | --- |
| Studio → Service Suite hub（register / dispatch / tasks / callback） | `main @ 5116add`（v1.3.0-ready，schema v17；PAP 调用端自 `ad55933` 起；`v1.2.0`/schema v15 无 PAP） | `main @ 1f9d3e4`（PAP 调度器自 `924dba2` 合入；v1.2.0 草案未打 Tag，最新 Tag `v1.1.0` 无 PAP） | `http://127.0.0.1:8080`（`POPOPX_GATEWAY_PORT`）；`POST /api/v1/pap/register`、`/dispatch`、`GET /api/v1/pap/tasks/{task_id}`、`POST /api/v1/pap/callback`；`X-Admin-Token` | hub 回投本端 `ECO_CALLBACK_BASE_URL + /api/pap/v1/bot/tasks`；本端回执走 hub `/api/v1/pap/callback` | 九键 canonical JSON 信封，payload 深度 ≤12、禁浮点、canonical ≤64 KiB；payload 在 hub 是明文，只放引用与短状态 |
| Studio → Mac Node（派发 + 摘要回调） | 同上 | `main @ cb454ef`（PAP worker 自 `ae8013d`/`43e7a5d` 合入；v1.1.0 草案未打 Tag，最新 Tag `v1.0.3` 无 PAP） | 回环 `http://127.0.0.1:18920`（Web Console 同端口）；`POST /api/pap/v1/tasks`、`/api/pap/v1/registry/tasks`、`GET /api/pap/v1/capabilities`、`/api/pap/v1/status`、`POST /api/pap/v1/registration`；`X-PPX-Token` | 节点回调本端 `ECO_CALLBACK_BASE_URL + /api/pap/v1/node/callback` | 12 键信封；payload 只含 `prompt`/`text`/`model`/`media_base64` 四个字符串键，`prompt`/`text` 各 ≤65,536 字符、canonical ≤8 MiB；回调只带 `output_sha256`/`output_bytes`/`output_characters`/`fields`，永不回传正文 |
| 任务账本入站（统一 16 态） | 同上 | 同上 | — | `POST /api/pap/v1/tasks/suite-callback`、`POST /api/pap/v1/tasks/node-callback` | 仅在验签通过后记账；不改信封字节、不复用对方签名算法 |

补充：

- Studio 管理面默认 `STUDIO_PORT=8090`；Mac Node 控制台默认回环 `18920`；
  Service Suite 网关默认 `POPOPX_GATEWAY_PORT=8080`。端口可配置，表中只是出厂值。
- `ECO_CALLBACK_BASE_URL` 必须是对端可达的地址；对端不在同一台机器时，回环地址
  不可达，必须用对端可访问的 `https` 地址（§7.1）。
- 两套信封在代码层物理隔离（`pap_suite.py` / `pap_node.py`），不共享签名字面量；
  不得把一套信封或签名重编码后发给另一套。`PAP_PROTOCOL_VERSION="pap.v1"` 与产品
  `VERSION` 解耦，升级产品版本不会自动改变信封字节。

## 7. 解除 BLOCKED 硬核验收检查表（Unblock Criteria）

本节把“真机互通”从口号变成可复核的硬条件。**协议级自检、注入 transport、替身
进程都不能解除 BLOCKED**；只有真实对端在线并留下可复现证据，才能把 §6 的条目
改为“已验证”。任一条不满足，文档与门户必须继续写 BLOCKED。

### 7.1 通用前置

| 项 | 要求 |
| --- | --- |
| 实例 | 一个可丢弃的 staging 数据目录（不要用生产实例），单实例 `flock` 已持有 |
| 凭据 | `STUDIO_ADMIN_TOKEN` 只从环境变量注入，不写命令行/不落日志 |
| 传输 | 回环 `http` 或具名 `https`；非回环明文一律拒绝（脚本会先校验 URL） |
| 时间 | 两端时钟偏差 < 60 s；PAP 信封窗口为 ±120 s，Service Suite 有效期 ≤15 min |
| 脱敏 | 证据只保留 task_id、状态、字段名、计数与 SHA-256；**不保留 prompt/正文/令牌** |
| 记录 | 证据附在 PR/issue，注明日期、两端版本与提交 SHA；不要在仓库写入密钥或正文 |

### 7.2 Service Suite hub 往返（`bot-studio.status.read`）

**验收定义**：hub 收到本端注册后，能把能力 `bot-studio.status.read` 的任务投到
`ECO_CALLBACK_BASE_URL + /api/pap/v1/bot/tasks`，本端验签并消费 nonce，再用同一身份把 `succeeded` 回执送回 hub，
hub 侧任务进入成功终态。

前置：

- `ECO_ENABLED=1`、`ECO_SUITE_URL` 可达、`ECO_SUITE_TOKEN` 有效；
- `ECO_AGENT_ID`、`ECO_CALLBACK_BASE_URL` 已配置，hub 能访问该回调地址；
- `ECO_TRUSTED_SOURCES` 含 hub 的 `source_product` 与钉扎公钥（否则入站
  401 `source_not_trusted` / `signature_invalid`）。

步骤（二选一，推荐脚本）：

```bash
export STUDIO_BASE_URL="http://127.0.0.1:8090"
export STUDIO_ADMIN_TOKEN="…"          # 只放在环境里
python3 scripts/verify_pap_interop.py --target suite --timeout 120
```

脚本依次执行 `POST /api/admin/pap/register` →
`POST /api/admin/pap/dispatch`（capability=`bot-studio.status.read`，payload=`{}`）→
轮询 `GET /api/admin/pap/tasks/{task_id}`。若目标 hub 只允许从自己的 UI/调度器
触发入站任务，则登记后由 hub 侧派发，本端以 `GET /api/admin/pap/results` 与
审计日志确认回执。

通过证据（全部满足）：

1. 注册响应含同一 `agent_id`，hub 侧可见该 agent 与回调地址；
2. 本端审计出现 `pap.register` / `pap_dispatched`，入站验签无拒绝；
3. hub 任务终态为成功（脚本接受 `succeeded/success/completed/done/ok`），
   `task_id` 与派发一致；
4. 重复投递同一信封返回 409 `replayed_nonce`，任务状态不变（重放防证）；
5. 证据中不出现 payload 正文、令牌或私钥。

失败码定位：

| 现象 | 优先检查 |
| --- | --- |
| 503 `not_configured` | `ECO_SUITE_URL` / `ECO_SUITE_TOKEN` / `ECO_CALLBACK_BASE_URL` |
| 401 `source_not_trusted` | `ECO_TRUSTED_SOURCES` 是否含 hub 的 product 与公钥 |
| 401 `signature_invalid` | 双方 canonical JSON / 签名前像 / base64url 是否逐字节一致 |
| 409 `replayed_nonce` | 是否重放了旧 nonce；正常重放测试应只有这一种结果 |
| 409 `envelope_expired` | 两端时钟、`ttl_ms` 与有效期窗口 |
| 502 `callback_failed` | hub 回调路由是否可达、hub 是否接受本端身份 |

### 7.3 Mac Node 钉扎公钥摘要回调

**验收定义**：本端向真实 `popopx-mac-node` 派发一次 `text.summarize`（或
`llm.inference`）任务，节点用钉扎私钥签名回调，本端在 ±120 s 窗口内验签、
消费 `message_id` 并落盘**仅摘要/计数**的结果。

前置：

- `ECO_NODE_URL` 可达，`ECO_NODE_TOKEN` 有效；
- `ECO_NODE_PUBKEY` 已钉扎（`status.node.pinned_key=true`）；
- `ECO_CALLBACK_BASE_URL` 可从节点侧访问（回环或私网按地址策略放行）；
- 私网 IP 需同时满足 `ECO_NODE_ALLOW_PRIVATE=1` 与已钉扎公钥。

步骤（推荐脚本）：

```bash
export STUDIO_BASE_URL="http://127.0.0.1:8090"
export STUDIO_ADMIN_TOKEN="…"
python3 scripts/verify_pap_interop.py --target node --timeout 180
```

脚本执行 `POST /api/admin/pap/node/dispatch`（capability=`text.summarize`，固定
短探针文本），轮询 `GET /api/admin/pap/results?limit=200` 直到出现同一
`task_id`，并校验结果字段白名单。

通过证据（全部满足）：

1. 派发响应有 `task_id`，pending 文件为 `0600`、目录 `0700`；
2. 回调 `sender_key` 等于 `ECO_NODE_PUBKEY`，签名验证通过；
3. 回调 `issued_at` 在 ±120 s 内，`message_id` 首次出现；
4. `result` 只含 `output_sha256` / `output_bytes` / `output_characters` /
   `fields`，`fields` 只含 `model` / `input_characters` / `summary_sentences` /
   `format` / `width` / `height` / `media_bytes`；**没有任何正文原文**；
5. 同一 `message_id` 重投幂等成功；不同 `message_id` 对已终态任务返回 409
   `task_state_conflict`；
6. 失败回调带 `error_code` 且不带 `result`。

失败码定位：

| 现象 | 优先检查 |
| --- | --- |
| 503 `not_configured` | `ECO_NODE_URL` / `ECO_NODE_TOKEN` / `ECO_CALLBACK_BASE_URL` |
| 403 `callback_key_mismatch` | 节点实际签名公钥是否与 `ECO_NODE_PUBKEY` 一致 |
| 403 `callback_outside_window` | 两端时钟与节点 `issued_at` 是否为 UTC 整秒 |
| 409 `callback_replayed` | `message_id` 是否被复用 |
| 409 `task_state_conflict` | 是否对已终态任务发送了新的回调 |
| 403 `callback_signature_invalid` | `field=value` 签名体、转义规则与载荷摘要 |

### 7.4 对端 mDNS 真实广播

**验收定义**：真实 `popopx-mac-node` 在局域网发布 `_popopx._tcp.local`，本端
`discover` 能解码出至少一个候选，并且该候选带公钥指纹、其
`base_url()` 为回环或私网地址字面量。发现只产生候选，**不自动信任**；仍须
钉扎公钥后才能连接。

前置：`ECO_NODE_MDNS=1`，本机与节点在同一广播域，节点版本包含真实
Bonjour/NWBrowser 广播实现。

步骤：

```bash
export STUDIO_BASE_URL="http://127.0.0.1:8090"
export STUDIO_ADMIN_TOKEN="…"
curl -sS -X POST -H "X-Admin-Token: $STUDIO_ADMIN_TOKEN" \
  "$STUDIO_BASE_URL/api/admin/pap/nodes/discover"
```

通过证据（全部满足）：

1. 响应 `count >= 1`，且不是只有本机自测记录；
2. 候选 `node_id` / `instance` 与节点侧配置一致，`addresses` 为可路由的回环或
   私网字面量，`.local` 主机名没有被直接用于 HTTP 请求；
3. 候选的 `has_pinned_key=true`，且本端配置中的 `ECO_NODE_PUBKEY` 与节点公钥
   一致；
4. 在同一个 staging 会话里，用 7.3 的节点往返再成功一次（发现 + 派发 +
   回调三件事同时成立才算解除 mDNS BLOCKED）；
5. `count = 0` 或只有畸形/自测记录时，保持 BLOCKED 并记录抓包/对端源码证据。

### 7.5 解禁动作与红线

- 只有当 7.2 / 7.3 / 7.4 各自证据齐全时，才修改 `docs/PAP-V1.md` §6、README、
  CHANGELOG 中的对应 BLOCKED 条目，并写明日期、两端版本、提交 SHA 与证据位置。
- 不得用“自检绿了”“脚本跑通了注入 transport”“伪造对端签名”来解禁。
- 不得为了联调降低签名、时间窗、nonce、结果白名单或地址策略；临时放宽只允许
  存在于一次性 staging 配置，并在证据中显式说明。
- 本轮仅新增检查表与手工脚本，**不改变任何 BLOCKED 状态，也不创建 Tag/Release**。
