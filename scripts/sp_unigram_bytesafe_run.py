#!/usr/bin/env python3
import argparse, time
from pathlib import Path
import sentencepiece as spm

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="enwik8")
    ap.add_argument("--vocab", type=int, required=True)
    args = ap.parse_args()

    corpus = Path(f"out_v2/{args.dataset}/sp_bytes/train.txt")
    out = Path(f"out_v2/{args.dataset}/sp_unigram_bytesafe_{args.vocab}")
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    spm.SentencePieceTrainer.Train(
        input=str(corpus),
        model_prefix=str(out / "sp"),
        model_type="unigram",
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
        input_sentence_size=20000,
        seed_sentencepiece_size=50000,
        max_sentence_length=32768,
        num_threads=1,

        add_dummy_prefix=False,
    )
    print(f"train_s={time.time()-t0:.2f}")

if __name__ == "__main__":
    main()
