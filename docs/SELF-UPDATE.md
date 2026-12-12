# 签名安装包校验与自更新

自更新只信任**发行者签名**，不信任 HTTPS 本身：GitHub Releases 上的资产先过
Ed25519 detached 签名与 SHA-256 清单，再进入 staging；任何一步失败都保留旧版本。
环境变量清单见 [ENVIRONMENT.md](./ENVIRONMENT.md) §8。

## 1. 信任链

发布端（`release.yml`）与消费端（`auto_update.py`）使用同一条链：

1. `RELEASE_SIGNING_KEY`（32 字节种子的 64 位十六进制文本）对
   `SHA256SUMS.txt` 与归档各生成一个 detached `.sig`（base64url 无填充，64 字节）；
2. `SHA256SUMS.txt` 必须**恰好**列出归档与 `BUILD-MANIFEST.json` 两项，
   摘要为 64 位小写十六进制，条目不得含路径、不得重复；
3. `SHA256SUMS.txt` 的签名先用 `UPDATE_PUBKEY`（逗号分隔可轮换）验签；
4. `BUILD-MANIFEST.json` 的 SHA-256 必须等于清单值，且 `schema` 为
   `popopx.release.manifest.v1`、`version`/`name` 与 tag 一致；
5. 归档的 SHA-256 必须等于清单值；归档 `.sig` 存在时还必须验签通过；
6. 归档按流式安全解包（见 §3），归档内 `VERSION` 与 manifest 的版本都要与 tag 一致。

远端 URL 只允许 `https`、端口 443，主机白名单为 `api.github.com`、`github.com`、
`objects.githubusercontent.com`、`release-assets.githubusercontent.com`；
重定向手动跟随 **≤4 跳**，每一跳重新过白名单。响应/归档体积均有上限
（JSON 256 KiB、归档 512 MiB）。

## 2. 检查与版本比较

- CLI：`python3 -m app.main --update-check`（只读：拉取 latest release、验签、
  校验清单，不下载归档、不改目录）。
- HTTP：`GET /api/admin/self-update/status`、`POST /api/admin/self-update/check`。
- 周期：`UPDATE_CHECK_INTERVAL_HOURS ≥ 1` 时后台按小时执行 **check**；
  `0` = 只手动。周期任务**只检查，不自动替换**。
- 版本比较按语义版本：`2.0.0-rc.1 < 2.0.0`，`+build` 元数据不参与比较；
  latest 不高于当前版本时 `prepare` 直接返回 `up_to_date`。

`UPDATE_ENABLED=0` 或 `UPDATE_PUBKEY` 为空时，检查/应用一律拒绝
（`503 update_disabled` / `503 update_pubkey_missing`）。

## 3. 下载与 staging

`prepare` 在运行目录的**同一父级**创建 `.<install>.staged-*`（0700），
归档流式落盘、边下边计体积，超限即中止。解包规则：

- 成员数 ≤50,000，解包总量 ≤1 GiB；
- 拒绝绝对路径、空段、`.`/`..`、反斜杠归一化后的越权段；
- 顶层目录必须恰好是 `popopx-bot-studio-<version>/`；
- 拒绝符号链接、硬链接、设备、FIFO 等一切非目录/普通文件条目；
- 目标路径解析后必须仍在解包根内；setuid/setgid/sticky 位被剥离
  （`mode & 0o777`）；
- 解包后校验 `VERSION` 与 `BUILD-MANIFEST.json` 的版本。

任何失败（含网络错误、摘要/签名不符、解包拒绝）都会删除整个 staging 目录；
运行目录不会被触碰。

## 4. 应用：两次 rename + 保留条目

`apply` 的前置条件（不满足直接拒绝）：

- 目标版本形状合法；`UPDATE_INSTALL_DIR` 是绝对路径、存在、不是符号链接；
- 运行目录不是 git 工作区（含 `.git` 拒绝目录交换）；
- 数据目录若位于运行目录内，必须在保留条目之下，否则拒绝；
- staging 目录位于运行目录的同一父级；
- 没有未完成的更新标记（有则先 `recover_on_start`，否则 409 `update_pending`）；
- 已配置 `UPDATE_RESTART_COMMAND`（JSON 字符串数组，不经 shell）；
- staging 的 `VERSION` 等于目标版本；新树不得自带保留条目；
  运行目录的顶层条目必须全部属于「新树 ∪ 保留条目」，未知条目拒绝。

保留条目固定为 `.env`、`.venv`、`var`、`dist`。交换顺序：

1. 写 0600 标记 `phase=prepared`（位于 `<install>.update-marker.json`）；
2. `install → <install>.old-<UTC 时间戳>`（rename 1）；标记 `swapped_old`；
3. 逐个把旧目录里的保留条目 rename 进新树；标记 `preserved_moved`；
4. `staged → install`（rename 2）；标记 `installed_new`；
5. 以 `cwd=install` 执行重启命令（30 秒超时，环境带 `POPOPX_UPDATE_RESTART=1`）；
6. 成功：标记 `completed`，删除旧目录，清除标记，返回 from/to/restart_code。

## 5. 重启失败与回滚

重启命令返回非 0 / 超时（124）/ 无法执行（127）时：

1. 标记 `restart_failed` 并记录重启输出（≤512 字符）；
2. `install → <install>.failed-<时间戳>`；
3. 把新树里的保留条目搬回旧目录，`old → install`（反向恢复）；
4. 标记 `rolled_back`，再次执行重启命令（旧版本），记录
   `rollback_restart_code`；
5. 抛出 `restart_failed`：新版本失败、已回滚旧版本；若旧版本也没起来，
   错误信息会明说。

若「新目录 → failed」这一步 rename 都失败，保留标记并报
`restart_failed`，绝不再继续破坏现场。

## 6. 崩溃恢复（`recover_on_start`）

服务启动时（插件加载前）读取标记并收敛，结果写入启动告警。状态机：

| 标记 phase | 现场 | 收敛动作 / 返回状态 |
| --- | --- | --- |
| 无标记 | — | `none` |
| `prepared` | 尚未交换 | 删除 staging，清标记 → `discarded_prepared` |
| `swapped_old` / `preserved_moved` | 旧目录已改名 | `install` 已存在 = 崩溃在第二次 rename 后 → 向前完成 `completed_forward`；否则把保留条目搬回旧目录、`old → install` → `rolled_back` |
| `installed_new` / `completed` / `restart_failed` | 新树在跑或已终态 | `install` 存在 = 新版本可用 → 删旧目录 → `cleaned`；`install` 不存在 = 把保留条目搬回旧目录并恢复 → `cleaned`；两者都没有 → `manual_recovery_needed`（不动现场） |
| `rolled_back` | 已回滚 | 清 failed 目录与标记 → `cleaned_after_rollback` |
| 其他 | 无法识别 | 清标记 → `unknown_phase_discarded` |

## 7. 发布侧签名（GitHub Actions）

`release.yml` 在自检门禁之后、发布之前：

1. 安装 `cryptography==51.0.1`，要求 `RELEASE_SIGNING_KEY` secret 存在——**缺失即拒发**，
   不发布未签名资产；从种子派生公钥；
2. `scripts/build-release.sh --builtin-pubkey <公钥> --security <0|1> --tests <记录>`
   打包：把归档内 `studio/updater/builtin_key.py` 改写为该公钥（这是新更新器的
   内置信任锚；源码树保持空元组），并生成 `release-manifest.json`
   （schema `popopx.studio.release-manifest.v1`、`tarball_sha256` 与归档一致）；
   `SHA256SUMS.txt` 仍**恰好**两条（归档 + `BUILD-MANIFEST.json`）；
3. 用 `scripts/sign-release-asset.py` 对 `SHA256SUMS.txt`、归档与
   `release-manifest.json` 分别签名；
4. 立即验证三份 `.sig`（fail-closed），并断言归档内 `builtin_key.py` 就是本次签名公钥；
5. 把公钥以 `UPDATE_PUBKEY=<base64url>` 写入 Actions Step Summary；
6. 首次发布上传 7 个附件：归档、`SHA256SUMS.txt`、`BUILD-MANIFEST.json`、
   `release-manifest.json`、`SHA256SUMS.txt.sig`、`<归档>.sig`、
   `release-manifest.json.sig`。已存在的 Release 只做逐字节/正文比对，不覆盖、不改写。

`security_only` 自动更新依赖清单里的 `security` 布尔值；流水线从仓库变量
`RELEASE_SECURITY`（默认 `0`）透传，安全发行时在仓库设置里置 `1`。

本地生成/轮换发行钥：

```bash
python3 scripts/sign-release-asset.py keygen --out release-signing.key   # 0600，拒覆盖
python3 scripts/sign-release-asset.py pubkey  --key release-signing.key  # → UPDATE_PUBKEY
POPOPX_RELEASE_SIGNING_KEY="$(cat release-signing.key)" \
  python3 scripts/sign-release-asset.py sign --in dist/SHA256SUMS.txt --out dist/SHA256SUMS.txt.sig
python3 scripts/sign-release-asset.py verify --public-key "$PUB" \
  --in dist/SHA256SUMS.txt --sig dist/SHA256SUMS.txt.sig
```

## 8. 运维步骤

```bash
# .env（部分）
UPDATE_ENABLED=1
UPDATE_PUBKEY=<发行公钥 base64url，逗号分隔可轮换>
UPDATE_INSTALL_DIR=/opt/popopx-bot-studio
UPDATE_RESTART_COMMAND='["/usr/bin/systemctl","restart","popopx-bot-studio"]'
UPDATE_CHECK_INTERVAL_HOURS=6

python3 -m app.main --update-check          # 先只读验证签名与版本
python3 -m app.main --update-apply --yes    # 下载→验签→交换→重启，失败自动回滚
```

HTTP 等价操作：`POST /api/admin/self-update/apply`，body 必须含
`{"confirm": "<当前 VERSION>"}`，不一致返回 `409 confirm_mismatch`。
`--lan` 不影响更新通道；更新只使用固定的 GitHub 主机白名单。

## 10. 签名原子在线更新（`popopx-studio update`）

旧通道就地交换运行目录，需要手工停服务；新通道把「排空租约 → 物理备份 → 双目录
原子切换 → 健康探测 → 失败回滚」收进一条命令，配置键是 `POPOPX_STUDIO_*`
（见 [ENVIRONMENT.md](./ENVIRONMENT.md) §8.1，回退到旧 `UPDATE_*`）。

### 10.1 目录布局

```
<install>                         符号链接 → <install>.releases/<version>
<install>.releases/<version>/     各版本完整树（含 VERSION）
<install>.releases/shared/        .env / .venv / var / dist（跨版本共享）
<install>.update-journal.json     0600 更新记录（progress + 回滚依据）
```

`DeploymentLayout` 只接管空目录、受管符号链接或原样的运行目录；git 工作树、
指向别处的符号链接、shared 冲突、`.env` 非 0600 / `var` 非 0700 一律拒绝。
首次 apply 自动 bootstrap：把现有目录内容挪进 release、建 shared 链接。

### 10.2 信任链（比 §1 多一层清单）

`SHA256SUMS.txt`（恰好 2 条：归档 + `BUILD-MANIFEST.json`）**与**
`release-manifest.json` 都必须有有效 Ed25519 `.sig`；清单的 `tarball_sha256`
必须等于 SUMS 的归档摘要；`BUILD-MANIFEST` 的摘要/schema/`name`/`version`
必须与 tag 一致；归档 `.sig` 存在时同样验签。公钥来源：显式配置 →
`POPOPX_STUDIO_UPDATE_PUBKEY` → `UPDATE_PUBKEY` → 归档内置
`builtin_key.py`（发行流水线写入）。任何一步失败保留现场。

### 10.3 命令与流程

```bash
popopx-studio update status   [--json]
popopx-studio update check    [--json]        # 只读：拉取、验签、策略判定
popopx-studio update apply --yes [--offline] [--timeout 30] [--trace-id ID]
popopx-studio update rollback --yes [--reason manual]
popopx-studio update resume   [--reason manual]
```

`apply` 顺序：

1. preflight：公钥、布局、停止/启动命令、回环健康 URL 缺一不可；
2. 下载归档到 `<install>.releases/.staging-*`（0700），逐环验签（10.2）、
   流式安全解包（同 §3 规则）、stage 成版本目录；
3. 排空：`TaskDispatchWorker.enter_drain_mode()` 停止认领新作业，等待
   `dispatch_jobs` 的 leased/accepted/running 租约与进程内活跃作业归零；
   通过运营中心触发时还等待运行中的工作流；宽限超时不强杀，写
   `self_update.drain_timeout` 审计并 `409` 拒绝切换；`resume_claims()` 恢复；
4. 写 journal（phase=prepared，含 drain 结果）；
5. 分离进程（`python -m updater.rollout`）执行：停旧版 → 备份
   `<db>.pre-update-<version>.bak`（0600 + `integrity_check`）→ 原子切换符号
   链接 → 启动新版 → 探测 `/healthz`（回环、`ok=true`、版本正好是新版本）；
6. `completed`；任一步失败自动 `rollback`：切回旧 release、用备份还原数据库、
   启动旧版并可再探测。

`update resume` 只调用服务的 `/api/admin/ops/update/resume`，服务未运行视为成功
（没有 Worker 需要恢复认领）。策略 `POPOPX_STUDIO_AUTO_UPDATE`：
`manual` 只手动；`security_only` 仅清单 `security: true`；`auto` 全部；
周期检查不越权——自动应用同样走完整排空/备份/探测流程。

### 10.4 运营中心 API

`GET /api/admin/ops/update/status`（版本、策略、公钥指纹、布局、journal、
`ready_to_apply`）与 `POST .../check|drain|resume|apply|rollback`。`apply` 要求
`confirm == 当前版本`（可带 `grace` 秒），`rollback` 的 `to` 必须等于 journal 的
`from_version`。每次动作以 `trace_id` 写 `admin_audit_logs`，target 为
`update:<trace_id>`，可在 `trace` 面板按时间线审计。

## 9. 已验证与未验证

已验证（离线自检 `auto_update` 225 条 + `signed_update` 380 条断言 + 真实签名 CLI）：
旧通道的信任链每一环失败码与「失败不触碰运行目录」、staging 失败清理、解包攻击矩阵、
两次 rename 与保留条目、重启失败反向回滚、全部 `recover_on_start` 相位、签名工具的
keygen/权限/拒覆盖/轮换/篡改/错钥；新通道的 `release-manifest.json` 逐字段校验与签名
矩阵、策略判定、双目录布局与拒绝路径、journal、排空等待/超时审计、物理备份、网络
篡改矩阵、健康失败自动回滚并还原数据库、服务端 apply/rollback 与运营中心 API、真实
CLI 子进程。

**未验证 / BLOCKED**：

- 真实 GitHub Release 的下载闭环（自检与沙箱无网络；URL 白名单逻辑用注入
  transport 覆盖）：需要在一次真实发版后跑 `--update-check` 与
  `popopx-studio update check`；
- 对**正在运行**的本服务做原地替换与重启的真机演练：目前用临时目录 +
  假重启命令覆盖状态机——需要一台可丢弃的部署实例；
- `release.yml` 扩展后的 7 附件发布尚未在 CI 实跑（按裁定不新建 Tag/Release）；
  「Release 已存在」分支同样未实跑过。
