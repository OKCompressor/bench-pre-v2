set -euo pipefail

DATASET=enwik8
CORPUS=out_v2/enwik8/sp_bytes/train.txt
OUTBASE=out_v2/enwik8
CSV=$OUTBASE/sp_unigram_bytesafe_curve.csv

# header once
if [ ! -f "$CSV" ]; then
  echo "dataset,vocab,train_s,encode_s,decode_s,gzip9_bytes,lossless" > "$CSV"
fi

for V in 16384 32768; do
  DIR=$OUTBASE/sp_unigram_bytesafe_${V}
  mkdir -p "$DIR"
  rm -f "$DIR/output.ids" "$DIR/recon_mapped.txt"

  echo "== SP UNIGRAM bytesafe vocab=$V =="

  # train (python script prints train_s=...; capture it)
  train_line=$(python scripts/sp_unigram_bytesafe_run.py --dataset "$DATASET" --vocab "$V" | tail -n 1)
  train_s=$(echo "$train_line" | sed -n 's/.*train_s=\([0-9.]\+\).*/\1/p')
  if [ -z "${train_s:-}" ]; then train_s=""; fi

  # encode
  enc_s=$(/usr/bin/time -f "%e" \
    spm_encode --model="$DIR/sp.model" --output_format=id \
      < "$CORPUS" > "$DIR/output.ids" \
    2>&1 >/dev/null)

  # decode
  dec_s=$(/usr/bin/time -f "%e" \
    spm_decode --model="$DIR/sp.model" --input_format=id \
      < "$DIR/output.ids" > "$DIR/recon_mapped.txt" \
    2>&1 >/dev/null)

  # verify
  if python scripts/sp_unmap_verify.py --mapped "$DIR/recon_mapped.txt" --orig "data/$DATASET" >/dev/null; then
    lossless=1
  else
    lossless=0
  fi

  # gzip bundle size
  gz=$(cat "$DIR/sp.model" "$DIR/output.ids" | gzip -c -9 | wc -c)

  echo "$DATASET,$V,$train_s,$enc_s,$dec_s,$gz,$lossless" >> "$CSV"
  echo "OK: vocab=$V gzip9=$gz lossless=$lossless (logged -> $CSV)"
done
