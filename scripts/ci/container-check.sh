#!/usr/bin/env bash
# 容器真实行为检查：构建产物已在本地 docker 中，逐项断言运行边界。
# 只在有 Docker 的宿主（CI runner）执行；本机无 Docker 时属于 BLOCKED。
#
# 用法：scripts/ci/container-check.sh [IMAGE]
# 断言：非 Root UID、只发布宿主回环、健康检查、未授权 401、重启后数据保留、
#       无 popopx-cli 二进制、数据目录属主、镜像内置 HEALTHCHECK。
set -euo pipefail

IMAGE="${1:-popopx-bot-studio:ci}"
NAME="studio-ci-$$"
TOKEN="ci-token-$(date +%s)-$$"
PORT=""

checks=0
failures=0
expect() {
  local label="$1" want="$2" got="$3"
  checks=$((checks + 1))
  if [ "$want" != "$got" ]; then
    failures=$((failures + 1))
    printf 'FAIL %s：want=%s got=%s\n' "$label" "$want" "$got" >&2
  else
    printf 'ok %s\n' "$label"
  fi
}

cleanup() {
  docker rm -f "$NAME" >/dev/null 2>&1 || true
}
trap cleanup EXIT

command -v docker >/dev/null 2>&1 || { echo "缺少 docker，容器检查无法执行（BLOCKED）" >&2; exit 3; }

wait_http() {
  local path="$1" deadline=$((SECONDS + 120))
  while [ "$SECONDS" -lt "$deadline" ]; do
    code="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}${path}" || true)"
    if [ "$code" = "200" ]; then return 0; fi
    # 503 说明进程已起但依赖未就绪；其余状态继续等。
    sleep 2
  done
  return 1
}

expect "镜像默认用户为非 Root popopx" "popopx" "$(docker image inspect -f '{{.Config.User}}' "$IMAGE")"
health="$(docker image inspect -f '{{json .Config.Healthcheck}}' "$IMAGE")"
expect "镜像内置 HEALTHCHECK" "true" "$([ "$health" != "null" ] && echo true || echo false)"

# 镜像默认 STUDIO_HOST=0.0.0.0（容器 netns 内），而应用在非回环地址上要求
# 显式 STUDIO_ALLOW_LAN=1 才启动；compose 已设置，裸 docker run 必须同样设置。
docker run -d --name "$NAME" \
  -e STUDIO_ADMIN_TOKEN="$TOKEN" \
  -e STUDIO_ALLOW_LAN=1 \
  -p "127.0.0.1::8090" \
  "$IMAGE" >/dev/null
PORT="$(docker port "$NAME" 8090/tcp | head -1 | awk -F: '{print $NF}')"
expect "容器端口已映射" "true" "$([ -n "$PORT" ] && echo true || echo false)"

expect "容器内进程 UID=10001" "10001" "$(docker exec "$NAME" id -u)"
expect "容器内不含 popopx-cli" "absent" \
  "$(docker exec "$NAME" sh -c 'test -e /usr/local/bin/popopx-cli && echo present || echo absent')"
expect "数据目录属主为 popopx" "10001" \
  "$(docker exec "$NAME" stat -c '%u' /var/lib/popopx-studio)"

if wait_http /healthz; then
  expect "健康检查 /healthz" "200" "200"
else
  expect "健康检查 /healthz" "200" "timeout"
  # 启动失败必须在 CI 日志里直接可见，否则只剩 curl 超时无从归因。
  echo "--- docker logs（最近 80 行）---" >&2
  docker logs --tail 80 "$NAME" >&2 2>&1 || true
fi
expect "/ready 就绪" "200" "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}/ready")"
expect "未授权访问返回 401" "401" \
  "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}/api/admin/overview")"
expect "宿主侧只监听 127.0.0.1" "1" \
  "$(ss -ltn "sport = :${PORT}" | grep -c "127\.0\.0\.1:${PORT}")"
expect "宿主侧没有 0.0.0.0 监听" "0" \
  "$(ss -ltn "sport = :${PORT}" | grep -c "0\.0\.0\.0:${PORT}")"

made="$(curl -s -o /dev/null -w '%{http_code}' -X POST \
  -H "Authorization: Bearer ${TOKEN}" -H 'Content-Type: application/json' \
  --data '{"name":"container-drill","start":false}' \
  "http://127.0.0.1:${PORT}/api/admin/bots")"
expect "创建 Bot 成功" "200" "$made"

docker restart "$NAME" >/dev/null
# 随机宿主端口（`-p 127.0.0.1::8090`）在部分 Docker 版本上重启会重新分配，
# 必须重新读取映射；继续用旧端口只会得到连接拒绝。
PORT="$(docker port "$NAME" 8090/tcp | head -1 | awk -F: '{print $NF}')"
expect "重启后端口映射仍存在" "true" "$([ -n "$PORT" ] && echo true || echo false)"
if wait_http /healthz; then :; else
  echo "--- 重启后健康检查失败，容器诊断 ---" >&2
  docker ps -a --filter "name=^${NAME}$" >&2 || true
  docker inspect -f '{{json .State}}' "$NAME" >&2 || true
  docker logs --tail 80 "$NAME" >&2 2>&1 || true
fi
count="$(curl -s -H "Authorization: Bearer ${TOKEN}" \
  "http://127.0.0.1:${PORT}/api/admin/bots" \
  | python3 -c 'import json,sys; print(len(json.load(sys.stdin).get("bots", [])))')"
expect "重启后 Bot 数据仍在" "1" "$count"

if [ "$failures" -gt 0 ]; then
  echo "容器检查失败：$failures/$checks" >&2
  exit 1
fi
echo "容器检查通过：$checks 条断言"
