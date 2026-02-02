#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

def unescape_line(s: str) -> str:
    # Reverse the escaping used in dict writer:
    # \\ -> \, \n -> newline, \r -> carriage return
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c != '\\':
            out.append(c)
            i += 1
            continue
        # escape
        i += 1
        if i >= len(s):
            out.append('\\')
            break
        e = s[i]
        i += 1
        if e == 'n':
            out.append('\n')
        elif e == 'r':
            out.append('\r')
        elif e == '\\':
            out.append('\\')
        else:
            # unknown escape -> keep literally
            out.append('\\')
            out.append(e)
    return ''.join(out)

def load_dict_tokens(dict_path: Path) -> list[bytes]:
    vocab: list[bytes] = []
    with dict_path.open("r", encoding="utf-8", newline="") as f:
        for line in f:
            if line.endswith("\n"):
                line = line[:-1]
            if line.endswith("\r"):
                line = line[:-1]
            s = unescape_line(line)
            vocab.append(s.encode("latin-1"))
    return vocab

def load_ids(output_path: Path) -> list[int]:
    txt = output_path.read_text(encoding="utf-8")
    if not txt.strip():
        return []
    return [int(x) for x in txt.split()]

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="textbundle dir with dict.txt + output.txt")
    ap.add_argument("--orig", required=True, help="original file, e.g. data/enwik8")
    args = ap.parse_args()

    d = Path(args.dir)
    vocab = load_dict_tokens(d / "dict.txt")
    ids = load_ids(d / "output.txt")

    # reconstruct bytes
    parts = []
    vsz = len(vocab)
    for x in ids:
        if x < 0 or x >= vsz:
            raise ValueError(f"id {x} out of range (vocab={vsz})")
        parts.append(vocab[x])
    recon = b"".join(parts)

    orig = Path(args.orig).read_bytes()

    ok = (recon == orig)
    print(f"lossless: {'✅' if ok else '❌'}")
    print(f"orig={len(orig)} recon={len(recon)} vocab={vsz} tokens={len(ids)}")

    if not ok:
        m = min(len(orig), len(recon))
        idx = next((i for i in range(m) if orig[i] != recon[i]), None)
        print(f"first_mismatch_at={idx}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
