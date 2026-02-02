#!/usr/bin/env python3
import os
import json
import struct
import hashlib
import argparse
import tempfile
import sys

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def read_model_bin(path: str):
    with open(path, "rb") as f:
        K = struct.unpack("<I", f.read(4))[0]
        toks = []
        for _ in range(K):
            n = struct.unpack("<I", f.read(4))[0]
            toks.append(f.read(n))
    return toks

def read_u32le(path: str):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) % 4 != 0:
        raise ValueError(f"u32 stream size not multiple of 4: {path}")
    out = []
    for i in range(0, len(data), 4):
        out.append(struct.unpack("<I", data[i:i+4])[0])
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("artifact_dir", help="e.g. out_v2/enwik8/tiktoken_remap")
    ap.add_argument("--orig", default=None, help="optional original dataset file to hash")
    args = ap.parse_args()

    artifact_dir = args.artifact_dir
    meta_path = os.path.join(artifact_dir, "meta.json")

    print("artifact_dir:", artifact_dir)
    print("meta_path   :", meta_path)

    if not os.path.exists(meta_path):
        raise SystemExit(f"Missing: {meta_path}")

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    method = meta.get("method", "")

    # ------------------------------------------------------------------
    # DUMB verification path (decoder = restore_text)
    # ------------------------------------------------------------------
    if method.startswith("dumb_"):
        try:
            from dumb_pre_v2 import DumbPreprocessor
        except ImportError as e:
            raise SystemExit(f"Cannot import DumbPreprocessor: {e}")

        dict_path = os.path.join(artifact_dir, "dict.txt")
        output_path = os.path.join(artifact_dir, "output.txt")

        if not os.path.exists(dict_path) or not os.path.exists(output_path):
            raise SystemExit("Missing dict.txt or output.txt for DUMB verification")

        pre = DumbPreprocessor()

        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_reconstructed = tmp.name

        pre.restore_text(dict_path, output_path, tmp_reconstructed)

        with open(tmp_reconstructed, "rb") as f:
            reconstructed = f.read().decode("utf-8", errors="replace").encode("utf-8")

        got = sha256_bytes(reconstructed)
        exp = meta.get("expected_text_sha256")
        rt  = meta.get("roundtrip_sha256")

        print("dataset:", meta.get("dataset"))
        print("method :", method)
        print("token_count:", meta.get("token_count"))
        print("uniq_tokens:", meta.get("uniq_tokens"))
        print("sha256(reconstructed):", got)
        print("expected_text_sha256:", exp)
        print("roundtrip_sha256     :", rt)

        if got != exp or got != rt:
            print("❌ DUMB verification FAILED")
            sys.exit(2)

        print("✅ DUMB VERIFIED (via restore_text)")
        return

    # ------------------------------------------------------------------
    # Generic join-only verification (tiktoken, portable bundles)
    # ------------------------------------------------------------------
    model_path = os.path.join(artifact_dir, "model.bin")
    tokens_path = os.path.join(artifact_dir, "tokens.u32")

    for p in [model_path, tokens_path]:
        if not os.path.exists(p):
            raise SystemExit(f"Missing: {p}")

    model = read_model_bin(model_path)
    ids = read_u32le(tokens_path)

    try:
        reconstructed = b"".join(model[i] for i in ids)
    except IndexError as e:
        raise SystemExit(f"Token id out of range for model.bin: {e}")

    got = sha256_bytes(reconstructed)
    exp = meta.get("expected_text_sha256")
    rt  = meta.get("roundtrip_sha256")

    print("dataset:", meta.get("dataset"))
    print("method :", method)
    print("token_count:", meta.get("token_count"))
    print("uniq_tokens:", meta.get("uniq_tokens"))
    print("sha256(reconstructed):", got)
    print("expected_text_sha256:", exp)
    print("roundtrip_sha256     :", rt)

    ok = True
    if exp is not None and got != exp:
        ok = False
        print("❌ mismatch vs expected_text_sha256")
    if rt is not None and got != rt:
        ok = False
        print("❌ mismatch vs roundtrip_sha256")

    if args.orig:
        with open(args.orig, "rb") as f:
            orig = f.read()
        orig_sha = sha256_bytes(orig)
        print("sha256(original bytes):", orig_sha)
        if meta.get("raw_input_sha256") and orig_sha != meta["raw_input_sha256"]:
            print("⚠️ original sha differs from meta.raw_input_sha256")

    if ok:
        print("✅ VERIFIED")
    else:
        sys.exit(2)

if __name__ == "__main__":
    main()
