# 数据备份与恢复

Studio 有两类备份，不要混淆：

| 类型 | 对象 | 入口 | 典型用途 |
| --- | --- | --- | --- |
| **账本备份**（`backup-*.db`） | 整个 SQLite 账本（Bot、任务、审计、协商记录…） | CLI `python -m app.main --backup` | 整机迁移、灾难恢复、升级回滚 |
| **冷备包**（`.botbundle` / `.pbsb`） | 单个 Bot 的隔离目录与配置 | 管理 API `/api/admin/backup/export`、`import` | 单个 Bot 交付/搬家 |

## 1. 账本备份（CLI）

必须在 `studio/` 目录下、用运行 Studio 的同一 Python 解释器执行：

```bash
cd studio

# 备份到默认目录 <data_dir>/backups/backup-YYYYmmdd-HHMMSS-xxxx.db
#（已激活 venv 时可直接用 python3；否则用 ../.venv/bin/python）
python3 -m app.main --backup
../.venv/bin/python -m app.main --backup

# 指定目标文件（目标已存在时拒绝覆盖，绝不静默替换）
../.venv/bin/python -m app.main --backup /safe/place/studio-$(date +%F).db

# 备份后只保留最新 10 份（默认读取 STUDIO_BACKUP_KEEP=20）
../.venv/bin/python -m app.main --backup --backup-keep 10
```

实现保证（与 `app/database.py` 一一对应）：

- 使用 `sqlite3` 在线备份 API，在 WAL 模式下取**一致快照**；服务运行中也可备份。
- 先写临时名，`integrity_check` 通过后才原子改名；失败不留半截文件。
- 备份文件权限 `0600`，输出 JSON 含 `path`、`bytes`、`sha256`、`integrity`、
  `schema_version`，退出码 0；任何失败退出码 1，原因打到 stderr。
- 保留策略只清理 `backup-*.db`（按 mtime 保留最新 N 份），
  **绝不触碰** `*.pre-restore-*` 回滚副本；`--backup-keep 0` 停用清理。

## 2. 账本恢复（CLI）

> 恢复前请**停止服务**（`systemctl stop popopx-bot-studio` /
> `launchctl stop ...` / `docker compose stop studio`）。恢复会清掉目标旁的
> `-wal`/`-shm`：残留的旧 WAL 会把刚恢复的主文件再改回旧状态。

```bash
cd studio
../.venv/bin/python -m app.main --restore /safe/place/studio-2026-12-08.db
```

恢复流程（失败自动回滚，不需要手工修文件）：

1. 恢复前校验：`integrity_check` 必须为 `ok`，必须含 `schema_migrations`；
2. 备份 schema 版本 **高于**当前程序支持的版本 → 拒绝降级恢复；
3. 目标账本若存在，先复制为 `studio.db.pre-restore-<时间戳>-<随机>`（0600）；
4. 原子替换后再次 `integrity_check`；失败则用 `pre-restore` 副本回滚；
5. 输出 JSON：`path`、`restored_from`、`previous`、`integrity`、`schema_version`、
   `bytes`、`sha256`；成功退出码 0，失败退出码 1。

恢复后启动服务：

```bash
systemctl start popopx-bot-studio
curl -s http://127.0.0.1:8090/ready    # 期望 {"ok":true,"ready":true,...}
```

`/ready` 会核对 schema 版本；版本不匹配时返回 503 并给出 `checks.schema`，
不要忽略。

## 3. 冷备包（单 Bot）

```bash
TOKEN="$(grep '^STUDIO_ADMIN_TOKEN=' .env | cut -d= -f2-)"

# 导出（可加 passphrase 加密；inline=true 时额外返回 base64）
curl -s -H "X-Studio-Token: $TOKEN" -H 'Content-Type: application/json' \
     -d '{"bot_id":"<bot_id>","passphrase":"<可选>"}' \
     http://127.0.0.1:8090/api/admin/backup/export

# 导入 / 还原
curl -s -H "X-Studio-Token: $TOKEN" -H 'Content-Type: application/json' \
     -d '{"bundle":"/path/to/xxx.botbundle","start":false}' \
     http://127.0.0.1:8090/api/admin/backup/import

# 列出备份目录里可还原的包
curl -s -H "X-Studio-Token: $TOKEN" http://127.0.0.1:8090/api/admin/backups
```

冷备包保存在 `<data_dir>/backups/`；`.json` 旁车只是校验元数据，不是可还原的备份。
包内可能含 Bot 身份材料，请按 Secret 对待。

## 4. 备份安全

- `backups/` 属于数据目录，权限 `0700`；备份文件 `0600`。拷离本机时请自行加密。
- 定期把最新备份与 `--backup` 的 JSON 输出（含 SHA-256）一起归档到独立介质；
  恢复前可先用 `python -c` 或 `sha256sum` 复核摘要。
- 审计日志没有自动清理策略（见 [`SECURITY.md`](../SECURITY.md) §5）；
  归档审计请用导出接口：`GET /api/admin/audit-logs/export?format=csv|json`。

## 5. 故障排查

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| `备份目标已存在，拒绝覆盖` | 目标路径已有文件 | 换文件名；保留策略只管理 `backup-*.db` |
| `备份快照完整性校验失败` | 源库损坏或磁盘满 | 先 `--check`，用更早备份恢复；检查磁盘 |
| `恢复前校验失败` | 文件不是 SQLite 或已损坏 | 换备份文件；不要手工改字节 |
| `备份缺少 schema_migrations` | 不是本应用的账本 | 确认备份对象 |
| `拒绝降级恢复` | 备份来自更新版本 | 升级程序后再恢复 |
| `恢复后校验失败，已回滚` | 落盘损坏（磁盘/权限） | 目标目录仍在旧数据；检查磁盘与 `0700/0600` |
