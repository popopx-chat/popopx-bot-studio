# POPOPX Bot Studio v1.3.0 — 发布说明

> 状态：**已发布（2026-12-13）**。根目录 `VERSION` = `1.3.0`；Tag `v1.3.0`
> 指向 `main` 的定稿提交，GitHub Release 由 tag 触发的流水线构建 7 个签名资产
> （归档、清单、`SHA256SUMS.txt`、策略清单与三个分离签名），发布前 fail-closed
> 验签。本文只描述本仓可被自检验证的能力边界；真实跨端互通仍以
> `docs/PAP-V1.md` §7 的 Unblock Criteria 为准。

## 升级警告（schema v15 → v17）

**从 `v1.2.0`（schema v15）升级到 `v1.3.0`（schema v17）必须先停服务并执行
`python3 -m app.main --backup`。** 迁移是增量且自动的（v15 → v16 新增 9 张表，
v17 再新增 14 张表），但**降级不受支持**：v17 的 `--restore` 会拒绝高于自身
支持版本的备份，不能只换程序不换库。完整步骤与回滚前提见
`docs/OPERATIONS_RUNBOOK.md` §2 / §5。

## 1. 对照基线

| 项目 | `v1.2.0`（已发布） | `v1.3.0`（本次发布） |
| --- | --- | --- |
| Tag / 提交 | `v1.2.0` → `093ec623`（2026-12-08） | `v1.3.0` → Tag 指向的 `main` 定稿提交（2026-12-13） |
| `SCHEMA_VERSION` | **15** | **17** |
| 离线自检 | 39 组 / 12990 断言 | **49 组 / 14431 断言** |
| 任务模型 | 工作流单图执行 + 本地编排投影 | 统一 16 态任务账本 + 持久派发作业 |
| 运维视图 | 分散的管理页 | 六面板 Operations Center |
| PAP 生态 | 无 PAP v1 调用端 | PAP v1 四条独立适配器（含注入传输验证） |
| 更新方式 | 手动替换发行包 | 签名、原子双 `rename`、失败回滚的自更新 |
| 工作流 | 保存 + 离线执行 | Draft / Published / Run v2 引擎 |
| 工具权限 | `ResourceGate` / 能力范围 / 工具循环三处分散 | 统一工具注册表 + 每 Bot 授权/配额/限流/Secret Vault |

`v1.2.0` 的 39/12990 与 `v1.3.0` 的 49/14431 都来自
`python3 -m app.main --self-test`；两组数字分别由 CI 与 `release.yml` 的精确
grep 锁定，不是估算值。

## 2. 能力差异（v1.2.0 → v1.3.0）

### 2.1 数据与任务生命周期

| 能力 | v1.2.0（schema v15） | v1.3.0（schema v17） |
| --- | --- | --- |
| 数据库迁移 | v12 → v15 | v15 → v16（9 张新表）→ v17（14 张新表），全部增量迁移 |
| 任务状态 | 无跨产品统一账本 | 16 态状态机，六终态无出边；终态不可被回调复活 |
| 审批 | 进程内审批 / HMAC 单次放行 | Ed25519 密码学绑定（`popopx.task-approval.v1`），批准即固定 scope，派发前复核指纹 |
| 派发 | 同步函数调用 | `dispatch_jobs` 持久队列：30 s 租约、心跳、指数退避、5 次上限、DLQ、崩溃恢复 |
| 幂等 | 工作流运行 `Idempotency-Key` | 任务幂等键 + 回调去重表 + 持久化 PAP nonce（重启后重放仍 409） |
| 事件 | 无事务 Outbox | 状态与事件同事务写入，离线不丢事件 |
| 审计 | 零明文审计 | 零明文任务审计 + 审计阶段枚举扩展 |

旧数据升级路径：停服务 → `--backup` → 新版本启动自动迁移。**降级不受支持**；
v17 的 `--restore` 会拒绝高于自身支持版本的备份。

### 2.2 独立 Agent 平台

| 能力 | v1.2.0 | v1.3.0 |
| --- | --- | --- |
| 执行器 | 编排器 / 工作流 / 运行时各自直连 | `AgentExecutor` 八方法统一契约 + 六种执行器（local / provider / mcp / plugin / remote_node / external_service） |
| 取消语义 | 无统一回执 | 执行器返回取消回执；远端协议不支持取消时如实标注 `supports_cancel=False` |
| 回执语义 | 易把「已接收」当成功 | 回执 ≠ 成功；未验证结果返回 `remote_result_unverified` |
| 工作流 | 单份可执行图 | Draft / 不可变 Published / 回滚；运行级节点记录；条件、并行、有界循环、子流程、Retry/Fallback/Catch；审批暂停与检查点续跑；Cron 与事件触发 |
| 工具 | 三套白名单各自为政 | 统一 `tool_registry`：schema、风险级、权限、超时、版本；每 Bot 授权、文件/域名作用域、配额、滑动窗口限速、AES-GCM Secret Vault |
| Bot 隔离 | 目录与端口 | 平台级运行期策略、配额、Secret 引用与文件作用域强制点 |
| 限流持久化 | 进程内存 | `platform_rate_hits` 跨重启保留；访客会话可登记绑定；存储不可读时 fail-closed |

### 2.3 Operations Center 与生态通道

- **六面板运维中心**：`/ops` 提供 Bot Fleet、Workflow Monitor、Task Center、
  Integration Center、Security Center、Resource Center；配套
  `/api/admin/ops/panels|trace|adapters|adapters/probe|adapters/toggle`。
  跨 `trace_id` / `task_id` / `correlation_id` 可串联。
- **PAP v1 适配器**：`PAP_PROTOCOL_VERSION = "pap.v1"` 与产品版本解耦；
  Chat / Node / Service / External PAP 四条通道独立启停。`status()` 不建 socket，
  只有显式 `probe()` 才发一次 5 秒超时的只读探测；任一条断连不影响本地执行。
- **mDNS 只是发现候选，不是连接路径**：连接主路径是 `ECO_NODE_URL` + 钉扎公钥
  （`ECO_NODE_PUBKEY`）；`ECO_NODE_MDNS=1` 只提供候选列表，不自动信任、不自动
  连接。当前 Mac Node（`main @ cb454ef`）没有 Bonjour/NWBrowser 广播，
  `discover()` 只返回空表；真实 mDNS 发现仍为 **BLOCKED**。
- **协议边界不变**：Service Suite 9 键 canonical JSON 信封与 Mac Node 12 键
  `field=value` 信封在代码层物理隔离，不共享签名字面量。

### 2.4 签名原子在线更新

- 检查 GitHub Releases → 下载归档 + `BUILD-MANIFEST.json` + `SHA256SUMS.txt`
  + 两个分离签名 → 全链验证通过后才 staging；
- 应用时两段 `rename` 原子切换，保留 `.env`、`.venv`、`var`、`dist`；
- 重启失败按 marker 逆序回滚；`recover_on_start` 处理崩溃后的每个阶段；
- 发行流水线用 `RELEASE_SIGNING_KEY` 签名归档与 `SHA256SUMS.txt`，
  发布前 fail-closed 验签，并公开 `UPDATE_PUBKEY=`。

### 2.5 测试与流水线

| 项目 | v1.2.0 | v1.3.0 |
| --- | --- | --- |
| 自检 | 39 / 12990 / 0 | 49 / 14431 / 0 |
| 新增组 | — | `task_lifecycle`、`platform_runtime`、`workflow_engine_v2`、`tool_registry`、`ops_center`、`signed_update`、`quickstart` 等 |
| CI | 7 个必需检查 | 同一组 7 个检查；新增 Vitest、布局矩阵、容器、Trivy full report、pip-audit/Bandit/Gitleaks |
| 发布完整性 | 3 个附件 | 7 个资产（归档、清单、SUMS、更新签名、清单签名等），不可变 Release |
| 控制台 | Liquid Glass 21 语言 | 同左，补 RTL/bidi、CSRF 与跨标签页语言同步 |

### 2.6 文档增量

- `docs/PAP-V1.md`：新增「解除 BLOCKED 硬核验收检查表」与 §6.1
  端口/回调/payload 兼容性矩阵；
- `docs/OPERATIONS_RUNBOOK.md`：备份、单实例、探针、回滚与 fail-closed 语义，
  v15 → v17 升级警告，六面板说明与真实 CLI 可选验收；
- `docs/PLUGINS_AND_IM_BRIDGES.md`：六个总线插件与三个官方 IM 桥的启用/拒绝码；
- `docs/ECOSYSTEM_BOUNDARIES.md`：Bot Studio / Service Suite / Mac Node /
  Embedded / 客户端的职责边界与 PAP 连接口径；
- `scripts/verify_pap_interop.py`：手工最小往返脚本（不进入默认离线 CI）；
- 工作流模板库新增 2 个仅使用已实现节点的行业 DAG。

## 3. 仍未验证 / BLOCKED（不得写成已完成）

- 与真实 `popopx-service-suite` 进程的一次注册/派发/回调成功往返
  （对端接收端已在 `main @ 1f9d3e4` 合入，但真实往返尚未执行）；
- 真实 `popopx-mac-node` 的 mDNS 广播发现（对端 `main @ cb454ef` 当前没有
  Bonjour 广播；连接必须用 `ECO_NODE_URL` + 钉扎公钥，不得伪造候选）；
- 真实 Mac Node 任务派发与钉扎公钥摘要回调闭环；
- 真实 `popopx-cli` 进程在 16 态任务上的端到端回执（本仓使用有状态替身与注入
  transport）；
- 真实 Telegram / WhatsApp / WeCom 平台回调与公网反向代理；
- 生产部署、真机 Safari/Firefox、真实在线模型。

解除条件与逐条验收信号见 `docs/PAP-V1.md` 的 Unblock Criteria、
`scripts/verify_pap_interop.py` 与 `docs/OPERATIONS_RUNBOOK.md`。这些边界不影响
本地优先能力，也不允许被「协议级通过」冒充「真机通过」。

## 4. 发布就绪检查表（2026-12-13 定稿）

- [x] `VERSION` 为 `1.3.0`，`CHANGELOG.md` 生成 `[1.3.0] - 2026-12-13`；
- [x] `README.md` / `README.zh-CN.md` 的发布说明链接与自检数字与最终实测一致
      （49 组 / 14431 断言）；
- [x] `.github/workflows/ci.yml` 与 `release.yml` 的计数 grep 保持
      `49/14431`，无需重钉；
- [x] 全量 `python3 -m app.main --self-test` 为 0 失败；PR CI 7/7；
- [x] 标签保护与不可变 Release 仍开启；`v1.3.0` 由 `v$(cat VERSION)` 门禁校验；
- [x] `RELEASE_SIGNING_KEY` 由仓库 Secret 提供，发布前验签通过（密钥不落盘、
      不回显）；
- [x] 本文件已替换草案状态；Tag 与 Release 经所有者于 2026-12-13 明确授权执行。

## 5. 变更边界声明

本版本不修改任何协议字节、不提升协议版本、不改写历史 Tag/Release，也不把
`main` 上「已实现但未真机互通」的能力描述为线上可用。`popopx-cli` 仍不随包
分发；Needle 3 权重仍为本仓内校验后加载的第三方资源。
