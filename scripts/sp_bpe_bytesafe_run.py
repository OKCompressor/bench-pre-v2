#!/usr/bin/env python3
import sentencepiece as spm
import argparse, time, subprocess
from pathlib import Path

def run(cmd):
    t0 = time.time()
    subprocess.run(cmd, shell=True, check=True)
    return time.time() - t0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="enwik8")
    ap.add_argument("--vocab", type=int, required=True)
    args = ap.parse_args()

    root = Path(".")
    raw = root / "data" / args.dataset
    corpus = root / "out_v2" / args.dataset / "sp_bytes" / "train.txt"
    out = root / "out_v2" / args.dataset / f"sp_bpe_bytesafe_{args.vocab}"
    out.mkdir(parents=True, exist_ok=True)

    model_prefix = out / "sp"

    # TRAIN
    t0 = time.time()
    spm.SentencePieceTrainer.Train(
        input=str(corpus),
        model_prefix=str(model_prefix),
        model_type="bpe",
        vocab_size=args.vocab,
        character_coverage=1.0,
        normalization_rule_name="identity",
        remove_extra_whitespaces=False,
        split_by_whitespace=False,
        split_by_unicode_script=False,
        split_by_number=False,
        hard_vocab_limit=False,
        train_extremely_large_corpus=True,
        shuffle_input_sentence=True,
        input_sentence_size=200_000,
        max_sentence_length=4096,   # IMPORTANT: match your line_len=2048? see below
        num_threads=12,
        add_dummy_prefix=False,
    )

    train_s = time.time() - t0

    # ENCODE
    encode_s = run(
        f"spm_encode --model={model_prefix}.model --output_format=id "
        f"< {corpus} > {out}/output.ids"
    )

    # DECODE
    decode_s = run(
        f"spm_decode --model={model_prefix}.model --input_format=id "
        f"< {out}/output.ids > {out}/recon_mapped.txt"
    )

    # VERIFY (byte-lossless)
    v = subprocess.run(
        f"python scripts/sp_unmap_verify.py "
        f"--mapped {out}/recon_mapped.txt --orig {raw}",
        shell=True,
    )
    lossless = "✅" if v.returncode == 0 else "❌"

    # SIZE
    gz = subprocess.check_output(
        f"cat {model_prefix}.model {out}/output.ids | gzip -c -9 | wc -c",
        shell=True,
    ).decode().strip()

    print(
        f"{args.dataset}\tvocab={args.vocab}\t"
        f"train_s={train_s:.2f}\tencode_s={encode_s:.2f}\t"
        f"decode_s={decode_s:.2f}\tgzip9={gz}\tlossless={lossless}"
    )

if __name__ == "__main__":
    main()
