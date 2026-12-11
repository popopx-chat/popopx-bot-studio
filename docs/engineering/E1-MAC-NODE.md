# E1：Mac Node 通道

实现：`studio/app/mac_node_registry.py`（注册表 + 回调校验器 + 适配器）。
协议：完全复用 `studio/app/pap_node.py`，**未修改一个字节**。测试：`selftest_tasks.py`
组 `eco_adapters`（71 条中的节点部分）。

## 1. 节点生命周期（6 态）

```
DISCOVERED → TRUSTED → READY ⇄ BUSY
                ↘ OFFLINE → READY
任意非终态 → REVOKED（无出边）
```

`NODE_TRANSITIONS` 权威表：

| 从 | 到 |
|----|----|
| DISCOVERED | TRUSTED, REVOKED |
| TRUSTED | READY, OFFLINE, REVOKED |
| READY | BUSY, OFFLINE, REVOKED |
| BUSY | READY, OFFLINE, REVOKED |
| OFFLINE | READY, REVOKED |
| REVOKED | （终态，无出边） |

关键不变量：

- **发现 ≠ 信任**。mDNS 发现只产生 `DISCOVERED` 候选（`register_candidate` /
  `ingest_discovery`），永远不自动进入 `TRUSTED`；信任必须经管理路由显式携带
  `expected_fingerprint`，指纹不符 → `403 fingerprint_mismatch`。
- 节点 ID 形状 `^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$`；携带公钥的节点才可信任，
  无公钥/坏端口候选被拒。
- 能力目录在信任时校验：能力名必须属于 `pap_node.NODE_CAPABILITIES`
  （`llm.inference`/`text.summarize`/`media.process`）的子集，未知能力
  `capability_unknown`；含 shell/exec/eval 等标记的能力名整体拒绝，权限只允许
  `read/write/sensitive`。目录上限 16 KiB。
- 心跳（`heartbeat busy=False`）→ `READY`；`busy=True` → `BUSY`。
- 已吊销节点：派发 `node_revoked`（410），回调亦 410——吊销在两侧同时生效。

## 2. 派发（PAPNodeAdapter）

`check_dispatch(node_id, capability)`：非 `READY`（或 `BUSY`）→ `node_not_ready`；
能力未登记 → `capability_not_registered`。

出站信封由 `pap_node.build_task_envelope` 构造：12 键（含 `payload_sha256`）、
`field=value` Ed25519 文本签名、`X-PPX-Token` 头、`callback_url =
{ECO_CALLBACK_BASE_URL}/api/pap/v1/tasks/node-callback`。载荷字段闭集
`PAYLOAD_FIELDS = prompt/text/model/media_base64`（缺键补空串，多余键不出现）。

**每次派发前重新验址**：`_client()` 对节点 `base_url` 重跑 `pap_node.validate_node_url`
（回环默认放行；私网需 `ECO_NODE_ALLOW_PRIVATE=1` 且节点已钉扎公钥；域名只接受
私网 IP 字面量；https 或回环 http）。注册后改 DNS/改地址的 SSRF 尝试在派发时仍被拒。

## 3. 回调（CallbackVerifier）

`POST /api/pap/v1/tasks/node-callback`，body `{"node_id": ..., "callback": {...}}`。
校验顺序（任一失败即 4xx，任务状态不变）：

1. 节点存在且未吊销（吊销 → 410 `node_revoked`）
2. 钉扎公钥可用（缺失 → 409 `node_key_missing`）
3. `pap_node.validate_callback`：信封形状 + **用钉扎公钥验签**（不是用信封自称的
   `sender_key`）+ `task_id`/`capability` 与账本一致 + **±120 s 时间窗**
4. 重放：`message_id` 持久化到 `task_nonces`（`node-callback:<node_id>` 作用域），
   重复 → 409 `callback_replayed`；重启后仍拒（自检覆盖）
5. 记账：`TaskOrchestrator.record_callback` 校验状态（必须处于
   `ACCEPTED/RUNNING/CALLBACK_PENDING`），重复回调幂等返回 `duplicate`

状态映射：`succeeded → SUCCEEDED`，`failed → FAILED`（`error_code` 落库）。
终态任务的任何新回调 → `409 unexpected_status`，终态锁不可突破。

## 4. 管理路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/nodes` | 列表 |
| POST | `/api/admin/nodes/register` | 手工登记：`node_id/base_url/public_key` → DISCOVERED |
| POST | `/api/admin/nodes/discover` | mDNS 发现（`asyncio.to_thread`），逐候选登记为 DISCOVERED |
| POST | `/api/admin/nodes/trust` | `expected_fingerprint` + 能力目录 + `allow_private` → TRUSTED |
| POST | `/api/admin/nodes/{id}/heartbeat` | `{"busy": bool}` → READY/BUSY |
| POST | `/api/admin/nodes/{id}/revoke` | → REVOKED |

## 5. 操作示例（宿主本机）

```bash
T='X-Studio-Token: <管理令牌>'
# 1) 登记候选（或走 /discover）。控制面默认 8090；Mac Node 默认 127.0.0.1:18920
curl -s -X POST http://127.0.0.1:8090/api/admin/nodes/register -H "$T" \
  -d '{"node_id":"mac-01","base_url":"http://127.0.0.1:18920","public_key":"<节点公钥 b64url>"}'
# 2) 以指纹钉扎信任（指纹不符会被 403 拒绝）
curl -s -X POST http://127.0.0.1:8090/api/admin/nodes/trust -H "$T" \
  -d '{"node_id":"mac-01","expected_fingerprint":"<SHA-256 指纹>","capabilities":[{"name":"llm.inference","permission":"read","timeout_seconds":30}],"allow_private":true}'
# 3) 心跳上线
curl -s -X POST http://127.0.0.1:8090/api/admin/nodes/mac-01/heartbeat -H "$T" -d '{"busy":false}'
# 4) 建任务 → 审批 → 派发（见 TASK-LIFECYCLE.md §7）
```

## 6. 真实联调状态：BLOCKED（附取证）

2026-12-11 本机取证：`lsof -nP -iTCP:8766 -sTCP:LISTEN` 的监听者是一个返回 `hello`
的无关 Python 服务（PAP Node 拒绝无签名的裸 GET `hello`）；仓库无 `.env`，
`ECO_NODE_URL` 等未配置，`build_stack` 不装配节点适配器；本机无运行中的 Mac Node
worker。**Real E2E = BLOCKED（无真实节点进程）**。

已覆盖的替代证据（如实分层）：单元/宿主层 = `eco_adapters` 71 条断言（含 12 键信封闭集、
`payload_sha256`、8090 回调、`X-PPX-Token`、SSRF 重验、验签/重放/异钥/时间窗/吊销）；
Mock E2E = TestClient + 假 transport 走通「注册→信任→心跳→建任务→审批→派发→签名回调
→SUCCEEDED→重放拒绝→错节点拒绝」28 项冒烟。真实网络传输、真 worker 执行与真机
回调仍为 BLOCKED，见 [E1-E3-E2E-REPORT.md](E1-E3-E2E-REPORT.md)。
