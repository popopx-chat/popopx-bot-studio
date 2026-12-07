# 故障排查

先跑两条只读命令，大多数问题在第 1 步就能定位：

```bash
cd studio
../.venv/bin/python -m app.main --check          # 配置、目录权限、依赖、i18n 目录
../.venv/bin/python -m app.main --self-test --group config
```

`--check` 输出 JSON，退出码非 0 表示有缺失依赖或配置问题。日志默认 `text`；
设 `STUDIO_LOG_FORMAT=json` 可得到带 `request_id`/`trace_id` 的单行 JSON，便于按
请求串联。

## 1. 启动失败

| 报错 | 原因 | 处理 |
| --- | --- | --- |
| `STUDIO_HOST=... 非回环地址` | 未显式允许对外监听 | 改回 `127.0.0.1`，或确需暴露时设 `STUDIO_ALLOW_LAN=1` |
| `STUDIO_ENV=production 时必须设置 STUDIO_ADMIN_TOKEN` | 生产环境缺令牌 | 写入 ≥16 字符的随机令牌（`python3 -c "import secrets;print(secrets.token_hex(32))"`） |
| `不能是弱值` | 用了示例/短令牌 | 换强随机值；`.env.example` 的占位值本就会被拒 |
| `STUDIO_PORT=... 超出合法端口范围` / `BOT_WS_PORT_MAX 必须不小于 ...` | 数值越界 | 修正整数配置 |
| `MAC_NODE_URL=... 非回环地址` | 桥接令牌可能外送 | 改回 `http://127.0.0.1:18920` |
| `REASONER_BASE_URL=... 明文 http 只允许回环` | 远端推理用了 http | 远端改 https；本地 Ollama 用 `http://127.0.0.1:11434/v1` |
| `权限为 0644（应为 0600）` 警告 | `.env`/状态/密钥文件过宽 | `chmod 600 <file>`；目录 `chmod 700 <dir>` |

## 2. 401 / 403 / 429

- **401**：没有令牌、令牌错误、或 Cookie 会话已过期。确认 `X-Studio-Token`
  与 `.env` 中的值一致；`?token=` 默认无效，先看 `STUDIO_ALLOW_QUERY_TOKEN`。
- **Cookie 路径的 401**：重新 `POST /api/admin/session/cookie`；轮换管理令牌会
  让旧 Cookie 立即失效。
- **CSRF 失败**：状态修改请求缺少同源 `Origin/Referer`，或 `X-CSRF-Token` 与
  `studio_csrf` Cookie 不一致。
- **403**：已认证但能力不足。检查 Bot 的 `capp_t` 是否声明了该
  `domain.action`，以及执行画像的白名单/审批是否放行。
- **429**：认证失败限流（默认 20 次/300 秒/IP）或 Webhook 限流。读
  `Retry-After` 秒数后再试；确认没有脚本在轮换错误令牌。

## 3. `/ready` 返回 503

响应里的 `checks` 说明原因（不含路径或堆栈）：

| `checks` | 含义 | 处理 |
| --- | --- | --- |
| `database:"error"` | SQLite 不可读 | 看磁盘空间/权限（`0700` 目录、`0600` 文件）；确认没有第二个进程独占损坏的库 |
| `schema:"mismatch"` | 账本版本 ≠ 程序版本 | 升级程序或在服务停止时 `--restore` 匹配版本的备份；不要手改 `schema_migrations` |
| `data_dir:"missing"` | 数据目录不存在 | 检查 `STUDIO_DATA_DIR` 与卷挂载 |

`checks.cli:"missing"` **不会**让 `/ready` 失败：CLI 是可选依赖，缺失时离线降级。

## 4. 服务能启动但功能异常

| 症状 | 排查 |
| --- | --- |
| Bot 显示 offline / 启动无反应 | `--check` 是否提示 CLI 缺失；安装 `popopx-cli` 或设 `CLI_BIN_PATH`；端口段 `5230..5299` 是否被占用 |
| `端口耗尽` | 扩大 `BOT_WS_PORT_MAX` 或清理软删除 Bot（名称与端口仍被占用） |
| 消息不回复 | 看 `rules`/`router` 自检组；插件是否 enabled；网关日志里有没有 `denied` |
| 敏感工具没有执行 | 默认拒绝是设计：检查 `capp_t`、画像白名单与审批回执（签名/过期/一次性消费） |
| 工作流停在 `awaiting_user` | 需要用 `POST /api/admin/workflows/<id>/runs/<run>/decision` 审批；审批会写审计 `workflow.approval` |
| 语言没生效 | `STUDIO_LOCALE` 必须在 21 语种列表内，否则回退并告警 |
| Mac 日历没写入 | `MAC_NODE_ENABLED=0` 时只生成确认卡片；开启后确认桥接在 `127.0.0.1:18920` |

## 5. 备份/恢复失败

见 [`BACKUP.md`](./BACKUP.md) §5。最常见的三类：
`拒绝覆盖`（换文件名）、`恢复前校验失败`（换备份）、`拒绝降级恢复`（升级程序）。

## 6. Docker

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 容器 healthy 但控制台 401 | `STUDIO_ADMIN_TOKEN` 为空（fail-closed） | 在 `.env` 写入强令牌后 `docker compose up -d` |
| 启动即退出，日志 `Permission denied` 写 SQLite | 命名卷属主是旧 root | `docker run --rm -v popopx-bot-studio-data:/d --user root alpine chown -R 10001:10001 /d` |
| 宿主机访问不到 | 端口只绑 `127.0.0.1` | 从本机访问，或反代；不要改成裸端口映射 |
| 容器内 Bot 无法启动 | 镜像不含 CLI（零二进制捆绑） | 按 compose 末尾 opt-in 挂载宿主 CLI，恢复回环监听 |

## 7. 提交缺陷前

请附上：`VERSION`、`--check` 输出（去掉令牌）、失败的自检分组与断言名、
`request_id`（响应头）、以及最小复现步骤。**不要**粘贴真实令牌、数据库或
聊天正文；安全漏洞请走 [`SECURITY.md`](../SECURITY.md) 的私下报告通道。
