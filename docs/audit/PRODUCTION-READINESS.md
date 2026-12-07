# 生产就绪度评估（Production Readiness）

| 项目 | 值 |
| --- | --- |
| 仓库 | popopx-chat/popopx-bot-studio |
| 评估基线 | `54a9c6f` + 本轮交付提交（`HEAD`，未推送） |
| 评估日期 | 2026-12-08 |
| 详细证据 | [`STAGING-REPORT.md`](./STAGING-REPORT.md) |

## 最终评级：STAGING READY（维持，不升级）

依据：本地可验证面全绿（12990 断言 / 39 组 / 0 失败 / exit 0），本轮关闭了
两个中高价值问题（授权后换链 TOCTOU、单实例约束不可执行），未发现新的可
利用缺陷。但五项关键外部验证（Docker、Trivy、真实 IM、真实模型、远端 CI）
为 BLOCKED/PARTIAL——**仅凭本地测试全部通过不能标记 PRODUCTION READY**。

## 十项交付清单

| # | 项目 | 判定 | 一句话依据（详情见 STAGING-REPORT 对应节） |
| --- | --- | --- | --- |
| 1 | 当前提交 SHA | **PASS** | 基线 `54a9c6f`；本轮仅含已验证修复 + 审计文档；三个受保护用户文件 SHA-256 未变；未 reset/clean/push |
| 2 | Docker 部署验证 | **BLOCKED** | 环境无 docker/podman/nerdctl；静态合同（多阶段、非 root 10001、/healthz、cap_drop ALL、127.0.0.1 发布、命名卷）逐条核对通过，未构建未运行 |
| 3 | Trivy 扫描 | **BLOCKED** | 无 trivy 二进制、无镜像可扫；依赖 CVE 由 pip-audit 覆盖（29 包 0 漏洞），不替代镜像 OS 包扫描 |
| 4 | 真实 IM | **BLOCKED** | 三平台无凭据、未发出站请求；本地已覆盖签名/篡改/重放/零明文/外发审批 |
| 5 | 真实模型 | **BLOCKED** | 无 API key/绑定；本地已覆盖故障转移/探测/回放（fake provider） |
| 6 | 多进程边界 | **PARTIAL** | 明确单实例模型：flock 强制、冲突 exit 75、serve/restore 同锁、无 fcntl 显式降级并写入部署文档；进程内状态清单已记录；工作流 Idempotency-Key 为 DB 原子领取（正面）；访客配额/限流为进程内 check-then-act（靠单实例锁兜底）。Redis 拒绝、SQLite 条件更新为扩容前置改造。**不声称支持多进程** |
| 7 | TOCTOU 处理 | **PASS** | `safe_fs.py` 目录 fd 逐段 O_NOFOLLOW + 最终 fd 读写 + fstat/字节上限 + 0700/0600；授权前唯一一次规范化并绑定审批摘要与执行器；150 轮竞态测试 0 泄漏；降级模式有显式警告与身份校验 |
| 8 | DB 升级/恢复 | **PASS** | v12→v15 独立副本升级、幂等重跑、事务中途 kill 无残留可续跑；备份/恢复完整性、旧快照保留、垃圾/未来版本拒绝；`--restore` 持锁；未触碰原库 |
| 9 | 远端 CI 状态 | **PARTIAL** | 工作流存在且计数门禁已同步 12990；当前 7 个本地提交从未远端运行；CI 缺前端构建/lint/安全扫描/Docker build 步骤；建议推送范围 `4b857d4..HEAD` 与验收步骤已列出 |
| 10 | 未解决问题 | **PARTIAL** | 11 项全部有归属与严重度（外部验证 3 项、CI 覆盖、digest 固定、扫描器已知例外、风格类 Ruff），无未分类未知项 |

## 距 PRODUCTION READY 的门槛（升级条件）

全部满足才可升级：

1. 在具备 Docker 的环境完成 §2 清单（构建、非 root 实测、healthcheck、
   卷持久化重启、备份/恢复全链路）。
2. 对产出镜像执行 Trivy（HIGH/CRITICAL 清零或有书面豁免）。
3. 三个 IM 平台与至少一个真实模型 provider 的沙箱联通回归（非生产数据）。
4. 推送后远端 CI 对 `4b857d4..HEAD` 全绿，且补齐前端构建、lint、安全
   扫描、Docker build 步骤（或书面接受缺口）。
5. 基础镜像固定 digest；若计划多实例，先完成 SQLite 原子领取改造并以
   多进程并发测试证明（在此之前部署文档的单实例约束有效）。

## 部署约束（运维必须知晓）

- **单实例**：每个数据目录只允许一个进程（flock，exit 75）。`--restore`
  前必须先停服务。容器 1 副本；systemd/launchd 单进程。见
  `docs/DEPLOYMENT.md §1.7`。
- **回环**：管理面与 Bot 控制通道只发布 127.0.0.1；对外经反向代理。
- **一次性状态在内存**：重启后所有待审批请求、A2A nonce、限流计数与访客
  配额账本状态重置（方向是失败关闭：审批需重做，不会默认放行）。
- **平台降级**：无 `dir_fd/O_NOFOLLOW`/`flock` 的平台启动日志会出现显式
  警告，文件工具与实例互斥降级为较低安全下限。
