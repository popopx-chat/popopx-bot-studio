# E1–E3 端到端验收报告

报告日期：2026-12-11。基线提交 `bf4d8f4`（`main`），全部改动未提交。
本报告只记录**实测**结果；未参与真实外部联调的环节一律标 `BLOCKED` / `NOT_RUN`，
不以单元测试、Mock Server 或按钮状态替代 `Real E2E`。

## 1. 证据分层与复现命令

| 层 | 含义 | 仪器与命令 | 实测结果 |
|----|------|-----------|----------|
| Unit | 进程内单元/契约断言（无 HTTP 面） | `cd studio && ../.venv/bin/python -m app.main --self-test --group task_lifecycle`；`--group eco_adapters` | task_lifecycle 63 条、eco_adapters 71 条，全过 |
| Host | 宿主全量门禁（同一进程、真实 SQLite、无外部网络） | `cd studio && ../.venv/bin/python -m app.main --self-test` | **43/43 组、13578 断言、0 失败、exit 0、34.1 s** |
| Host（安全/迁移） | 独立脚本 | `cd studio && ../.venv/bin/python tests/security_regression.py`；`tests/db_upgrade_drill.py` | **82 条断言 SEC_EXIT=0**；**65 条断言 DRILL_EXIT=0** |
| Host（前端） | 控制台组件测试 | `cd console && npm test -- --run` | **5 文件 / 31 测试全过，npm exit 0** |
| Mock E2E | 真实 FastAPI 路由栈 + 假 transport（不出本机、无真实对端） | 一次性 TestClient harness（未入库） | **28 项断言全 PASS** |
| Real E2E | 真实 Mac Node worker / Service Suite hub / POPOPX Chat 客户端或真机 | 无法执行 | **BLOCKED**（取证见 §4） |

Mock E2E 的假对端：Node 侧 `fake_transport` 回显签名回执；Suite 侧 `FakeSuiteClient`
捕获最小化后的出站载荷；Chat 侧由 TestClient 直接调用管理路由模拟桥接层。这些
**不是**真实对端，也不被计入 Real E2E。

## 2. 四列验收矩阵

图例：`PASS` = 该层实测通过；`PARTIAL` = 该层仅覆盖部分路径（括注缺口）；
`BLOCKED` = 需要的外部进程/设备不存在；`NOT_RUN` = 有能力跑但本轮未跑；`N/A` = 该层不适用。

| # | 能力 | Unit | Host | Mock E2E | Real E2E |
|---|------|------|------|----------|----------|
| 1 | 16 态状态机与跃迁表（含终态锁、非法跃迁拒绝） | PASS | PASS | PASS（非法跃迁/终态后批准 409） | BLOCKED |
| 2 | 审批密码学绑定（域分离签名、scope 指纹、身份核先于幂等、一次性消费、撤销/过期具名原因） | PASS | PASS | PASS（错身份 403、拒绝后批准 409） | BLOCKED |
| 3 | 事务 Outbox（同事务、字段白名单、退避、dead） | PASS | PASS | PARTIAL（GET 列表已验；drain 投递未在 HTTP 层走通到真实订阅方） | BLOCKED |
| 4 | 零明文审计（全库列 canary 扫描） | PASS | PASS | N/A（扫描在 DB 层，HTTP 层不重复执行） | BLOCKED |
| 5 | 节点注册表 6 态（mDNS 仅候选、指纹钉扎、能力闭集、心跳、吊销） | PASS | PASS | PASS（注册/信任/错指纹 403/心跳；吊销链在 Unit 层） | BLOCKED |
| 6 | 节点派发与回调（12 键信封、`X-PPX-Token`、SSRF 重验、验签/重放/时间窗） | PASS | PASS | PASS（假 transport 收签名信封；回调 SUCCEEDED、重放/错节点拒） | BLOCKED |
| 7 | 服务注册表（trust/rotate 双钥/revoke、保留能力不外派） | PASS | PASS | PARTIAL（trust 已验；rotate/revoke 仅在 Unit 层） | BLOCKED |
| 8 | Suite 派发与数据最小化（四类字段、正文键拒收、密钥掩码、64 KiB） | PASS | PASS | PASS（假 client 捕获 `params_masked`） | BLOCKED |
| 9 | Suite 回调（9 键信封、`pap.callback` 归一、nonce 持久化、重放） | PASS | PASS | PASS（签名回调 SUCCEEDED、nonce 重放 409、伪造 401） | BLOCKED |
| 10 | 确认卡片与审批回执（7 字段/2 动作/稳定卡号/无正文/ppxok 幂等） | PASS | PASS | PARTIAL（create 返回卡片已验；`::CB::` 回执桥仅在 Unit 层） | BLOCKED |
| 11 | 取消链（CANCEL_REQUESTED → CANCELLED） | PASS | PASS | NOT_RUN（冒烟未走 HTTP 取消路由） | BLOCKED |
| 12 | 过期清扫（sweep → EXPIRED） | PASS | PASS | NOT_RUN（同上） | BLOCKED |
| 13 | 管理路由鉴权与机器路由限流 | PASS | PASS | PARTIAL（带令牌路径 PASS；缺令牌 401/限流未在冒烟覆盖） | BLOCKED |
| 14 | schema v16 迁移与幂等（9 新表） | PASS | PASS（drill 65 条） | N/A | N/A |
| 15 | 全量宿主门禁不回归（43 组 / 13578 断言 / exit 0） | — | PASS | — | — |
| 16 | 真 Mac Node 互操作（真实网络、真 worker 执行、真机回调） | N/A | N/A | N/A | **BLOCKED** |
| 17 | 真 Service Suite 互操作（真实 Hub、真 TLS/网络、真回调） | N/A | N/A | N/A | **BLOCKED** |
| 18 | 真 Chat 客户端/真机（卡片渲染、真回执、离线补发体验） | N/A | N/A | N/A | **BLOCKED** |

## 3. Mock E2E 28 项明细（全 PASS）

节点：注册 → DISCOVERED；信任 → TRUSTED；心跳 → READY；错误指纹 → 403
`fingerprint_mismatch`；节点任务创建 → PENDING_APPROVAL 且返回确认卡片（≥7 字段）；
同键异请求 → 409 `idempotency_conflict`；未审批派发 → 409 `unexpected_status`；
批准 → APPROVED；错身份批准 → 403；派发 → ACCEPTED 且假 transport 收到签名信封；
签名回调 → SUCCEEDED；回调重放 → 409 `callback_replayed`；错节点回调 → 403/404；
任务详情含审批与审计；服务信任 → trusted；Suite 任务自动 QUEUED；派发 → ACCEPTED 且
载荷 `api_token=***`、正文键不外发；Suite 签名回调 → SUCCEEDED；nonce 重放 → 409
`replayed_nonce`；伪造签名 → 401 `signature_invalid`；拒绝链（reject → REJECTED；
拒绝后批准 → 409）；stats/outbox/nodes/services 列表。

## 4. Real E2E = BLOCKED 的取证（2026-12-11）

1. `lsof -nP -iTCP:8766 -sTCP:LISTEN` → `Python 85016 … TCP 127.0.0.1:8766 (LISTEN)`；
   `curl -s http://127.0.0.1:8766/` → `hello`。该监听返回 `hello`，**不是 Mac Node
   worker**（PAP Node 拒绝无签名的裸 GET）。
2. `ls .env` → 不存在；`ECO_NODE_URL` / `ECO_SUITE_URL` / `ECO_SUITE_TOKEN` 均未配置，
   `build_stack` 不装配对应适配器。
3. 本机无运行中的 Service Suite hub，无真实 hub 公钥可钉扎；无运行中的 POPOPX Chat
   客户端/真机。

因此 E1/E2/E3 的 Real E2E 全部 `BLOCKED`；桥接层（真 Chat 会话、真 Hub 网络交换、
真 worker 执行）**未验证**，不得引用本报告将其表述为已通过。

## 5. 结论

- 内部代码与宿主门禁全绿：43 组 / 13578 断言 / 0 失败 / exit 0（34.1 s），
  安全回归 82、升级演练 65、控制台 31/31，另有 28 项 HTTP 冒烟全 PASS。
- 五级诚实结论：`Unit = PASS`，`Host = PASS`，`Mock E2E = PASS（见矩阵中的
  PARTIAL/NOT_RUN 缺口）`，`Real E2E = BLOCKED`。
- 未覆盖清单（与矩阵一致）：Outbox 真实投递消费方、rotate/revoke 的 HTTP 路径、
  `::CB::` 回执桥的 HTTP 路径、取消/清扫的 HTTP 路径、缺令牌与限流、真实
  Node/Hub/Chat 客户端。后续在具备真实对端的环境按 §1 命令复跑并更新本报告。
