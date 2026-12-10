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

`release.yml` 在打包并自检 `sha256sum --check` 之后、发布之前：

1. 安装 `cryptography==51.0.1`；
2. 要求 `RELEASE_SIGNING_KEY` secret 存在——**缺失即拒发**，不发布未签名资产；
3. 用 `scripts/sign-release-asset.py` 对 `dist/SHA256SUMS.txt` 与归档分别签名；
4. 立即用对应公钥对两个 `.sig` 验签（fail-closed）；
5. 把公钥以 `UPDATE_PUBKEY=<base64url>` 写入 Actions Step Summary；
6. 首次发布上传 5 个附件：归档、`SHA256SUMS.txt`、`BUILD-MANIFEST.json`、
   `SHA256SUMS.txt.sig`、`<归档>.sig`。已存在的 Release 只做逐字节/正文
   比对，不覆盖、不改写。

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

## 9. 已验证与未验证

已验证（离线自检 `auto_update` 225 条断言 + 真实签名 CLI）：信任链每一环的
失败码与「失败不触碰运行目录」、staging 失败清理、解包攻击矩阵、两次 rename
与保留条目、重启失败反向回滚、全部 `recover_on_start` 相位、签名工具的
keygen/权限/拒覆盖/轮换/篡改/错钥。

**未验证 / BLOCKED**：

- 真实 GitHub Release 的下载闭环（自检与沙箱无网络；URL 白名单逻辑用注入
  transport 覆盖）：需要在一次真实发版后跑 `--update-check`；
- 对**正在运行**的本服务做原地替换与重启的真机演练：目前用临时目录 +
  假重启命令覆盖状态机——需要一台可丢弃的部署实例；
- `release.yml` 新增的签名/验签步骤与 5 附件发布尚未在 CI 实跑；
  「Release 已存在」分支仍未实跑过。
