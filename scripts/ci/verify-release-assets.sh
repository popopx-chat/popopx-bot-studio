#!/usr/bin/env bash
# 发行不可变性校验：把「已存在的 Release 资产」与「本次构建产物」逐字节比对。
#
# 只做本地比较，不联网。退出码：
#   0  完全一致（重复执行 = 幂等成功）
#   1  用法/内部错误
#   2  存在差异（必须失败，绝不允许 clobber 或改写已有 Release）
#
# 用法：
#   scripts/ci/verify-release-assets.sh \
#     --existing DIR        # gh release download 下载的现有资产
#     --new DIR             # scripts/build-release.sh 的 dist 产物
#     --existing-notes FILE # 现有 Release 正文（gh release view --json body -q .body）
#     --notes FILE          # 本次从 CHANGELOG 切出的发行说明
set -euo pipefail

usage() {
  printf '用法：%s --existing DIR --new DIR [--existing-notes FILE --notes FILE]\n' "$(basename "$0")" >&2
}

EXISTING_DIR=""
NEW_DIR=""
EXISTING_NOTES=""
NEW_NOTES=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --existing) [ "$#" -ge 2 ] || { usage; exit 1; }; EXISTING_DIR="$2"; shift 2 ;;
    --new) [ "$#" -ge 2 ] || { usage; exit 1; }; NEW_DIR="$2"; shift 2 ;;
    --existing-notes) [ "$#" -ge 2 ] || { usage; exit 1; }; EXISTING_NOTES="$2"; shift 2 ;;
    --notes) [ "$#" -ge 2 ] || { usage; exit 1; }; NEW_NOTES="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) printf '未知参数：%s\n' "$1" >&2; usage; exit 1 ;;
  esac
done

[ -n "$EXISTING_DIR" ] && [ -n "$NEW_DIR" ] || { usage; exit 1; }
[ -d "$EXISTING_DIR" ] || { printf '现有资产目录不存在：%s\n' "$EXISTING_DIR" >&2; exit 1; }
[ -d "$NEW_DIR" ] || { printf '新产物目录不存在：%s\n' "$NEW_DIR" >&2; exit 1; }

if command -v sha256sum >/dev/null 2>&1; then
  HASH=(sha256sum)
else
  HASH=(shasum -a 256)
fi

hash_file() { "${HASH[@]}" "$1" | awk '{print $1}'; }

differences=()
add_diff() { differences+=("$1"); }

# 产物集合按名字固定：一个归档 + 校验文件 + 构建清单 + 更新清单 + 四份 detached 签名。
NEW_ARCHIVES=()
for path in "$NEW_DIR"/popopx-bot-studio-*.tar.gz; do
  [ -e "$path" ] || continue
  NEW_ARCHIVES+=("$(basename "$path")")
done
if [ "${#NEW_ARCHIVES[@]}" -ne 1 ]; then
  printf '新产物目录必须恰好包含一个 popopx-bot-studio-*.tar.gz（实际 %d 个）\n' \
    "${#NEW_ARCHIVES[@]}" >&2
  exit 1
fi
EXPECTED=("${NEW_ARCHIVES[0]}" "SHA256SUMS.txt" "BUILD-MANIFEST.json" \
  "release-manifest.json" "SHA256SUMS.txt.sig" "${NEW_ARCHIVES[0]}.sig" \
  "release-manifest.json.sig")

# 现有资产的集合必须与新构建完全一致：多一个少一个都算差异。
shopt -s nullglob dotglob
for path in "$EXISTING_DIR"/*; do
  name="$(basename "$path")"
  [ -f "$path" ] || continue
  found=false
  for want in "${EXPECTED[@]}"; do
    if [ "$name" = "$want" ]; then found=true; break; fi
  done
  if [ "$found" = "false" ]; then
    add_diff "现有 Release 含预期之外的资产：$name"
  fi
done
shopt -u nullglob dotglob

for name in "${EXPECTED[@]}"; do
  if [ ! -f "$NEW_DIR/$name" ]; then
    add_diff "新产物缺少：$name"
    continue
  fi
  if [ ! -f "$EXISTING_DIR/$name" ]; then
    add_diff "现有 Release 缺少资产：$name"
    continue
  fi
  new_hash="$(hash_file "$NEW_DIR/$name")"
  old_hash="$(hash_file "$EXISTING_DIR/$name")"
  if [ "$new_hash" != "$old_hash" ]; then
    add_diff "资产内容不同：${name}（现有 ${old_hash}，本次 ${new_hash}）"
  fi
done

# Release 正文：忽略行尾空白与末尾空行后必须逐字一致。
normalize_notes() {
  sed -e 's/[[:space:]]*$//' "$1" | awk 'BEGIN{blank=0} /./{while (blank>0) {print ""; blank--} print; next} {blank++}'
}

if [ -n "$EXISTING_NOTES" ] || [ -n "$NEW_NOTES" ]; then
  if [ -z "$EXISTING_NOTES" ] || [ -z "$NEW_NOTES" ]; then
    printf '发行说明比对需要同时提供 --existing-notes 与 --notes\n' >&2
    exit 1
  fi
  if [ ! -f "$EXISTING_NOTES" ]; then
    add_diff "现有 Release 正文文件不存在：$EXISTING_NOTES"
  elif [ ! -f "$NEW_NOTES" ]; then
    add_diff "新发行说明文件不存在：$NEW_NOTES"
  else
    tmp_existing="$(mktemp "${TMPDIR:-/tmp}/release-notes-existing.XXXXXX")"
    tmp_new="$(mktemp "${TMPDIR:-/tmp}/release-notes-new.XXXXXX")"
    trap 'rm -f "$tmp_existing" "$tmp_new"' EXIT
    normalize_notes "$EXISTING_NOTES" > "$tmp_existing"
    normalize_notes "$NEW_NOTES" > "$tmp_new"
    if ! diff -q "$tmp_existing" "$tmp_new" >/dev/null; then
      add_diff "Release 正文不同："
      while IFS= read -r line; do
        [ -n "$line" ] && add_diff "  $line"
      done < <(diff -u "$tmp_existing" "$tmp_new" || true)
    fi
  fi
fi

if [ "${#differences[@]}" -gt 0 ]; then
  echo "DIFFERENT：已存在的 Release 与本次构建不一致，禁止改写。" >&2
  for line in "${differences[@]}"; do
    printf '  - %s\n' "$line" >&2
  done
  exit 2
fi

echo "IDENTICAL：Release 资产名称、SHA-256 与发行说明完全一致，按幂等成功处理。"
