#!/usr/bin/env bash
set -euo pipefail

DATASET="${1:-enwik8}"                 # enwik6|enwik7|enwik8
VOCABS="${2:-8192 16384 32768 65536}"  # space-separated list

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IN_RAW="$ROOT/data/$DATASET"
CORPUS="$ROOT/out_v2/$DATASET/sp_bytes/train.txt"
OUT_ROOT="$ROOT/out_v2/$DATASET"

# 1) Build byte-mapped corpus if missing
if [[ ! -f "$CORPUS" ]]; then
  python "$ROOT/scripts/sp_make_byte_corpus.py" \
    --in_file "$IN_RAW" \
    --out_file "$CORPUS" \
    --line_len 4096
fi

export LC_ALL=C

for V in $VOCABS; do
  OUT_DIR="$OUT_ROOT/sp_unigram_bytesafe_${V}"
  mkdir -p "$OUT_DIR"
  PREFIX="$OUT_DIR/sp"

  echo "== Train SP bytesafe unigram vocab=$V =="

  spm_train \
    --input="$CORPUS" \
    --model_prefix="$PREFIX" \
    --model_type=unigram \
    --vocab_size="$V" \
    --character_coverage=1.0 \
    --normalization_rule_name=identity \
    --remove_extra_whitespaces=false \
    --split_by_whitespace=false \
    --split_by_unicode_script=false \
    --split_by_number=false \
    --hard_vocab_limit=false \
    --num_threads=1 \
    --shuffle_input_sentence=false \
    --input_sentence_size=0

  # record params
  cat > "$OUT_DIR/train_args.txt" <<EOF
spm_train --input=$CORPUS --model_prefix=$PREFIX --model_type=unigram --vocab_size=$V \\
  --character_coverage=1.0 --normalization_rule_name=identity --remove_extra_whitespaces=false \\
  --split_by_whitespace=false --split_by_unicode_script=false --split_by_number=false \\
  --hard_vocab_limit=false --num_threads=1 --shuffle_input_sentence=false --input_sentence_size=0
EOF

  echo "OK: $OUT_DIR/sp.model"
done
