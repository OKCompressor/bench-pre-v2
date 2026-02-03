## Addendum: SentencePiece (SP) Baseline Experiments

This section documents experiments adding **SentencePiece** as an external tokenizer baseline on **enwik8**, under the same lossless + gzip-level-9 comparison methodology used elsewhere in this repo.

### Goal

Evaluate whether SentencePiece (Unigram / BPE), when made **byte-lossless**, can compete with:

* raw `gzip(enwik8)`
* `dumb_v1_*`
* `redumb_chunked`
* `tiktoken_remap`

---

## Methodology

### Byte-lossless setup

SentencePiece is **not byte-lossless by default**, so we used a **bytesafe mapping**:

* Input bytes → mapped 1:1 into Unicode-safe codepoints (`sp_make_byte_corpus.py`)
* SentencePiece trained on mapped text
* Encode → IDs
* Decode → mapped text
* Unmap → original bytes
* Verified bit-exact reconstruction (`cmp`)

### What was attempted

* **Unigram (bytesafe)**
  ❌ Unstable / crashes / internal assertion failures on enwik8
  ❌ Training often degenerates or aborts on large byte-mapped corpus
* **BPE (bytesafe)**
  ✅ Trains successfully
  ✅ Fully lossless round-trip
  ❌ Compression worse than gzip / DUMB

Only **BPE bytesafe** is reported below, as it is the only reliable SP mode in this setup.

---

## SentencePiece Parameters Used (Final Baseline)

### Training (BPE, bytesafe)

```text
model_type = bpe
vocab_size = 8192
character_coverage = 1.0
normalization_rule_name = identity
remove_extra_whitespaces = false
split_by_whitespace = false
split_by_unicode_script = false
split_by_number = false
byte_fallback = false   (bytes handled via external mapping)
hard_vocab_limit = false
train_extremely_large_corpus = true
shuffle_input_sentence = true
input_sentence_size = 200000
max_sentence_length = 2048
num_threads = 1
```

### Encoding / decoding

```bash
spm_encode --model=sp.model --output_format=id
spm_decode --model=sp.model --input_format=id
```

---

## Results (enwik8)

**Final size comparison (gzip level 9):**

| Method                    | Impl          | Bundle                 |   Size (bytes) | Lossless |
| ------------------------- | ------------- | ---------------------- | -------------: | :------: |
| gzip_raw                  | tool          | data/enwik8            |     36,445,248 |     ✅    |
| dumb_v1_raw_textfiles     | Python        | dict.txt + output.txt  |     35,568,753 |     ✅    |
| redumb_chunked            | Rust          | dicts + encodings      |     35,568,418 |     ✅    |
| dumb_v1_portable_bin_text | Python        | model.bin + tokens.u32 |     36,873,618 |     ✅    |
| tiktoken_remap            | Python        | model.bin + tokens.u32 |     36,696,040 |     ✅    |
| tiktoken_remap_textbundle | Python        | dict.txt + output.txt  |     37,151,990 |     ✅    |
| **sp_bpe_bytesafe_8192**  | SentencePiece | sp.model + output.ids  | **38,899,227** |     huge runtime   |
| sp_unigram_bytesafe_8192 | SentencePiece | sp.model + output.ids | **36,891,861** | huge runtime |

---

## Performance Notes (SP BPE @ 8192)

| Metric      |     Value |
| ----------- | --------: |
| Train time  |    ~650 s |
| Encode time |   ~31.5 s |
| Decode time |    ~8.3 s |
| Vocab size  |      8192 |
| Token count | ~111M ids |
| Lossless    |         ✅ |

---

## Observations

* SentencePiece **does not beat gzip(raw)** on enwik8 under this packaging.
* SP BPE bytesafe is **~2.45 MB worse than gzip(raw)**.
* SP is **~3.3 MB worse** than `redumb_chunked`.
* Training cost is **very high** relative to results.
* Increasing vocab size (16k+) is unlikely to close a multi-MB gap.
* **Unigram mode is unstable** on large byte-mapped corpora in practice (assertions / crashes observed).

***
Clean. You now have Unigram bytesafe 8192 fully measured:

    sp_unigram_bytesafe_8192 gzip9 = 36,891,861 (lossless ✅)

That’s way better than SP BPE bytesafe (38,899,227) and now it’s only:

    +446,613 bytes worse than gzip(raw) (36,445,248)

    +1,323,443 bytes worse than REDUMB (35,568,418)

So Unigram is actually “close enough” to keep as a serious baseline row.

***

| Method                   | Impl          | Bundle                |   Size (bytes) |
| ------------------------ | ------------- | --------------------- | -------------: |
| sp_unigram_bytesafe_8192 | SentencePiece | sp.model + output.ids | **36,891,861** |

**train time is more than 10mins, just left it running

---

## Conclusion

SentencePiece was evaluated fairly and losslessly.

* It works (with bytesafe mapping).
* It is **not competitive as a pre compressor** in this context.
* It serves as a **tokenizer baseline**, not a compression baseline.
* Further SP tuning is unlikely to change conclusions without fundamentally different modeling.

**SentencePiece is therefore excluded from further compression-focused benchmarking.**

