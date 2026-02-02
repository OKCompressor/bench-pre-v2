#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import sys

# add repo root (parent of scripts/) to sys.path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# Import your existing readers (adjust module name if different)
# These are already used in your bench code, so this avoids reverse-engineering model.bin.
from big_bench import read_model_bin, read_u32le  # <- change if your file/module differs


def escape_token_bytes(tok: bytes) -> str:
    """
    Write token bytes into a line-safe text format:
    - represent bytes 1:1 as latin-1 characters
    - escape backslash, newline, carriage return so dict stays 1-token-per-line
    """
    s = tok.decode("latin-1")
    s = s.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True, help="e.g. out_v2/enwik8/tiktoken_remap")
    ap.add_argument("--out_dir", required=True, help="e.g. out_v2/enwik8/tiktoken_remap_textbundle")
    args = ap.parse_args()

    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    model_path = in_dir / "model.bin"
    tokens_path = in_dir / "tokens.u32"

    model_tokens = read_model_bin(str(model_path))  # list[bytes]
    local_ids = read_u32le(str(tokens_path))        # list[int] (or np array)

    dict_path = out_dir / "dict.txt"
    out_path = out_dir / "output.txt"

    dict_path.write_text(
        "\n".join(escape_token_bytes(t) for t in model_tokens) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # Write ids as decimal, whitespace-separated (gzip friendly)
    # Ensure local_ids is iterable of ints
    out_path.write_text(
        " ".join(str(int(x)) for x in local_ids) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(f"Wrote: {dict_path}")
    print(f"Wrote: {out_path}")
    print(f"vocab_size={len(model_tokens)} tokens={len(local_ids)}")


if __name__ == "__main__":
    main()
