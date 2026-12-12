# 部署指南

三种部署方式：Docker Compose（推荐）、macOS launchd、Ubuntu systemd。所有方式
共享同一套回环优先约束与配置入口（`.env` 或环境变量，见
[`ENVIRONMENT.md`](./ENVIRONMENT.md)）。

## 1. Docker / Compose

### 1.1 镜像设计（`Dockerfile`）

- **多阶段构建**：`builder` 阶段只安装 `studio/requirements.txt`（运行期依赖，
  全部精确版本），`runtime` 阶段用 `COPY --from=builder /install /usr/local`
  只带安装产物，不携带 pip 缓存、源码编译中间件或开发依赖。
- **固定基础镜像**：`python:3.11.18-slim-bookworm`，构建与运行两个阶段**同时钉住 manifest
  list digest**（`@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1`，
  2026-12-08 取自 Docker Hub registry）。升级时两处 `FROM` 一起替换：

  ```bash
  docker pull python:3.11.18-slim-bookworm
  docker inspect --format '{{index .RepoDigests 0}}' python:3.11.18-slim-bookworm
  # 把两处 FROM 的 @sha256:... 同步替换；不要在离线环境猜哈希
  ```

  `studio/app/selftest_p3.py` 有一条断言逐字钉住这两个 `FROM` 行，改一处不改另一处会立刻红灯。
- **CI 容器验证**：`.github/workflows/ci.yml` 的 `container` job 会真实 `docker build`、
  `docker compose config` 断言加固开关、跑 `scripts/ci/container-check.sh`（非 Root、回环发布、
  `/healthz` `/ready`、未授权 401、重启后数据保留、无 CLI 二进制），最后用 Trivy 扫
  HIGH/CRITICAL。Trivy 只对**有修复可用**的 CVE 失败关闭（`ignore-unfixed: true`）：
  Debian vendor 标记 `will_not_fix` / `fix_deferred` / `affected` 的条目不计入门禁
  （完整清单由 CI 的非阻塞完整扫描导出为 `trivy-full-report` 工件，随时可审计），
  本镜像无法修复，不永久阻塞门禁。镜像构建时执行 `apt-get upgrade` 应用
  bookworm-security 补丁，并删除运行期不需要的 pip/setuptools/wheel（缩小攻击面，
  同时清除其 vendored 组件的已知 CVE）。本机无 Docker 时该脚本以退出码 3 报 BLOCKED，
  不伪造通过。

- **明确运行用户**：专用非 Root 用户 `popopx`（默认 UID/GID 10001，可用
  `--build-arg POPOPX_UID/POPOPX_GID` 对齐宿主）。
- **持久化目录**：`/var/lib/popopx-studio`（SQLite 账本 WAL、`bots/` 工作区、
  `backups/`、各密钥文件），Compose 用命名卷 `studio-data` 挂载。
- **Healthcheck**：镜像内 `HEALTHCHECK` 每 30 秒请求 `/healthz`（存活探针，
  兼容旧部署）。编排系统若需要「关键依赖坏掉就摘流」，请对 `/ready` 做就绪检查。

### 1.2 首次部署

```bash
cp .env.example .env && chmod 600 .env
# 写入强管理令牌（≥16 字符，非示例占位）：
python3 -c "import secrets;print(secrets.token_hex(32))"   # 粘进 .env

docker compose config          # 干跑校验变量与端口
docker compose build
docker compose up -d
docker compose ps              # healthcheck 转 healthy 后控制台才可用
```

打开 `http://127.0.0.1:8090/`（宿主侧端口可用 `STUDIO_HOST_PORT` 覆盖）。
容器内部监听 `0.0.0.0:8090` 是 Docker 端口转发的要求，**对外是否可达完全由
`ports:` 的 `127.0.0.1:` 前缀决定**；不要改成裸端口映射。

### 1.3 安全选项（默认已开，勿删）

- `cap_drop: ALL`、`security_opt: no-new-privileges:true`
- `tmpfs /tmp:size=64m`
- 日志轮转 `json-file` 10 MiB × 3
- `STUDIO_ADMIN_TOKEN` 缺省为空 → 管理路由全部 401（fail-closed）

### 1.4 数据卷与升级

```bash
docker compose down                 # 不删卷
docker compose build && docker compose up -d
```

旧版本（root 运行）留下的命名卷属主是 root；升级后一次性迁移、**不删数据**：

```bash
docker run --rm -v popopx-bot-studio-data:/d --user root alpine chown -R 10001:10001 /d
```

绑定挂载且宿主 UID 不同时，用 `POPOPX_UID/POPOPX_GID` 重建镜像，而不是放宽目录权限。

### 1.5 容器内没有 CLI

镜像不含 `popopx-cli`（零二进制捆绑），Studio 以离线模式运行：规则/路由/插件/
Open API/冷备可用，Bot 生命周期操作优雅降级。需要真实控制 Bot 时，见
`docker-compose.yml` 末尾的 opt-in 注释：由宿主安装并校验 CLI 后只读挂载，
`network_mode: host`（仅 Linux）并恢复 `STUDIO_HOST=127.0.0.1`。

### 1.6 备份

```bash
docker compose exec studio python -m app.main --backup
```

命名卷数据请同时做卷级快照；恢复命令与校验流程见 [`BACKUP.md`](./BACKUP.md)。

### 1.7 单实例运行约束（适用于全部部署方式）

同一个数据目录（`STUDIO_DATA_DIR`）同一时刻只允许一个 Studio 进程：启动时
对 `<数据目录>/studio-runtime.lock` 取 `flock` 排他锁，取不到就向 stderr
打印当前持有者（PID 与用途）并以退出码 75 拒绝启动；`--restore` 也持同一
把锁，因此恢复前必须先停服务。

自 schema v16/v17 起，16 态任务审批、A2A/PAP nonce、平台限流计数
（`platform_rate_hits`）、访客配额账本（`max_uses` 条件更新）都已落 SQLite，
跨重启保留。仍只存在于进程内存并且**重启即失效**的是：`ResourceGate`
待审批记录、`ToolApprovalBroker` 待决工具审批、IM 出站发件箱与执行器句柄；
重启后一律 fail-closed——待审批重做、未完成运行按未恢复处理、IM 出站不补发。
多进程同时服务会让这些进程内状态彼此不可见，因此单实例约束仍是安全边界，
不是性能开关。逐项语义见 [`OPERATIONS_RUNBOOK.md`](./OPERATIONS_RUNBOOK.md) §6。

不支持 `flock` 的平台会打印降级警告后以单实例假设继续运行，此时必须由部
署层保证只有一个实例（systemd/launchd 单进程、容器 1 副本）。横向扩容
（多实例）当前**不受支持**；未来若需要，应先做基于 SQLite 的原子领取改造
（例如访客配额的 `UPDATE … WHERE uses < max_uses` 条件更新），而不是只加
进程内锁。

## 2. macOS（launchd）

```bash
./install_macos.sh            # 安装依赖、生成 .env（0600）、写 launchd plist
./start_macos.sh              # 前台调试启动
launchctl list | grep popopx  # 服务状态
tail -f var/studio/studio.log # 若脚本配置了日志重定向
```

- 默认只监听 `127.0.0.1:8090`；`--lan` 是把管理面暴露到局域网的显式决定。
- 卸载/升级不会覆盖已存在的 `.env`。

## 3. Ubuntu 22.04（systemd）

```bash
sudo ./install_ubuntu22.sh
systemctl status popopx-bot-studio
journalctl -u popopx-bot-studio -f
```

安装脚本创建专用系统用户与主组、写入 `0600` 的 `.env`，并调用
`python -m app.main --check` 自检依赖与目录权限。

## 4. 裸进程

```bash
cd studio
../.venv/bin/python -m app.main --check
../.venv/bin/python -m app.main --serve
```

`--check` 退出码非 0 表示配置/权限/依赖有问题，先修再启动。

## 5. 反向代理与对外暴露

Studio 自带令牌门禁但没有 TLS 与多用户模型。确需远程访问时：

1. 保持 Studio 监听回环（或仅在容器网络内监听），由 Nginx/Caddy 终结 TLS；
2. 代理层必须**覆盖**（不是透传/追加）`X-Forwarded-Proto`。会话 Cookie 的
   `Secure` 属性取自该头（`studio/app/main.py` 的 `_cookie_secure`）；若客户端
   自带的伪造头被原样转发，攻击者可诱导 `Secure` 判定错误。Nginx 用
   `proxy_set_header X-Forwarded-Proto $scheme;`（Caddy 默认覆盖），并保证应用
   端口只对反代可达（回环或容器网络），禁止客户端直连 —— 直连时该头同样可被伪造；
3. 代理层加 IP 允许清单、请求体上限与访问日志；
4. `STUDIO_ALLOW_LAN=1` 只在确实需要非回环监听时开启；
5. 不要把 Bot 控制端口段（`5230..5299`）发布到任何公网接口。

## 6. 探针

| 探针 | 用途 | 正常 | 失败 |
| --- | --- | --- | --- |
| `GET /healthz`（/health、/api/health 同源） | 进程存活 | 200 `{ok:true,...}` | 进程/事件循环不可用 |
| `GET /ready` | 关键依赖可服务 | 200 `{ok:true,ready:true,checks:{...}}` | 503 `{ok:false,ready:false,checks:{...}}` |

`/ready` 只在 SQLite 不可读或 schema 版本与程序不一致时失败；CLI 缺失、外部
Provider 不可达等可选依赖只作为 `checks.cli` 等信息字段，不会让实例被判死。
两个探针都不返回数据目录路径、异常堆栈或任何 Secret。

## 7. 发行（tag）流程与不可变性

`.github/workflows/release.yml` 只在推送 `v*` 标签时运行，顺序是：

1. 全量自检门禁（49 组 / 14431 条断言 / 0 失败），计数 grep 硬断言；
2. 校验标签与根 `VERSION` 一致、检出提交与 `GITHUB_SHA` 一致；
3. 从 `CHANGELOG.md` 抽取 `## [x.y.z]` 段落作为发行说明；
4. `scripts/build-release.sh --builtin-pubkey <签名公钥> --security <0|1> --tests <记录>`
   离线打包并 `sha256sum --check`；同时把公钥写进归档内置信任锚并生成
   `release-manifest.json`；
5. 用 `RELEASE_SIGNING_KEY` secret 对归档、`SHA256SUMS.txt` 与 `release-manifest.json`
   各做一次 Ed25519 分离签名，并立即用对应公钥验签（缺 secret 或验签失败 = 拒发）；
   公钥以 `UPDATE_PUBKEY=` 写入 Actions Step Summary，供各部署实例配置自动更新校验；
6. 若该标签**已有** Release：用 `gh release download` 取回既有资产与正文，交给
   `scripts/ci/verify-release-assets.sh` 逐文件比对 SHA-256 与规范化后的正文——
   完全一致 = 幂等成功，任何差异 = 失败并列出差异项，**不覆盖、不改写**；
7. 若不存在：`gh release create --verify-tag` 首次发布，附件为归档、`SHA256SUMS.txt`、
   `BUILD-MANIFEST.json`、`release-manifest.json` 以及三个 `.sig` 签名文件（共 7 个）。

注意：`build-release.sh` 的清单包含 `created_at` 时间戳，因此同一条提交的两次打包**不会**逐字节
相同。对已发布的标签刻意重跑会以「差异」失败关闭（fail-closed），而不是静默覆盖；这是设计选择，
不是缺陷。要发新内容就发新版本号，永远不要移动或删除已发布的标签。
