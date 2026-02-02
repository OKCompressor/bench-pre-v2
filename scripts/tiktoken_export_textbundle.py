#!/usr/bin/env python3
from __future__ import annotations

import argparse
import struct
from pathlib import Path

MAGIC = b"MB01"

def load_model_bin(model_path: Path) -> list[bytes]:
    data = model_path.read_bytes()
    if len(data) < 8 or data[:4] != MAGIC:
        raise ValueError("bad model.bin magic (expected MB01)")

    off = 4
    (vocab_size,) = struct.unpack_from("<I", data, off)
    off += 4

    vocab: list[bytes] = []
    for _ in range(vocab_size):
        if off + 4 > len(data):
            raise ValueError("truncated model.bin (len)")
        (n,) = struct.unpack_from("<I", data, off)
        off += 4
        if off + n > len(data):
            raise ValueError("truncated model.bin (tok)")
        vocab.append(data[off:off+n])
        off += n

    if off != len(data):
        raise ValueError(f"extra trailing bytes in model.bin: {len(data)-off}")

    return vocab

def load_tokens_u32(tokens_path: Path) -> list[int]:
    b = tokens_path.read_bytes()
    if len(b) % 4 != 0:
        raise ValueError("tokens.u32 size not multiple of 4")
    out = []
    for i in range(0, len(b), 4):
        (x,) = struct.unpack_from("<I", b, i)
        out.append(x)
    return out

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True, help="e.g. out_v2/enwik8/tiktoken_remap")
    ap.add_argument("--out_dir", required=True, help="e.g. out_v2/enwik8/tiktoken_remap_textbundle")
    args = ap.parse_args()

    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    vocab = load_model_bin(in_dir / "model.bin")
    ids = load_tokens_u32(in_dir / "tokens.u32")

    # dict.txt: latin-1 text so every byte maps 1:1 to a character.
    # newline delimits entries, so ensure no embedded '\n' survives:
    # we encode those as literal 0x0A bytes -> they would break the line format.
    # So we must escape ONLY newline and carriage return for container safety.
    # This keeps it reversible and still gzip-friendly.
    def escape_for_lines(tok: bytes) -> str:
        # minimal escaping: \n and \r and backslash
        s = tok.decode("latin-1")
        s = s.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
        return s

    (out_dir / "dict.txt").write_text(
        "\n".join(escape_for_lines(t) for t in vocab) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    (out_dir / "output.txt").write_text(
        " ".join(str(i) for i in ids) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(f"Wrote: {out_dir/'dict.txt'}")
    print(f"Wrote: {out_dir/'output.txt'}")
    print(f"vocab_size={len(vocab)} tokens={len(ids)}")

if __name__ == "__main__":
    main()
