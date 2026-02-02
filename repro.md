# repro.md — BENCH V2 (lossless verify + fair gzip bundle sizes)

This document captures the **environment**, **exact paths/commands**, **lossless verification**, and **exact size measurements** (gzip) for BENCH V2.

---

## Root / Paths

Repo root:
- `/mnt/data_linux/IT/OKC/benches`

Datasets:
- `/mnt/data_linux/IT/OKC/benches/data/`
  - `enwik6`
  - `enwik7`
  - `enwik8`

Python bench (v2):
- Main script: `big_bench.py`
- Verification: `verify.py`
- Output: `/mnt/data_linux/IT/OKC/benches/out_v2/`
  - `bench_v2.csv`
  - `enwik6/`
  - `enwik7/`
  - `enwik8/`

Rust baseline (REDUMB, chunked):
- Binary: `/mnt/data_linux/IT/OKC/benches/redumb`
- Scripts:
  - `test_redumb_cycle.sh`
  - `sizes_gzip.sh`
- Output: `/mnt/data_linux/IT/OKC/benches/redumb_output/`
  - `dicts/`
  - `encodings/`
  - `sdicts/` (encode-helper only, **NOT** needed for restore)
  - `reconstructed.txt`

---

## Environment

OS / Container:
- Fedora toolbox
- `uname.txt`

Python:
- 3.13.9
- `python_version.txt`

Dependencies:
- `requirements.txt`

Venv:
- `.venv/` (git-ignored)

---

## Quick setup

From repo root:

```bash
cd /mnt/data_linux/IT/OKC/benches

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
````

---

## Bench V2 (Python)

Datasets:

* `data/enwik6`
* `data/enwik7`
* `data/enwik8`

Output layout:

* `out_v2/enwik6/<method>/`
* `out_v2/enwik7/<method>/`
* `out_v2/enwik8/<method>/`

Aggregate results:

* `out_v2/bench_v2.csv`

---

## Current methods + artifacts

### 1) `tiktoken_remap` (Python)

Path:

* `out_v2/enwik8/tiktoken_remap/`

Artifacts (portable, join-bytes):

* `model.bin` (token bytes via `decode_bytes`)
* `tokens.u32` (local ids)

### 2) `dumb_v1_raw_textfiles` (Python)

Path:

* `out_v2/enwik8/dumb_v1_raw_textfiles/`

Artifacts (native, decoder = `restore_text`):

* `dict.txt`
* `output.txt`

### 3) `redumb_chunked` (Rust)

Output:

* `redumb_output/dicts/`
* `redumb_output/encodings/`

Minimal restore bundle:

* **dicts + encodings** (exclude `sdicts`)

---

## Lossless verification

### Python (verify.py)

From repo root:

```bash
python verify.py out_v2/enwik8/tiktoken_remap --orig data/enwik8
python verify.py out_v2/enwik8/dumb_v1_raw_textfiles --orig data/enwik8
```

### Rust (REDUMB)

Full cycle (encode + restore + diff) + timings:

```bash
./test_redumb_cycle.sh
```

Observed `enwik8` timings:

* encode: 5.65s  → ~16.9 MB/s
* restore: 1.34s → ~71.2 MB/s
* lossless: ✅ (diff)

---

## Size measurement (gzip bundle)

Fairness rule:

* Measure **gzip of the minimal restore bundle** only.
* For multi-file bundles, concatenation order must be **deterministic**.

### Gzip bundle — `tiktoken_remap`

Level 9:

```bash
cat out_v2/enwik8/tiktoken_remap/model.bin out_v2/enwik8/tiktoken_remap/tokens.u32 \
  | gzip -c -9 | wc -c
```

Level 6 (default):

```bash
cat out_v2/enwik8/tiktoken_remap/model.bin out_v2/enwik8/tiktoken_remap/tokens.u32 \
  | gzip -c | wc -c
```

### Gzip bundle — `dumb_v1_raw_textfiles`

Level 9:

```bash
cat out_v2/enwik8/dumb_v1_raw_textfiles/dict.txt out_v2/enwik8/dumb_v1_raw_textfiles/output.txt \
  | gzip -c -9 | wc -c
```

Level 6:

```bash
cat out_v2/enwik8/dumb_v1_raw_textfiles/dict.txt out_v2/enwik8/dumb_v1_raw_textfiles/output.txt \
  | gzip -c | wc -c
```

### Tiktoken textbundle (dict/output)
```bash
python scripts/verify_textbundle.py --dir out_v2/enwik8/tiktoken_remap_textbundle --orig data/enwik8
````

Result (enwik8):

* lossless: ✅
* vocab=71,161
* tokens=25,793,085


### Gzip bundle — `redumb_chunked` (ONE-STREAM, FAIR)

**MINIMAL = dicts + encodings**.

Level 9 (stable order):

```bash
LC_ALL=C (
  find ./redumb_output/dicts -type f -print0     | sort -z | xargs -0 cat
  find ./redumb_output/encodings -type f -print0 | sort -z | xargs -0 cat
) | gzip -c -9 | wc -c
```

---

## enwik8 — final numbers

### Final size comparison (gzip lvl9)

| Method | Impl | Bundle definition | Size (bytes) |
|---|---|---|---:|
| gzip_raw | tool | data/enwik8 | 36,445,248 |
| tiktoken_remap | Python | model.bin + tokens.u32 | 36,696,040 |
| tiktoken_remap_textbundle | Python | dict.txt + output.txt | 37,151,990 |
| dumb_v1_raw_textfiles | Python | dict.txt + output.txt | 35,568,753 |
| dumb_v1_portable_bin_text | Python | model.bin (MB01, text semantics) + tokens.u32 | 36,873,618 |
| redumb_chunked | Rust | dicts + encodings | 35,568,418 |

Notes:

* DUMB / REDUMB are ~**1.13 MB** smaller than `tiktoken_remap` on enwik8 (gzip lvl9).
* REDUMB is much faster (encode + restore), see `test_redumb_cycle.sh`.

- `tiktoken_remap_textbundle` is produced by exporting the existing tiktoken artifacts into `dict.txt + output.txt` and verifies lossless via `scripts/verify_textbundle.py`.
- `dumb_v1_portable_bin_text` is lossless under DUMB text semantics (placeholder restore → UTF-8 text). The pre-restore token stream contains control placeholders (U+0001..U+0005).


---


## Current state

✅ Bench asserted
✅ Lossless verified
✅ Sizes fair & reproducible
✅ Python + Rust aligned

Next targets:

* norms layer / coder layer / SentencePiece baselines
