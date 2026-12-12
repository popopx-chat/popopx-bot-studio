#!/usr/bin/env bash
# 构建纯净离线自托管发行包。
#
# 只收集 git 跟踪的文件：未跟踪文件（含本地 .env、prompt.md）、.git/、Python
# 缓存、密钥与运行态目录一律不进入归档。产物为 dist/ 下的
#   popopx-bot-studio-<VERSION>.tar.gz
#   BUILD-MANIFEST.json   （版本 / commit / dirty / 文件数 / 字节数）
#   SHA256SUMS.txt        （归档与清单的 SHA-256，恰好两条）
#   release-manifest.json （签名在线更新的策略清单；流水线另行生成 .sig）
# 脚本内置校验：归档必须含 VERSION/README/LICENSE，且不得含缓存/密钥/未跟踪残留；
# 传入 --builtin-pubkey 时把归档内的 studio/updater/builtin_key.py 改写为该公钥。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/dist"
BUILTIN_PUBKEY=""
SECURITY_RELEASE="0"
TESTS="not-recorded"

usage() {
  printf '用法：%s [--out DIR] [--builtin-pubkey KEY] [--security 0|1] [--tests STRING]\n' "$(basename "$0")"
  printf '  --out DIR            产物目录，默认 <repo>/dist\n'
  printf '  --builtin-pubkey KEY Ed25519 公钥（base64url 32 字节）；写入归档内置信任锚\n'
  printf '  --security 0|1       是否安全发行（决定 security_only 策略是否自动应用）\n'
  printf '  --tests STRING       release-manifest 里的自检记录，如 49/14431\n'
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --out)
      [ "$#" -ge 2 ] || { echo "--out 需要一个目录" >&2; exit 2; }
      OUT="$2"; shift 2 ;;
    --builtin-pubkey)
      [ "$#" -ge 2 ] || { echo "--builtin-pubkey 需要一个公钥" >&2; exit 2; }
      BUILTIN_PUBKEY="$2"; shift 2 ;;
    --security)
      [ "$#" -ge 2 ] || { echo "--security 需要 0 或 1" >&2; exit 2; }
      SECURITY_RELEASE="$2"; shift 2 ;;
    --tests)
      [ "$#" -ge 2 ] || { echo "--tests 需要一个字符串" >&2; exit 2; }
      TESTS="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$SECURITY_RELEASE" in
  0|1) ;;
  *) echo "--security 只接受 0 或 1：'$SECURITY_RELEASE'" >&2; exit 2 ;;
esac

python3 - "$TESTS" <<'PY'
import sys
value = sys.argv[1]
if not value or len(value) > 64 or any(ord(char) < 33 or ord(char) > 126 for char in value):
    sys.exit("--tests 必须是 1–64 个可见 ASCII 字符")
PY

VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION" 2>/dev/null || true)"
if ! printf '%s' "$VERSION" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.-]+)?$'; then
  echo "VERSION 缺失或不是合法语义版本：'${VERSION}'" >&2
  exit 1
fi

if ! git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "发行包必须从 git 工作区构建（否则无法排除未跟踪文件）" >&2
  exit 1
fi

NAME="popopx-bot-studio-$VERSION"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/popopx-release.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
STAGE="$TMP/$NAME"
mkdir -p "$STAGE" "$OUT"

LIST="$TMP/files.z"
git -C "$ROOT" ls-files -z -- \
  ':(exclude,glob)**/__pycache__/**' \
  ':(exclude,glob)**/*.py[co]' \
  ':(exclude,glob)**/.pytest_cache/**' \
  ':(exclude,glob)**/.mypy_cache/**' \
  ':(exclude,glob)**/.ruff_cache/**' \
  ':(exclude,glob)**/.venv/**' \
  ':(exclude,glob)**/node_modules/**' \
  ':(exclude,glob)**/.env' \
  ':(exclude,glob)**/.env.local' \
  ':(exclude,glob)**/.env.*.local' \
  ':(exclude,glob)**/*.key' \
  ':(exclude,glob)**/*.pem' \
  ':(exclude,glob)**/*.p12' \
  ':(exclude,glob)**/*.pfx' \
  ':(exclude,glob)**/*.db' \
  ':(exclude,glob)**/*.db-wal' \
  ':(exclude,glob)**/*.db-shm' \
  ':(exclude,glob)**/.DS_Store' \
  ':(exclude)var/**' \
  ':(exclude)dist/**' \
  > "$LIST"

if [ ! -s "$LIST" ]; then
  echo "git ls-files 没有返回任何文件" >&2
  exit 1
fi

tar -C "$ROOT" --null -T "$LIST" -cf - | tar -C "$STAGE" -xf -

if [ -n "$BUILTIN_PUBKEY" ]; then
  python3 - "$STAGE/studio/updater/builtin_key.py" "$BUILTIN_PUBKEY" <<'PY'
import base64
import re
import sys

path, key = sys.argv[1], sys.argv[2].strip()
if not re.fullmatch(r"[A-Za-z0-9_-]{43}", key):
    sys.exit("--builtin-pubkey 必须是 43 字符无填充 base64url")
if len(base64.urlsafe_b64decode(key + "=")) != 32:
    sys.exit("--builtin-pubkey 解码后必须是 32 字节 Ed25519 公钥")
source = open(path, encoding="utf-8").read()
patched, count = re.subn(
    r"BUILTIN_UPDATE_PUBKEYS[^=\n]*=\s*\([^)]*\)",
    f'BUILTIN_UPDATE_PUBKEYS = ("{key}",)',
    source,
    count=1,
)
if count != 1:
    sys.exit("未能在 builtin_key.py 中定位公钥元组")
open(path, "w", encoding="utf-8").write(patched)
PY
  if ! grep -Fq "\"$BUILTIN_PUBKEY\"" "$STAGE/studio/updater/builtin_key.py"; then
    echo "内置公钥改写后校验失败" >&2
    exit 1
  fi
fi

COMMIT="$(git -C "$ROOT" rev-parse HEAD)"
DESCRIBE="$(git -C "$ROOT" describe --tags --always 2>/dev/null || printf 'v%s' "$VERSION")"
BRANCH="$(git -C "$ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
if [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]; then
  DIRTY=true
else
  DIRTY=false
fi

read -r FILE_COUNT TOTAL_BYTES <<EOF
$(python3 - "$STAGE" <<'PY'
import os
import sys

root = sys.argv[1]
count = size = 0
for dirpath, _dirnames, filenames in os.walk(root):
    for name in filenames:
        if name == "BUILD-MANIFEST.json":
            continue
        count += 1
        size += os.path.getsize(os.path.join(dirpath, name))
print(count, size)
PY
)
EOF

CREATED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
python3 - "$STAGE/BUILD-MANIFEST.json" "$NAME" "$VERSION" "$COMMIT" "$DESCRIBE" \
  "$BRANCH" "$DIRTY" "$FILE_COUNT" "$TOTAL_BYTES" "$CREATED_AT" <<'PY'
import json
import sys

(out, name, version, commit, describe, branch, dirty, count, size, created) = sys.argv[1:11]
payload = {
    "schema": "popopx.release.manifest.v1",
    "name": name,
    "version": version,
    "commit": commit,
    "describe": describe,
    "branch": branch,
    "dirty": dirty == "true",
    "created_at": created,
    "file_count": int(count),
    "total_bytes": int(size),
    "excludes": [
        ".git/", "__pycache__/", "*.pyc", "*.pyo", ".pytest_cache/", ".mypy_cache/",
        ".ruff_cache/", ".venv/", "node_modules/", ".env", ".env.local", "*.key",
        "*.pem", "*.p12", "*.pfx", "*.db", "*.db-wal", "*.db-shm", "var/", "dist/",
        "untracked files",
    ],
}
with open(out, "w", encoding="utf-8") as handle:
    handle.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
PY

ARCHIVE="$OUT/$NAME.tar.gz"
( cd "$TMP" && COPYFILE_DISABLE=1 tar -czf "$ARCHIVE" "$NAME" )
cp "$STAGE/BUILD-MANIFEST.json" "$OUT/BUILD-MANIFEST.json"

if command -v sha256sum >/dev/null 2>&1; then
  HASH=(sha256sum)
else
  HASH=(shasum -a 256)
fi
( cd "$OUT" && "${HASH[@]}" "$NAME.tar.gz" BUILD-MANIFEST.json > SHA256SUMS.txt )

python3 - "$OUT/release-manifest.json" "$VERSION" "$COMMIT" "$CREATED_AT" "$TESTS" \
  "$NAME.tar.gz" "$OUT/$NAME.tar.gz" "$SECURITY_RELEASE" <<'PY'
import hashlib
import json
import sys

(out, version, commit, generated, tests, tarball, archive_path, security) = sys.argv[1:9]
digest = hashlib.sha256(open(archive_path, "rb").read()).hexdigest()
payload = {
    "schema": "popopx.studio.release-manifest.v1",
    "schema_version": 1,
    "name": "popopx-bot-studio",
    "version": version,
    "commit": commit,
    "generated": generated,
    "tests": tests,
    "tarball": tarball,
    "tarball_sha256": digest,
    "security": security == "1",
    "channel": "stable",
    "min_version": "",
}
with open(out, "w", encoding="utf-8") as handle:
    handle.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
PY

LISTING="$TMP/listing.txt"
tar -tzf "$ARCHIVE" > "$LISTING"
for required in VERSION LICENSE README.md README.zh-CN.md BUILD-MANIFEST.json \
                studio/app/main.py studio/app/capability_scope.py scripts/build-release.sh; do
  if ! grep -Fqx "$NAME/$required" "$LISTING"; then
    echo "归档缺少必需文件：$required" >&2
    exit 1
  fi
done

FORBIDDEN="(^|/)__pycache__/|\\.py[co]\$|(^|/)\\.env\$|\\.(key|pem|p12|pfx)\$|^$NAME/(\\.git|var|dist|node_modules)/|(^|/)prompt\\.md\$"
if grep -Eq "$FORBIDDEN" "$LISTING"; then
  echo "归档包含禁止条目：" >&2
  grep -E "$FORBIDDEN" "$LISTING" >&2
  exit 1
fi

ARCHIVED_VERSION="$(tar -xOzf "$ARCHIVE" "$NAME/VERSION" | tr -d '[:space:]')"
if [ "$ARCHIVED_VERSION" != "$VERSION" ]; then
  echo "归档内 VERSION（$ARCHIVED_VERSION）与根 VERSION（$VERSION）不一致" >&2
  exit 1
fi

echo "发行包：$ARCHIVE"
echo "构建清单：$OUT/BUILD-MANIFEST.json"
echo "校验文件：$OUT/SHA256SUMS.txt"
echo "更新清单：$OUT/release-manifest.json"
cat "$OUT/SHA256SUMS.txt"
