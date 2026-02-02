import os, glob, time, json, gzip, shutil, hashlib, struct
from dataclasses import dataclass
import pandas as pd
from tqdm import tqdm
from dumb_pre_v2 import DumbPreprocessor  # o donde esté

import tiktoken

DATASET_PATH = "./data"
OUTPUT_PATH  = "./out_v2"
os.makedirs(OUTPUT_PATH, exist_ok=True)

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()

def gzip_file(src: str, dst: str, level: int = 9):
    with open(src, "rb") as f_in, gzip.open(dst, "wb", compresslevel=level) as f_out:
        shutil.copyfileobj(f_in, f_out)

def write_u32le(path: str, ints):
    with open(path, "wb") as f:
        for x in ints:
            f.write(struct.pack("<I", int(x)))

def read_u32le(path: str):
    out = []
    with open(path, "rb") as f:
        data = f.read()
    if len(data) % 4 != 0:
        raise ValueError(f"u32 stream size not multiple of 4: {path}")
    for i in range(0, len(data), 4):
        out.append(struct.unpack("<I", data[i:i+4])[0])
    return out

def write_model_bin(path: str, token_bytes_list):
    """
    model.bin format:
      u32 K
      repeat K times: u32 len + bytes
    """
    with open(path, "wb") as f:
        f.write(struct.pack("<I", len(token_bytes_list)))
        for tb in token_bytes_list:
            f.write(struct.pack("<I", len(tb)))
            f.write(tb)

def read_model_bin(path: str):
    with open(path, "rb") as f:
        K = struct.unpack("<I", f.read(4))[0]
        toks = []
        for _ in range(K):
            n = struct.unpack("<I", f.read(4))[0]
            toks.append(f.read(n))
    return toks

@dataclass
class MethodResult:
    dataset: str
    method: str
    lossless: bool
    raw_in_mb: float
    tokens_m: float
    uniq_tokens: int
    raw_model_mb: float
    raw_tokens_mb: float
    raw_bundle_mb: float
    gz_model_mb: float
    gz_tokens_mb: float
    gz_bundle_mb: float
    enc_s: float
    dec_s: float
    enc_mb_s: float
    dec_mb_s: float


def pack_bundle(dirpath: str, model_path: str, tokens_path: str, bundle_path: str):
    # Simple bundle = concatenation with tiny header
    # Header: b"OKB1" + u32 model_bytes + u32 tokens_bytes
    with open(bundle_path, "wb") as out:
        out.write(b"OKB1")
        m = read_bytes(model_path)
        t = read_bytes(tokens_path)
        out.write(struct.pack("<I", len(m)))
        out.write(struct.pack("<I", len(t)))
        out.write(m)
        out.write(t)

def run_tiktoken_remap(dataset_name: str, data_bytes: bytes, encoding_name="cl100k_base"):
    """
    Tokenize using tiktoken, then remap to local vocab used in this dataset.
    Returns: model_tokens_bytes_list, local_ids_stream, decoded_bytes
    """
    enc = tiktoken.get_encoding(encoding_name)

    # Treat corpus as UTF-8 text for tokenization; keep bytes for hashing.
    # If corpus isn't valid UTF-8, we replace errors deterministically.
    text = data_bytes.decode("utf-8", errors="replace")

    token_ids = enc.encode(text)

    uniq_ids = sorted(set(token_ids))
    # Build local vocab strings (token bytes)
    # We store UTF-8 bytes of decoded token string.
    # lossy: model_tokens = [enc.decode([tid]).encode("utf-8") for tid in uniq_ids]
    model_tokens = [enc.decode_bytes([tid]) for tid in uniq_ids] # lossless


    gid_to_lid = {gid: i for i, gid in enumerate(uniq_ids)}
    local_ids = [gid_to_lid[gid] for gid in token_ids]

    # Decode using local vocab
    decoded = b"".join(model_tokens[lid] for lid in local_ids)

    # decoded is UTF-8 bytes of reconstructed text; compare against text bytes, not original bytes.
    # We compare against the same "text" encoding used for tokenization (replace errors), to be fair.
    text_bytes = text.encode("utf-8")

    return model_tokens, local_ids, decoded, text_bytes, len(token_ids)



def parse_space_ints(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        s = f.read().strip()
    if not s:
        return []
    return [int(x) for x in s.split()]

def dict_txt_to_model_bin(dict_txt_path, model_bin_path):
    # dict.txt: 1 token por línea
    toks = []
    with open(dict_txt_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            toks.append(line.rstrip("\n").encode("utf-8"))
    write_model_bin(model_bin_path, toks)
    return len(toks)

def bench_one(dataset_path: str, method: str):
    name = os.path.basename(dataset_path)
    out_dir = os.path.join(OUTPUT_PATH, name, method)
    os.makedirs(out_dir, exist_ok=True)

    data_bytes = read_bytes(dataset_path)
    raw_in_mb = len(data_bytes) / (1024*1024)

    if method == "tiktoken_remap":
        t0 = time.time()
        model_tokens, local_ids, decoded, expected_bytes, tok_count = run_tiktoken_remap(name, data_bytes)
        enc_s = time.time() - t0

        model_path = os.path.join(out_dir, "model.bin")
        tokens_path = os.path.join(out_dir, "tokens.u32")
        bundle_path = os.path.join(out_dir, "bundle.okb")

        write_model_bin(model_path, model_tokens)
        write_u32le(tokens_path, local_ids)
        pack_bundle(out_dir, model_path, tokens_path, bundle_path)

        # Decode timing (simulate reading from disk)
        t0 = time.time()
        model_tokens2 = read_model_bin(model_path)
        local_ids2 = read_u32le(tokens_path)
        decoded2 = b"".join(model_tokens2[lid] for lid in local_ids2)
        dec_s = time.time() - t0

        lossless = (sha256_bytes(decoded2) == sha256_bytes(expected_bytes))

        # gzip sizes
        gzip_file(model_path, model_path + ".gz")
        gzip_file(tokens_path, tokens_path + ".gz")
        gzip_file(bundle_path, bundle_path + ".gz")

        def mb(p): return os.path.getsize(p)/(1024*1024)

        raw_model_mb = mb(model_path)
        raw_tokens_mb = mb(tokens_path)
        raw_bundle_mb = mb(bundle_path)
        gz_model_mb = mb(model_path + ".gz")
        gz_tokens_mb = mb(tokens_path + ".gz")
        gz_bundle_mb = mb(bundle_path + ".gz")

        uniq_tokens = len(model_tokens)



        # metadata
        meta = {
            "dataset": name,
            "method": method,
            "encoding": "cl100k_base",
            "raw_input_sha256": sha256_bytes(data_bytes),
            "expected_text_sha256": sha256_bytes(expected_bytes),
            "roundtrip_sha256": sha256_bytes(decoded2),
            "token_count": tok_count,
            "uniq_tokens": uniq_tokens,
            
        }
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        enc_mb_s = raw_in_mb / enc_s if enc_s > 0 else 0.0
        dec_mb_s = raw_in_mb / dec_s if dec_s > 0 else 0.0


        return MethodResult(
            dataset=name,
            method=method,
            lossless=lossless,
            raw_in_mb=round(raw_in_mb, 3),
            tokens_m=round(tok_count/1e6, 3),
            uniq_tokens=uniq_tokens,
            raw_model_mb=round(raw_model_mb, 3),
            raw_tokens_mb=round(raw_tokens_mb, 3),
            raw_bundle_mb=round(raw_bundle_mb, 3),
            gz_model_mb=round(gz_model_mb, 3),
            gz_tokens_mb=round(gz_tokens_mb, 3),
            gz_bundle_mb=round(gz_bundle_mb, 3),
            enc_s=round(enc_s, 3),
            dec_s=round(dec_s, 3),
            enc_mb_s=round(enc_mb_s, 2),
            dec_mb_s=round(dec_mb_s, 2),
        )

    elif method == "dumb_v1_raw_textfiles":
        pre = DumbPreprocessor()

        dict_txt = os.path.join(out_dir, "dict.txt")
        sorted_dict_txt = os.path.join(out_dir, "sorted_dict.txt")
        output_txt = os.path.join(out_dir, "output.txt")
        reconstructed_txt = os.path.join(out_dir, "reconstructed.txt")

        # encode
        t0 = time.time()
        pre.transform_text(dataset_path, dict_txt, sorted_dict_txt, output_txt)
        enc_s = time.time() - t0

        # decode
        t0 = time.time()
        pre.restore_text(dict_txt, output_txt, reconstructed_txt)
        dec_s = time.time() - t0

        # expected bytes (same text mode as DUMB uses)
        expected_text = read_bytes(dataset_path).decode("utf-8", errors="replace").encode("utf-8")
        decoded_text = read_bytes(reconstructed_txt).decode("utf-8", errors="replace").encode("utf-8")
        lossless = (sha256_bytes(expected_text) == sha256_bytes(decoded_text))

        # canonicalize artifacts
        model_path = os.path.join(out_dir, "model.bin")
        tokens_path = os.path.join(out_dir, "tokens.u32")
        bundle_path = os.path.join(out_dir, "bundle.okb")

        uniq_tokens = dict_txt_to_model_bin(dict_txt, model_path)
        local_ids = parse_space_ints(output_txt)
        write_u32le(tokens_path, local_ids)
        pack_bundle(out_dir, model_path, tokens_path, bundle_path)

        # gzip
        gzip_file(model_path, model_path + ".gz")
        gzip_file(tokens_path, tokens_path + ".gz")
        gzip_file(bundle_path, bundle_path + ".gz")

        # sizes
        def mb(p): return os.path.getsize(p)/(1024*1024)
        raw_model_mb = mb(model_path); raw_tokens_mb = mb(tokens_path); raw_bundle_mb = mb(bundle_path)
        gz_model_mb = mb(model_path + ".gz"); gz_tokens_mb = mb(tokens_path + ".gz"); gz_bundle_mb = mb(bundle_path + ".gz")

        tok_count = len(local_ids)

        enc_mb_s = raw_in_mb / enc_s if enc_s > 0 else 0.0
        dec_mb_s = raw_in_mb / dec_s if dec_s > 0 else 0.0

        meta = {
            "dataset": name,
            "method": method,
            "raw_input_sha256": sha256_bytes(read_bytes(dataset_path)),
            "expected_text_sha256": sha256_bytes(expected_text),
            "roundtrip_sha256": sha256_bytes(decoded_text),
            "token_count": tok_count,
            "uniq_tokens": uniq_tokens,
        }
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)


        return MethodResult(
            dataset=name, method=method, lossless=lossless,
            raw_in_mb=round(raw_in_mb,3), tokens_m=round(tok_count/1e6,3),
            uniq_tokens=uniq_tokens,
            raw_model_mb=round(raw_model_mb,3), raw_tokens_mb=round(raw_tokens_mb,3), raw_bundle_mb=round(raw_bundle_mb,3),
            gz_model_mb=round(gz_model_mb,3), gz_tokens_mb=round(gz_tokens_mb,3), gz_bundle_mb=round(gz_bundle_mb,3),
            enc_s=round(enc_s,3), dec_s=round(dec_s,3),
            enc_mb_s=round(enc_mb_s,2), dec_mb_s=round(dec_mb_s,2),
        )

    else:
        raise NotImplementedError(f"Unknown method: {method}")

def main():
    dataset_files = sorted(glob.glob(os.path.join(DATASET_PATH, "enwik*")))
    
    if not dataset_files:
        raise RuntimeError(f"No datasets found under {DATASET_PATH}/enwik*")

    methods = ["tiktoken_remap", "dumb_v1_raw_textfiles"]

    rows = []
    for ds in tqdm(dataset_files, desc="Datasets"):
        for m in methods:
            r = bench_one(ds, m)
            rows.append(r.__dict__)

    df = pd.DataFrame(rows)
    print(df.to_markdown(index=False))
    df.to_csv(os.path.join(OUTPUT_PATH, "bench_v2.csv"), index=False)

if __name__ == "__main__":
    main()
