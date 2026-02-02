#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_file", required=True, help="e.g. data/enwik8")
    ap.add_argument("--out_file", required=True, help="e.g. out_v2/enwik8/sp_bytes/train.txt")
    ap.add_argument("--line_len", type=int, default=4096, help="chars per line")
    args = ap.parse_args()

    inp = Path(args.in_file).read_bytes()
    out_path = Path(args.out_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    line_len = args.line_len
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        # stream-ish write
        buf = []
        n = 0
        for b in inp:
            buf.append(chr(0x0100 + b))
            n += 1
            if n >= line_len:
                f.write("".join(buf) + "\n")
                buf.clear()
                n = 0
        if buf:
            f.write("".join(buf) + "\n")

    print(f"Wrote mapped corpus: {out_path} (bytes={len(inp)})")

if __name__ == "__main__":
    main()
