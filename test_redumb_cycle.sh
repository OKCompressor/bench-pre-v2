#!/usr/bin/env bash
# test_cycle.sh — chunked encode → chunked restore → diff + timing
set -euo pipefail

DATA_DIR="./data"
OUTPUT_DIR="./redumb_output"
INPUT_FILE="${DATA_DIR}/enwik8"

DICT_DIR="${OUTPUT_DIR}/dicts"       # folder of chunk_###.dict
SDICT_DIR="${OUTPUT_DIR}/sdicts"     # folder of chunk_###.sdict
ENCODED_DIR="${OUTPUT_DIR}/encodings" # folder of chunk_###.enc
RECON_FILE="${OUTPUT_DIR}/reconstructed.txt"

REDUMB_BIN="./redumb"  # adjust if needed (e.g. ./target/release/redumb)

rm -rf "${OUTPUT_DIR}"
mkdir -p "${DICT_DIR}" "${SDICT_DIR}" "${ENCODED_DIR}"

echo "🔍 Input: ${INPUT_FILE}"
[[ -f "${INPUT_FILE}" ]] || { echo "❌ ERROR: input not found"; exit 1; }

echo "🚀 Encode (timed)"
/usr/bin/time -f "encode_sec=%e user=%U sys=%S maxrss_kb=%M" \
  "${REDUMB_BIN}" encode \
    "${INPUT_FILE}" \
    "${DICT_DIR}" \
    "${SDICT_DIR}" \
    "${ENCODED_DIR}"

echo "🔄 Restore (timed)"
/usr/bin/time -f "restore_sec=%e user=%U sys=%S maxrss_kb=%M" \
  "${REDUMB_BIN}" restore \
    "${DICT_DIR}" \
    "${ENCODED_DIR}" \
    "${RECON_FILE}"

echo "🧮 Diff check (lossless)"
if diff -u "${INPUT_FILE}" "${RECON_FILE}" >/dev/null; then
  echo "✅ SUCCESS: reconstructed matches original"
else
  echo "❌ FAILURE: reconstructed differs from original"
  echo "Showing first diff lines:"
  diff -u "${INPUT_FILE}" "${RECON_FILE}" | head -n 50 || true
  exit 1
fi
