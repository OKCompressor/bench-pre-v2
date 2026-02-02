#!/usr/bin/env bash
# sizes_gzip.sh — compute raw and gzip sizes for chunked artifacts
set -euo pipefail

OUTPUT_DIR="./redumb_output"
DICT_DIR="${OUTPUT_DIR}/dicts"
SDICT_DIR="${OUTPUT_DIR}/sdicts"
ENCODED_DIR="${OUTPUT_DIR}/encodings"

need_dir () { [[ -d "$1" ]] || { echo "❌ Missing dir: $1"; exit 1; }; }

need_dir "${DICT_DIR}"
need_dir "${SDICT_DIR}"
need_dir "${ENCODED_DIR}"

echo "📦 Raw sizes (bytes)"
dict_raw=$(find "${DICT_DIR}" -type f -print0 | xargs -0 cat | wc -c)
sdict_raw=$(find "${SDICT_DIR}" -type f -print0 | xargs -0 cat | wc -c)
enc_raw=$(find "${ENCODED_DIR}" -type f -print0 | xargs -0 cat | wc -c)

echo "dict_raw_bytes=${dict_raw}"
echo "sdict_raw_bytes=${sdict_raw}"
echo "enc_raw_bytes=${enc_raw}"
echo "bundle_raw_bytes=$((dict_raw + sdict_raw + enc_raw))"

echo ""
echo "🗜️ Gzip standard level (6) sizes (bytes)"
dict_gz6=$(find "${DICT_DIR}" -type f -print0 | xargs -0 cat | gzip -c | wc -c)
sdict_gz6=$(find "${SDICT_DIR}" -type f -print0 | xargs -0 cat | gzip -c | wc -c)
enc_gz6=$(find "${ENCODED_DIR}" -type f -print0 | xargs -0 cat | gzip -c | wc -c)

echo "dict_gz6_bytes=${dict_gz6}"
echo "sdict_gz6_bytes=${sdict_gz6}"
echo "enc_gz6_bytes=${enc_gz6}"
echo "bundle_gz6_bytes=$((dict_gz6 + sdict_gz6 + enc_gz6))"

echo ""
echo "🗜️ Gzip level 9 sizes (bytes) [optional]"
dict_gz9=$(find "${DICT_DIR}" -type f -print0 | xargs -0 cat | gzip -c -9 | wc -c)
sdict_gz9=$(find "${SDICT_DIR}" -type f -print0 | xargs -0 cat | gzip -c -9 | wc -c)
enc_gz9=$(find "${ENCODED_DIR}" -type f -print0 | xargs -0 cat | gzip -c -9 | wc -c)

echo "dict_gz9_bytes=${dict_gz9}"
echo "sdict_gz9_bytes=${sdict_gz9}"
echo "enc_gz9_bytes=${enc_gz9}"
echo "bundle_gz9_bytes=$((dict_gz9 + sdict_gz9 + enc_gz9))"
