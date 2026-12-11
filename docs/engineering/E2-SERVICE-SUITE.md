# E2：Service Suite 通道

实现：`studio/app/suite_registry.py`（服务登记 + 出站最小化 + 入站/回调校验）。
协议：完全复用 `studio/app/pap_suite.py`（9 键信封、Canonical JSON、Ed25519、nonce），
**未修改一个字节**。测试：`selftest_tasks.py` 组 `eco_adapters` 中的 Suite 部分。

## 1. 服务生命周期（3 态）

```
trusted → rotated ⇄ rotated
trusted/rotated → revoked（无出边）
```

| 从 | 到 |
|----|----|
| trusted | rotated, revoked |
| rotated | rotated, revoked |
| revoked | （终态） |

- **信任**：`POST /api/admin/services/trust`，`service_id + public_key + note`。
  `service_id` 形状 `^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$`；公钥须为 Ed25519 形状。
- **轮换**：`POST /api/admin/services/{id}/rotate`。旧钥转 `retired`、新钥 `active`；
  **验签接受 active + retired**（对端切钥期间在途信封不丢），出站签名只用 active。
  用已卸任的旧钥重复登记会得到冲突（不静默覆盖）。
- **吊销**：`POST /api/admin/services/{id}/revoke`。吊销后该服务的一切入站/回调验签
  被拒（`service_revoked`），注册表内不存在「吊销后仍验通过」的路径。
- 每个信封验签前都先取该服务**当前登记的键集**，信封里自称的任何键都不作数；
  未登记键 → 拒绝。

## 2. 出站数据最小化（sanitize_suite_payload）

出站 payload 的**唯一构造入口**，键集闭死为四类：`task_id / capability /
object_refs / params_masked`。规则：

| 规则 | 行为 |
|------|------|
| 键名含 `message/body/content/text/prompt/chat/conversation` | **直接拒收**（`suite_payload_refused`）——正文没有出口，不是掩码 |
| 键名含 `token/secret/password/passwd/key/credential/authorization` | 值替换为 `***`（形状保留） |
| 参数值类型 | 仅 `str/int/bool`；嵌套结构拒收（`suite_param_invalid`/`suite_payload_refused`） |
| 字符串长度 | 截断到 64 字符 |
| `object_refs` | ≤32 个，每个匹配 `^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`，路径穿越形态拒收 |
| 总大小 | canonical JSON ≤ 64 KiB（Hub 上限，`suite_payload_too_large` 413） |

自检用「正文键拒收 / 密钥掩码 / 穿越拒收 / 非标量拒收」四类夹具逐一钉死，并断言
`params_masked` 中敏感值为 `***` 且明文零出现。

## 3. 派发（PAPSuiteAdapter.dispatch）

1. `ServiceRegistry.check_dispatch`：服务必须 `trusted/rotated`，能力不得是保留能力
   （`bot-studio.status.read` / `pap.callback` 仅限入站/回调方向，出站派发拒绝）。
2. 经 `sanitize_suite_payload` 最小化。
3. `pap_suite.build_envelope`：9 键、`source_product="bot-studio"`、canonical JSON
   Ed25519、`nonce`、`issued_at`。
4. 交给宿主装配的 suite client（`ECO_SUITE_URL` / `ECO_SUITE_TOKEN`；测试用假 client
   验证「Hub 收到的就是最小化后的四键载荷」）。

## 4. 入站与回调校验

- **入站**（`verify_inbound`）：`target_capability` 必须为 `bot-studio.status.read`；
  产品字段须在 `SUITE_PRODUCTS` 内；payload 只接受 status/result/error 语义；
  nonce 单次消费；伪造/重放/未登记服务一律 401/409。
- **回调**（`verify_callback`，路由 `POST /api/pap/v1/tasks/suite-callback`，
  body `{"service_id": ..., "callback": {...}}`）：
  1. 服务存在且未吊销
  2. 双能力归一：`target_capability` 必须是 `pap.callback`
  3. 用登记键验签（active + retired 皆可；未登记键拒绝）
  4. `normalize_callback_payload`：**只允许 `status/result/error` 三键**——Hub 塞任何
     其他字段（如正文回显）都会被拒
  5. nonce 持久化（`task_nonces`，`suite-callback:<service_id>` 作用域）→ 重放 409
     `replayed_nonce`；重启后仍拒
  6. 记账：状态映射 `succeeded → SUCCEEDED`、`failed → FAILED`；终态锁

## 5. 管理路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/services` | 列表（含键状态摘要，无密钥明文以外内容） |
| POST | `/api/admin/services/trust` | 钉扎首钥 |
| POST | `/api/admin/services/{id}/rotate` | 轮换（旧钥 retired、新钥 active） |
| POST | `/api/admin/services/{id}/revoke` | 吊销（终态） |

## 6. 操作示例

```bash
T='X-Studio-Token: <管理令牌>'
# 信任 service-suite（公钥经 POPOPX Chat/线下渠道核对后再登记）
curl -s -X POST http://127.0.0.1:8090/api/admin/services/trust -H "$T" \
  -d '{"service_id":"suite-hub-01","public_key":"<Ed25519 公钥 b64url>","note":"primary hub"}'
# 轮换（旧钥进入 retired，仍可验签；出站只用 active）
curl -s -X POST http://127.0.0.1:8090/api/admin/services/suite-hub-01/rotate -H "$T" \
  -d '{"new_public_key":"<新公钥>"}'
# 吊销
curl -s -X POST http://127.0.0.1:8090/api/admin/services/suite-hub-01/revoke -H "$T" \
  -d '{"reason":"decommissioned"}'
```

## 7. 真实联调状态：BLOCKED（附取证）

仓库无 `.env`，`ECO_SUITE_URL` / `ECO_SUITE_TOKEN` 未配置，`build_stack` 不装配 Suite
适配器；本机无 Service Suite hub 实例，也没有真实的 hub Ed25519 公钥可钉扎。
**Real E2E = BLOCKED（无真实 Hub 进程与凭据）**。

已覆盖的替代证据：单元/宿主层 = `eco_adapters` 71 条（trust/rotate 双钥/重复旧钥冲突/
revoke、`verify_inbound` suite-2 验签 + replay + target/payload/未登记钥拒绝、
`verify_callback` 归一 + replay + 伪造、假 suite client 最小化断言）；Mock E2E =
TestClient 冒烟中「服务信任 → suite 任务自动 QUEUED → 派发最小化 → 签名回调 SUCCEEDED
→ nonce 重放 409 → 伪造签名 401」全 PASS。真实 Hub 网络交换与真实回调仍为 BLOCKED，
见 [E1-E3-E2E-REPORT.md](E1-E3-E2E-REPORT.md)。
