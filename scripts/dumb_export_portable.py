#!/usr/bin/env python3
from __future__ import annotations

import argparse
import struct
from pathlib import Path

MAGIC = b"MB01"


from pathlib import Path


def read_dict_tokens(dict_path: Path) -> list[bytes]:
    """
    Match DumbPreprocessor.load_dictionary():
    dict.txt is UTF-8 text, one token per line (can include control chars U+0001..U+0005).
    Preserve empty tokens. Strip only line terminators.
    Store each token as UTF-8 bytes in model.bin.
    """
    vocab: list[bytes] = []
    with dict_path.open("r", encoding="utf-8", newline="") as f:
        for line in f:
            if line.endswith("\n"):
                line = line[:-1]
            if line.endswith("\r"):
                line = line[:-1]
            vocab.append(line.encode("utf-8"))
    return vocab



def read_output_ids(output_path: Path) -> list[int]:
    """
    Assumes output.txt is whitespace-separated integer ids.
    """
    data = output_path.read_text(encoding="utf-8", errors="strict")
    if not data.strip():
        return []
    return [int(x) for x in data.split()]


def write_model_bin(model_path: Path, vocab: list[bytes]) -> None:
    with model_path.open("wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(vocab)))
        for tok in vocab:
            f.write(struct.pack("<I", len(tok)))
            f.write(tok)


def write_tokens_u32(tokens_path: Path, ids: list[int]) -> None:
    with tokens_path.open("wb") as f:
        for i in ids:
            if i < 0 or i > 0xFFFFFFFF:
                raise ValueError(f"id out of u32 range: {i}")
            f.write(struct.pack("<I", i))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True, help="e.g. out_v2/enwik8/dumb_v1_raw_textfiles")
    ap.add_argument("--out_dir", required=True, help="e.g. out_v2/enwik8/dumb_v1_portable_bin")
    args = ap.parse_args()

    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dict_path = in_dir / "dict.txt"
    output_path = in_dir / "output.txt"
    if not dict_path.exists() or not output_path.exists():
        raise FileNotFoundError("expected dict.txt and output.txt in --in_dir")

    vocab = read_dict_tokens(dict_path)
    ids = read_output_ids(output_path)

    # basic sanity
    if ids:
        mx = max(ids)
        if mx >= len(vocab):
            raise ValueError(f"max id {mx} >= vocab size {len(vocab)}")

    write_model_bin(out_dir / "model.bin", vocab)
    write_tokens_u32(out_dir / "tokens.u32", ids)

    print(f"Wrote: {out_dir/'model.bin'}")
    print(f"Wrote: {out_dir/'tokens.u32'}")
    print(f"vocab_size={len(vocab)} tokens={len(ids)}")


if __name__ == "__main__":
    main()
