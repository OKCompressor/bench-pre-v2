#!/usr/bin/env bash
set -euo pipefail

DATASET=enwik8
OUT=out_v2/enwik8
CORPUS=$OUT/sp_bytes/train.txt
CSV=$OUT/sp_bpe_bytesafe_results.csv

# header (write once)
if [ ! -f "$CSV" ]; then
  echo "vocab,train_s,encode_s,decode_s,gzip9_bytes,lossless" > "$CSV"
fi

for V in 8192 16384 32768 65536; do
  echo "== SP BPE bytesafe vocab=$V =="

  DIR=$OUT/sp_bpe_bytesafe_$V
  MODEL=$DIR/sp.model
  IDS=$DIR/output.ids
  RECON=$DIR/recon_mapped.txt

  rm -rf "$DIR"
  mkdir -p "$DIR"

  # ---- train ----
  t0=$(date +%s.%N)
  python scripts/sp_bpe_bytesafe_run.py --dataset "$DATASET" --vocab "$V"
  t1=$(date +%s.%N)
  train_s=$(python - <<EOF
print(round($t1 - $t0, 3))
EOF
)

  # ---- encode ----
  t0=$(date +%s.%N)
  spm_encode --model="$MODEL" --output_format=id < "$CORPUS" > "$IDS"
  t1=$(date +%s.%N)
  encode_s=$(python - <<EOF
print(round($t1 - $t0, 3))
EOF
)

  # ---- decode ----
  t0=$(date +%s.%N)
  spm_decode --model="$MODEL" --input_format=id < "$IDS" > "$RECON"
  t1=$(date +%s.%N)
  decode_s=$(python - <<EOF
print(round($t1 - $t0, 3))
EOF
)

  # ---- verify ----
  if python scripts/sp_unmap_verify.py --mapped "$RECON" --orig data/enwik8 >/dev/null; then
    lossless=1
  else
    lossless=0
  fi

  # ---- gzip size ----
  gzip9_bytes=$(cat "$MODEL" "$IDS" | gzip -c -9 | wc -c)

  echo "$V,$train_s,$encode_s,$decode_s,$gzip9_bytes,$lossless" >> "$CSV"
done

echo "DONE → $CSV"
