#!/usr/bin/env bash
#
# quickstart.sh — POPOPX Bot Studio 30 秒开箱即用启动器（macOS / Linux 通用）
#
# 零配置：不需要 .env，也不需要预先准备任何令牌。首次启动时服务自己会：
#   1. 在数据目录（默认 ~/.popopx-studio，可用 POPOPX_STUDIO_DATA_DIR 覆盖）
#      生成 0600 的高熵密钥：AES-GCM 字段主密钥、ECO 封装根密钥、管理员令牌；
#   2. 建库并把 SQLite 账本迁移到最新 schema；
#   3. 在终端打印控制台地址，以及只打印一次的管理员令牌（之后从数据目录的
#      admin.token 读取，权限 0600）。
# 打开控制台后即可用 3 步向导（名称与人设 → 行业模板 → 生成 Bot）创建首个
# 智能体，并通过内置 Live Playground 直接对话、体验审批闭环。
#
# 做的事（全部幂等、非交互）：
#   1. 定位 Python 3.11+（$POPOPX_PYTHON > python3.12 > python3.11 > python3）；
#   2. 缺 .venv 就建（venv 根 = 仓库根，已在 .gitignore 里）；
#   3. 只有当 fastapi/uvicorn/pydantic/websockets/httpx/qrcode/cryptography 有缺时
#      才执行 pip install -r studio/requirements.txt；
#   4. cd studio && exec .venv/bin/python -m app.main --serve …（默认只绑
#      127.0.0.1:8090）。
#
# 用法：
#   ./scripts/quickstart.sh                 # 起服务（零配置）
#   ./scripts/quickstart.sh --port 8091     # 追加 app/main.py 的真实旗标
#   ./scripts/quickstart.sh --self-test     # 跑全量自检门禁
#   ./scripts/quickstart.sh --data-dir /srv/popopx   # 覆盖数据目录
#
# 容器方式等价于零配置：docker compose up -d 后从 docker compose logs 读取
# 一次性管理员令牌（容器内数据目录 /var/lib/popopx-studio 由命名卷持久化）。

# CDPATH= 是刻意的（防止 CDPATH 劫持 cd）；shellcheck 的 SC1007 在此为误报
# shellcheck disable=SC1007
set -euo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
REPO_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd -P)
STUDIO_DIR="$REPO_DIR/studio"
VENV_DIR="$REPO_DIR/.venv"
DEPS="fastapi uvicorn pydantic websockets httpx qrcode cryptography"

have() { command -v "$1" >/dev/null 2>&1; }
log() { printf '[quickstart] %s\n' "$*"; }
die() { printf '[quickstart] error: %s\n' "$1" >&2; exit "${2:-1}"; }

usage() {
  cat <<'USAGE'
用法：./scripts/quickstart.sh [app.main 旗标…]

零配置启动 POPOPX Bot Studio：自动准备 Python venv 与依赖，然后拉起服务。
密钥与一次性管理员令牌由服务在数据目录自动生成（0600），控制台地址与令牌
会打印在终端。

常用旗标（与 python3 -m app.main 完全一致）：
  --port N           监听端口（默认 8090）
  --host ADDR        监听地址（默认 127.0.0.1）
  --data-dir PATH    数据目录（默认 ~/.popopx-studio）
  --self-test        全量自检门禁（可配 --group NAME）
  --check            只校验配置/依赖/权限，不监听
  --version          打印版本

环境变量：
  POPOPX_PYTHON=…    指定建 venv 用的基座解释器（需 3.11+）
  POPOPX_STUDIO_DATA_DIR=…  同 --data-dir
  PIP_INDEX_URL=…    离线/内网环境的 pip 源

示例：
  ./scripts/quickstart.sh
  ./scripts/quickstart.sh --port 8091
  ./scripts/quickstart.sh --self-test
USAGE
}

version_ok() {
  "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1
}

find_base_python() {
  local c
  if [ -n "${POPOPX_PYTHON:-}" ]; then
    { have "$POPOPX_PYTHON" || [ -x "$POPOPX_PYTHON" ]; } || die "POPOPX_PYTHON 不可执行：$POPOPX_PYTHON" 1
    printf '%s\n' "$POPOPX_PYTHON"
    return 0
  fi
  for c in python3.12 python3.11 python3; do
    if have "$c" && version_ok "$c"; then
      printf '%s\n' "$c"
      return 0
    fi
  done
  die "未找到 Python 3.11+。macOS：brew install python@3.11；Ubuntu：apt install python3.11 python3.11-venv" 1
}

ensure_venv() {
  if [ -x "$VENV_DIR/bin/python" ]; then
    VENV_PY="$VENV_DIR/bin/python"
    return 0
  fi
  local base
  base="$(find_base_python)"
  log "创建虚拟环境 ${VENV_DIR}（基座 ${base}）"
  "$base" -m venv "$VENV_DIR" || die "venv 创建失败；Debian/Ubuntu 需先 apt install python3-venv" 1
  VENV_PY="$VENV_DIR/bin/python"
}

deps_missing() {
  local m out=()
  for m in $DEPS; do
    "$VENV_PY" -c "import $m" >/dev/null 2>&1 || out+=("$m")
  done
  [ "${#out[@]}" -eq 0 ] || printf '%s\n' "${out[*]}"
}

ensure_deps() {
  local missing
  missing="$(deps_missing || true)"
  [ -n "$missing" ] || return 0
  log "安装依赖（缺失：${missing}）"
  "$VENV_PY" -m pip install --quiet --disable-pip-version-check \
    -r "$STUDIO_DIR/requirements.txt" ||
    die "pip 安装失败。离线机器可设置 PIP_INDEX_URL 指向内网源后重试" 1
  missing="$(deps_missing || true)"
  [ -z "$missing" ] || die "安装后仍缺依赖：${missing}" 1
}

main() {
  local a action="serve"
  for a in "$@"; do
    if [ "$a" = "-h" ] || [ "$a" = "--help" ]; then
      usage
      exit 0
    fi
  done
  [ -d "$STUDIO_DIR" ] || die "找不到 ${STUDIO_DIR}（仓库布局不完整）" 1
  [ -f "$STUDIO_DIR/requirements.txt" ] || die "缺少 $STUDIO_DIR/requirements.txt" 1

  for a in "$@"; do
    case "$a" in
      --self-test | --check | --version | --backup | --restore | --update-check | --update-apply)
        action="other" ;;
    esac
  done

  ensure_venv
  ensure_deps

  if [ "$action" = "serve" ]; then
    log "启动 Studio（零配置：密钥与管理员令牌写入数据目录，令牌仅首次打印）"
    set -- --serve "$@"
  fi
  cd "$STUDIO_DIR"
  exec "$VENV_PY" -m app.main "$@"
}

main "$@"
