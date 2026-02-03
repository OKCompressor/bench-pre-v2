#!/usr/bin/env python3
from __future__ import annotations

import argparse
import struct
from pathlib import Path

MAGIC = b"MB01"

import re
import base64

# ABIDE BY OKCompressor/dumb_pre LICENSE.md to use this fragment
TAB_TOKEN = "\u0001"
SPACE_TOKEN = "\u0002"
NEWLINE_PLACEHOLDER = "\u0003"
B64_PREFIX = "\u0004"
B64_SUFFIX = "\u0005"

def restore_special_chars(text: str) -> str:
    def restore_char(match):
        encoded = match.group(1)
        padding = '=' * (-len(encoded) % 4)
        try:
            return base64.b64decode(encoded + padding).decode('utf-8')
        except Exception:
            return "�"

    text = re.sub(rf'{B64_PREFIX}([A-Za-z0-9+/=]+){B64_SUFFIX}', restore_char, text)
    text = text.replace(NEWLINE_PLACEHOLDER, '\n')
    text = text.replace(TAB_TOKEN, '\t')
    text = re.sub(rf'{SPACE_TOKEN}(\d+){SPACE_TOKEN}', lambda m: ' ' * int(m.group(1)), text)
    return text

def restore_text_from_model(vocab_bytes: list[bytes], ids: list[int]) -> str:
    vocab = [b.decode("utf-8") for b in vocab_bytes]
    reconstructed = ''.join(vocab[i] for i in ids)
    return restore_special_chars(reconstructed)


def load_model_bin(model_path: Path) -> list[bytes]:
    data = model_path.read_bytes()
    if len(data) < 8 or data[:4] != MAGIC:
        raise ValueError("bad model.bin magic")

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
        vocab.append(data[off : off + n])
        off += n

    if off != len(data):
        # Allow trailing bytes? I recommend: NO.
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


def restore_bytes(vocab: list[bytes], ids: list[int]) -> bytes:
    # fast join
    parts = []
    for x in ids:
        if x >= len(vocab):
            raise ValueError(f"id {x} >= vocab size {len(vocab)}")
        parts.append(vocab[x])
    return b"".join(parts)

def hd(label: str, b: bytes, start: int, span: int = 96) -> None:
    s = max(0, start - span//2)
    e = min(len(b), start + span//2)
    chunk = b[s:e]
    print(f"{label} bytes[{s}:{e}] (mismatch near {start})")
    # hexdump-style lines (no external tools)
    for off in range(0, len(chunk), 16):
        line = chunk[off:off+16]
        hexs = " ".join(f"{x:02x}" for x in line)
        asci = "".join(chr(x) if 32 <= x < 127 else "." for x in line)
        print(f"{s+off:08x}  {hexs:<47}  |{asci}|")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="method dir with model.bin + tokens.u32")
    ap.add_argument("--orig", required=True, help="original file, e.g. data/enwik8")
    args = ap.parse_args()

    d = Path(args.dir)
    orig_path = Path(args.orig)

    vocab_bytes = load_model_bin(d / "model.bin")
    ids = load_tokens_u32(d / "tokens.u32")

    # DUMB semantics: dict/output represent a tokenized TEXT stream with placeholders.
    # Lossless means: after restore_special_chars(), the reconstructed TEXT equals original TEXT.
    orig_text = orig_path.read_text(encoding="utf-8")
    recon_text = restore_text_from_model(vocab_bytes, ids)

    ok = (recon_text == orig_text)
    print(f"lossless: {'✅' if ok else '❌'}")
    print(f"orig_chars={len(orig_text)} recon_chars={len(recon_text)} vocab={len(vocab_bytes)} tokens={len(ids)}")

    if not ok:
        # Find first mismatch in TEXT
        m = min(len(orig_text), len(recon_text))
        idx = next((i for i in range(m) if orig_text[i] != recon_text[i]), None)
        print(f"first_mismatch_at_char={idx}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
