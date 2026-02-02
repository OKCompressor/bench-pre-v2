#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

def unmap_text_to_bytes(s: str) -> bytes:
    out = bytearray()
    for i, ch in enumerate(s):
        o = ord(ch)

        # Ignore SentencePiece artifacts:
        # - whitespace markers
        # - newlines/spaces
        # - occasional ASCII digits seen in some decode outputs (boundary junk)
        if ch in ("\n", " ", "\r", "\t"):
            continue
        if o == 0x2581:  # ▁
            continue
        if 0x30 <= o <= 0x39:  # '0'..'9' (artifact seen in your 16k run)
            continue

        # The only data-carrying alphabet: U+0100..U+01FF => byte 0..255
        if 0x0100 <= o <= 0x01FF:
            out.append(o - 0x0100)
            continue

        raise ValueError(f"unexpected char U+{o:04X} at pos {i}")
    return bytes(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapped", required=True, help="reconstructed mapped text file")
    ap.add_argument("--orig", required=True, help="original bytes file (e.g. data/enwik8)")
    args = ap.parse_args()

    mapped = Path(args.mapped).read_text(encoding="utf-8")
    recon = unmap_text_to_bytes(mapped)
    orig = Path(args.orig).read_bytes()

    ok = (recon == orig)
    print(f"lossless: {'✅' if ok else '❌'} orig={len(orig)} recon={len(recon)}")
    if not ok:
        m = min(len(orig), len(recon))
        idx = next((i for i in range(m) if orig[i] != recon[i]), None)
        print(f"first_mismatch_at={idx}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
