#!/usr/bin/env bash
# verify-release-assets.sh 的夹具自测：不联网、不依赖 gh。
# 每个用例构造一对目录（existing / new），断言退出码与关键输出。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SCRIPT="$ROOT/scripts/ci/verify-release-assets.sh"
[ -x "$SCRIPT" ] || { echo "缺少可执行脚本：$SCRIPT" >&2; exit 1; }

if command -v sha256sum >/dev/null 2>&1; then
  HASH=(sha256sum)
else
  HASH=(shasum -a 256)
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/verify-release-test.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

checks=0
failures=0
expect() {
  local label="$1" want="$2" got="$3"
  checks=$((checks + 1))
  if [ "$want" != "$got" ]; then
    failures=$((failures + 1))
    printf 'FAIL %s：want=%s got=%s\n' "$label" "$want" "$got" >&2
  fi
}

# golden fixture：一个归档 + SHA256SUMS.txt + BUILD-MANIFEST.json + release-manifest.json
# + 四份 detached 签名 + notes（与 verify-release-assets.sh 的 EXPECTED 集合同步）
fixture() {
  local dir="$1" tag="$2"
  mkdir -p "$dir"
  printf 'archive-%s' "$tag" > "$dir/popopx-bot-studio-9.9.9.tar.gz"
  printf '{"version":"9.9.9","commit":"deadbeef"}\n' > "$dir/BUILD-MANIFEST.json"
  ( cd "$dir" && "${HASH[@]}" popopx-bot-studio-9.9.9.tar.gz BUILD-MANIFEST.json > SHA256SUMS.txt )
  printf '{"schema":"popopx.studio.release-manifest.v1","version":"9.9.9"}\n' > "$dir/release-manifest.json"
  printf 'sig-%s\n' "$tag" > "$dir/SHA256SUMS.txt.sig"
  printf 'sig-archive-%s\n' "$tag" > "$dir/popopx-bot-studio-9.9.9.tar.gz.sig"
  printf 'sig-manifest-%s\n' "$tag" > "$dir/release-manifest.json.sig"
}

new_case() {
  local name="$1"
  CASE="$WORK/$name"
  mkdir -p "$CASE"
  fixture "$CASE/existing" base
  fixture "$CASE/new" base
  printf '# v9.9.9\n\n- 修复：一个真实条目\n' > "$CASE/existing-notes.md"
  cp "$CASE/existing-notes.md" "$CASE/new-notes.md"
}

run() {
  set +e
  OUTPUT="$("$SCRIPT" --existing "$CASE/existing" --new "$CASE/new" \
    --existing-notes "$CASE/existing-notes.md" --notes "$CASE/new-notes.md" 2>&1)"
  RC=$?
  set -e
}

# 1) 完全一致 → 0 且输出 IDENTICAL
new_case identical
run
expect "一致场景退出码" 0 "$RC"
expect "一致场景输出" 1 "$(printf '%s' "$OUTPUT" | grep -c '^IDENTICAL')"

# 2) 归档字节不同 → 2 且点名归档
new_case archive-differs
printf 'tampered' >> "$CASE/new/popopx-bot-studio-9.9.9.tar.gz"
run
expect "归档差异退出码" 2 "$RC"
expect "归档差异点名" 1 "$(printf '%s' "$OUTPUT" | grep -c 'popopx-bot-studio-9.9.9.tar.gz')"

# 3) 现有 Release 多出资产 → 2
new_case extra-asset
printf 'stray' > "$CASE/existing/extra-notes.txt"
run
expect "多余资产退出码" 2 "$RC"
expect "多余资产点名" 1 "$(printf '%s' "$OUTPUT" | grep -c 'extra-notes.txt')"

# 4) 现有 Release 缺少清单 → 2
new_case missing-manifest
rm "$CASE/existing/BUILD-MANIFEST.json"
run
expect "缺资产退出码" 2 "$RC"
expect "缺资产点名" 1 "$(printf '%s' "$OUTPUT" | grep -c 'BUILD-MANIFEST.json')"

# 5) 发行说明不同 → 2
new_case notes-differ
printf -- '- 另一条不同的说明\n' >> "$CASE/new-notes.md"
run
expect "正文差异退出码" 2 "$RC"
expect "正文差异点名" 1 "$(printf '%s' "$OUTPUT" | grep -c 'Release 正文不同')"

# 6) 只有行尾空白/末尾空行差异 → 0（归一化后一致）
new_case notes-whitespace
printf '\n\n   \n' >> "$CASE/new-notes.md"
sed -e 's/$/  /' "$CASE/existing-notes.md" > "$CASE/existing-notes.md.tmp"
mv "$CASE/existing-notes.md.tmp" "$CASE/existing-notes.md"
run
expect "空白归一化退出码" 0 "$RC"

# 7) 新产物有两个归档 → 1（用法错误，不是差异）
new_case two-archives
printf 'second' > "$CASE/new/popopx-bot-studio-9.9.8.tar.gz"
run
expect "多归档退出码" 1 "$RC"

# 8) 现有 Release 缺少 detached 签名 → 2
new_case missing-signature
rm "$CASE/existing/SHA256SUMS.txt.sig"
run
expect "缺签名退出码" 2 "$RC"
expect "缺签名点名" 1 "$(printf '%s' "$OUTPUT" | grep -c '现有 Release 缺少资产：SHA256SUMS.txt.sig')"

# 9) detached 签名内容不同 → 2
new_case signature-differs
printf 'sig-tampered\n' > "$CASE/new/popopx-bot-studio-9.9.9.tar.gz.sig"
run
expect "签名差异退出码" 2 "$RC"
expect "签名差异点名" 1 "$(printf '%s' "$OUTPUT" | grep -c '资产内容不同：popopx-bot-studio-9.9.9.tar.gz.sig')"

# 10) 现有 Release 缺少更新清单签名 → 2
new_case missing-release-manifest-signature
rm "$CASE/existing/release-manifest.json.sig"
run
expect "缺清单签名退出码" 2 "$RC"
expect "缺清单签名点名" 1 "$(printf '%s' "$OUTPUT" | grep -c '现有 Release 缺少资产：release-manifest.json.sig')"

# 11) 更新清单内容不同 → 2
new_case release-manifest-differs
printf '{"schema":"popopx.studio.release-manifest.v1","version":"9.9.8"}\n' > "$CASE/new/release-manifest.json"
run
expect "清单差异退出码" 2 "$RC"
expect "清单差异点名" 1 "$(printf '%s' "$OUTPUT" | grep -c '资产内容不同：release-manifest.json')"

if [ "$failures" -gt 0 ]; then
  echo "发行资产校验夹具失败：$failures/$checks" >&2
  exit 1
fi
echo "发行资产校验夹具通过：$checks 条断言"
