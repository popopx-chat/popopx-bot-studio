#!/usr/bin/env bash
#
# install.sh — POPOPX Bot Studio 一键零配置部署（macOS / Linux）
#
# 职责：
#   1. 自动安装运行环境：校验 Python ≥ 3.11，创建 .venv 并安装 studio/requirements.txt；
#   2. 创建隔离数据目录（默认 ~/.popopx-studio，0700）与日志目录；
#   3. 注册本地守护进程（macOS LaunchAgent / Linux systemd --user，均免 sudo），
#      默认只监听 127.0.0.1；显式 --lan 才写 0.0.0.0 并置 STUDIO_ALLOW_LAN=1；
#   4. 启动并轮询 /healthz 后，直接打印浏览器初始化链接：
#      http://127.0.0.1:<port>/setup
#
# 与 install_macos.sh / install_ubuntu22.sh 的分工：本脚本走「零配置」路径——
# 不写 .env、不下载 popopx-cli；管理员凭证由首启零配置引导生成（0600，打印到
# 日志），也可直接在 /setup 网页里设置。初始化完成后向导永久锁定。需要生产级
# .env 与 LaunchDaemon 的部署仍使用 install_macos.sh / install_ubuntu22.sh。
#
# 退出码：0 成功 / 1 致命问题 / 2 参数错误 / 70 平台或工具链不支持。

# CDPATH= 是刻意的（防止 CDPATH 劫持 cd）
# shellcheck disable=SC1007
set -euo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
REPO_DIR="$SCRIPT_DIR"
PORT="8090"
HOST="127.0.0.1"
DATA_DIR="${HOME}/.popopx-studio"
LABEL="chat.popopx.studio"
PYTHON_BIN=""
FOUND_PY=""
LAN=0
NO_START=0
DRY_RUN=0
MODE_CHECK=0
MODE_UNINSTALL=0

usage() {
  printf '用法：%s [选项]\n' "$(basename "$0")"
  printf '  --port N          监听端口（默认 8090，只对回环地址生效）\n'
  printf '  --lan             显式监听 0.0.0.0（同时写 STUDIO_ALLOW_LAN=1；默认绝不开）\n'
  printf '  --data-dir DIR    隔离数据目录（默认 ~/.popopx-studio）\n'
  printf '  --label NAME      守护进程名称（默认 chat.popopx.studio）\n'
  printf '  --python PATH     指定 Python ≥ 3.11 解释器\n'
  printf '  --no-start        只安装与注册，不立即启动守护进程\n'
  printf '  --check           仅做环境预检，不做任何改动\n'
  printf '  --uninstall       卸载守护进程与注册文件（保留数据目录）\n'
  printf '  --dry-run         打印计划动作，不落盘不启动\n'
  printf '  -h, --help        显示本帮助\n'
}

say()  { printf '[install] %s\n' "$*"; }
warn() { printf '[warn] %s\n' "$*" >&2; }
die()  { printf '[error] %s\n' "$*" >&2; exit 1; }

run() {
  if [ "$DRY_RUN" = "1" ]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --port)
      [ "$#" -ge 2 ] || die "--port 需要一个端口"
      PORT="$2"; shift 2 ;;
    --lan) LAN=1; shift ;;
    --data-dir)
      [ "$#" -ge 2 ] || die "--data-dir 需要一个目录"
      DATA_DIR="$2"; shift 2 ;;
    --label)
      [ "$#" -ge 2 ] || die "--label 需要一个名称"
      LABEL="$2"; shift 2 ;;
    --python)
      [ "$#" -ge 2 ] || die "--python 需要一个路径"
      PYTHON_BIN="$2"; shift 2 ;;
    --no-start) NO_START=1; shift ;;
    --check) MODE_CHECK=1; shift ;;
    --uninstall) MODE_UNINSTALL=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf '未知选项 %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$PORT" in
  ''|*[!0-9]*) die "--port 必须是数字：'$PORT'" ;;
esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  die "--port 超出 1-65535：$PORT"
fi
if [ "$LAN" = "1" ]; then
  HOST="0.0.0.0"
fi

PLATFORM="$(uname -s 2>/dev/null || echo unknown)"
VENV_DIR="$REPO_DIR/.venv"
VENV_PY="$VENV_DIR/bin/python"
LOG_DIR="$DATA_DIR/logs"
LOG_FILE="$LOG_DIR/studio.log"
PLIST_PATH="$HOME/Library/LaunchAgents/$LABEL.plist"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT_PATH="$UNIT_DIR/$LABEL.service"
PID_FILE="$DATA_DIR/studio.pid"

preflight() {
  local problems=0
  [ -f "$REPO_DIR/VERSION" ] || { warn "缺少 VERSION：$REPO_DIR 不像 Studio 仓库根"; problems=$((problems+1)); }
  [ -f "$REPO_DIR/studio/app/main.py" ] || { warn "缺少 studio/app/main.py"; problems=$((problems+1)); }
  [ -f "$REPO_DIR/studio/requirements.txt" ] || { warn "缺少 studio/requirements.txt"; problems=$((problems+1)); }
  case "$PLATFORM" in
    Darwin|Linux) ;;
    *) warn "不支持的平台：${PLATFORM}（只支持 macOS / Linux）"; problems=$((problems+1)) ;;
  esac
  local py="$PYTHON_BIN"
  if [ -z "$py" ]; then
    local candidate
    for candidate in "$VENV_PY" python3.13 python3.12 python3.11 python3; do
      if [ -x "$candidate" ] || command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
          py="$candidate"
          break
        fi
      fi
    done
  fi
  if [ -z "$py" ] || ! "$py" -c 'import sys, venv' >/dev/null 2>&1; then
    warn "找不到可用的 python3（需 ≥ 3.11 且含 venv 模块）"; problems=$((problems+1))
  else
    local ver
    ver="$("$py" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
    FOUND_PY="$py"
    say "Python OK：${py}（${ver}）"
  fi
  if [ -d "$DATA_DIR" ] && [ ! -w "$DATA_DIR" ]; then
    warn "数据目录不可写：$DATA_DIR"; problems=$((problems+1))
  fi
  if command -v lsof >/dev/null 2>&1 && lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    warn "端口 $PORT 已有进程监听（可能是已安装实例；重复安装会复用现有服务）"
  fi
  if [ -f "$DATA_DIR/setup.state.json" ]; then
    warn "检测到已完成初始化状态：$DATA_DIR/setup.state.json（/setup 已锁定）"
  fi
  return "$problems"
}

if [ "$MODE_CHECK" = "1" ]; then
  set +e
  preflight
  rc=$?
  set -e
  if [ "$rc" = "0" ]; then say "预检通过。"; exit 0; fi
  warn "预检发现 $rc 个问题。"
  exit 1
fi

if [ "$MODE_UNINSTALL" = "1" ]; then
  case "$PLATFORM" in
    Darwin)
      if [ -f "$PLIST_PATH" ]; then
        say "卸载 LaunchAgent：$LABEL"
        run launchctl bootout "gui/$UID/$LABEL" 2>/dev/null || true
        run rm -f "$PLIST_PATH"
      else
        say "未发现已注册的 LaunchAgent：$PLIST_PATH"
      fi ;;
    Linux)
      if [ -f "$UNIT_PATH" ]; then
        say "卸载 systemd --user 单元：$LABEL"
        run systemctl --user disable --now "$LABEL" 2>/dev/null || true
        run rm -f "$UNIT_PATH"
        run systemctl --user daemon-reload 2>/dev/null || true
      fi
      if [ -f "$PID_FILE" ]; then
        say "停止 nohup 后台进程（pid 文件：${PID_FILE}）"
        if [ "$DRY_RUN" = "0" ]; then
          kill "$(cat "$PID_FILE")" 2>/dev/null || true
        fi
        run rm -f "$PID_FILE"
      fi ;;
  esac
  say "数据目录保留未动：${DATA_DIR}（含管理员凭证与数据库；如需彻底清除请人工删除）"
  exit 0
fi

set +e
preflight
rc=$?
set -e
if [ "$rc" != "0" ]; then die "预检失败（$rc 个问题），未做任何改动。"; fi

say "安装仓库：$REPO_DIR"
say "数据目录：${DATA_DIR}（隔离，0700）"
say "监听地址：$HOST:$PORT$([ "$LAN" = "1" ] && printf '（显式 --lan）' || printf '（仅回环）')"

run mkdir -p "$DATA_DIR" "$LOG_DIR"
if [ "$DRY_RUN" = "0" ]; then
  chmod 700 "$DATA_DIR" 2>/dev/null || true
fi

if [ ! -x "$VENV_PY" ]; then
  local_py="${PYTHON_BIN:-$FOUND_PY}"
  [ -n "$local_py" ] || die "没有可用的 Python ≥ 3.11（可用 --python 指定）"
  say "创建虚拟环境：${VENV_DIR}（${local_py}）"
  run "$local_py" -m venv "$VENV_DIR"
fi
say "安装依赖：studio/requirements.txt"
run "$VENV_PY" -m pip install --disable-pip-version-check -q -r "$REPO_DIR/studio/requirements.txt"

write_macos_agent() {
  say "注册 LaunchAgent（用户级，免 sudo）：$PLIST_PATH"
  if [ "$DRY_RUN" = "1" ]; then
    printf '[dry-run] 写入 %s（%s --serve，端口 %s）\n' "$PLIST_PATH" "$VENV_PY" "$PORT"
    return 0
  fi
  mkdir -p "$(dirname "$PLIST_PATH")"
  {
    printf '<?xml version="1.0" encoding="UTF-8"?>\n'
    printf '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
    printf '<plist version="1.0">\n<dict>\n'
    printf '  <key>Label</key><string>%s</string>\n' "$LABEL"
    printf '  <key>ProgramArguments</key><array><string>%s</string><string>-m</string><string>app.main</string><string>--serve</string></array>\n' "$VENV_PY"
    printf '  <key>WorkingDirectory</key><string>%s</string>\n' "$REPO_DIR/studio"
    printf '  <key>EnvironmentVariables</key><dict>\n'
    printf '    <key>PYTHONUNBUFFERED</key><string>1</string>\n'
    printf '    <key>STUDIO_HOST</key><string>%s</string>\n' "$HOST"
    printf '    <key>STUDIO_PORT</key><string>%s</string>\n' "$PORT"
    printf '    <key>POPOPX_STUDIO_DATA_DIR</key><string>%s</string>\n' "$DATA_DIR"
    if [ "$LAN" = "1" ]; then
      printf '    <key>STUDIO_ALLOW_LAN</key><string>1</string>\n'
    fi
    printf '  </dict>\n'
    printf '  <key>RunAtLoad</key><true/>\n'
    printf '  <key>KeepAlive</key><true/>\n'
    printf '  <key>StandardOutPath</key><string>%s</string>\n' "$LOG_FILE"
    printf '  <key>StandardErrorPath</key><string>%s</string>\n' "$LOG_FILE"
    printf '</dict>\n</plist>\n'
  } > "$PLIST_PATH"
  if command -v plutil >/dev/null 2>&1; then
    plutil -lint "$PLIST_PATH" >/dev/null || die "plist 格式校验失败：$PLIST_PATH"
  fi
  launchctl bootout "gui/$UID/$LABEL" >/dev/null 2>&1 || true
  launchctl bootstrap "gui/$UID" "$PLIST_PATH" || die "launchctl bootstrap 失败"
  launchctl enable "gui/$UID/$LABEL" >/dev/null 2>&1 || true
}

write_linux_unit() {
  if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    say "注册 systemd --user 单元：$UNIT_PATH"
    if [ "$DRY_RUN" = "1" ]; then
      printf '[dry-run] 写入 %s（%s --serve，端口 %s）\n' "$UNIT_PATH" "$VENV_PY" "$PORT"
      return 0
    fi
    mkdir -p "$UNIT_DIR"
    {
      printf '[Unit]\nDescription=PopoPX Bot Studio\nAfter=network.target\n\n'
      printf '[Service]\nWorkingDirectory=%s\n' "$REPO_DIR/studio"
      printf 'Environment=PYTHONUNBUFFERED=1\n'
      printf 'Environment=STUDIO_HOST=%s\n' "$HOST"
      printf 'Environment=STUDIO_PORT=%s\n' "$PORT"
      printf 'Environment=POPOPX_STUDIO_DATA_DIR=%s\n' "$DATA_DIR"
      if [ "$LAN" = "1" ]; then printf 'Environment=STUDIO_ALLOW_LAN=1\n'; fi
      printf 'ExecStart=%s -m app.main --serve\n' "$VENV_PY"
      printf 'Restart=on-failure\n\n[Install]\nWantedBy=default.target\n'
    } > "$UNIT_PATH"
    systemctl --user daemon-reload
    systemctl --user enable --now "$LABEL" || die "systemctl --user enable 失败"
  else
    say "未检测到 systemd --user，降级为 nohup 后台进程（重启后需重新运行本脚本）"
    if [ "$DRY_RUN" = "1" ]; then
      printf '[dry-run] nohup %s -m app.main --serve（pid 写 %s）\n' "$VENV_PY" "$PID_FILE"
      return 0
    fi
    if [ "$LAN" = "1" ]; then
      (
        cd "$REPO_DIR/studio"
        STUDIO_HOST="$HOST" STUDIO_PORT="$PORT" POPOPX_STUDIO_DATA_DIR="$DATA_DIR" \
          STUDIO_ALLOW_LAN=1 PYTHONUNBUFFERED=1 \
          nohup "$VENV_PY" -m app.main --serve >>"$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
      )
    else
      (
        cd "$REPO_DIR/studio"
        STUDIO_HOST="$HOST" STUDIO_PORT="$PORT" POPOPX_STUDIO_DATA_DIR="$DATA_DIR" \
          PYTHONUNBUFFERED=1 \
          nohup "$VENV_PY" -m app.main --serve >>"$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
      )
    fi
  fi
}

if [ "$NO_START" = "1" ]; then
  say "--no-start：跳过守护进程注册；启动命令："
  printf '  cd %q && STUDIO_HOST=%s STUDIO_PORT=%s POPOPX_STUDIO_DATA_DIR=%q %q -m app.main --serve\n' \
    "$REPO_DIR/studio" "$HOST" "$PORT" "$DATA_DIR" "$VENV_PY"
  exit 0
fi

case "$PLATFORM" in
  Darwin) write_macos_agent ;;
  Linux) write_linux_unit ;;
  *) die "不支持的平台：$PLATFORM" ;;
esac

PROBE_HOST="$HOST"
if [ "$PROBE_HOST" = "0.0.0.0" ]; then PROBE_HOST="127.0.0.1"; fi
if [ "$DRY_RUN" = "1" ]; then
  say "[dry-run] 不启动、不轮询；真实运行后初始化链接为 http://${PROBE_HOST}:${PORT}/setup"
  exit 0
fi
say "等待健康检查：http://${PROBE_HOST}:${PORT}/healthz"
healthy=0
for _ in $(seq 1 40); do
  if curl -fsS --max-time 2 "http://$PROBE_HOST:$PORT/healthz" >/dev/null 2>&1; then
    healthy=1
    break
  fi
  sleep 0.5
done
if [ "$healthy" != "1" ]; then
  warn "健康检查未通过；日志尾部："
  tail -n 20 "$LOG_FILE" 2>/dev/null || true
  die "服务未在 20 秒内就绪。"
fi

printf '\n'
say "部署完成。"
printf '  控制台：      http://%s:%s/\n' "$PROBE_HOST" "$PORT"
printf '  初始化向导：  http://%s:%s/setup    ← ← 打开这里完成初始化（完成后永久锁定）\n' "$PROBE_HOST" "$PORT"
printf '  数据目录：    %s（管理员凭证 admin.token 权限 0600）\n' "$DATA_DIR"
printf '  日志：        %s\n' "$LOG_FILE"
if grep -q "首次启动：管理员令牌" "$LOG_FILE" 2>/dev/null; then
  printf '  首启令牌：    已打印在上面的日志里（仅一次；也可从 %s/admin.token 读取）\n' "$DATA_DIR"
fi
printf '  卸载：        %s --uninstall（保留数据目录）\n' "$(basename "$0")"
printf '  重新初始化：  完成向导后如需重置，人工删除 %s/setup.state.json 并重启\n' "$DATA_DIR"
