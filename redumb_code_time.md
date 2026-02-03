
### linear, non parallel, non chunked reference for enwik8 dataset on consumer gaming pc AMD ryzen7

| method         | impl | bundle (minimal)       | gzip_lvl | gz_size_MB | enc_MB_s | dec_MB_s | lossless |
| -------------- | ---- | ---------------------- | -------- | ---------- | -------- | -------- | -------- |
| tiktoken_lossy | py/C | model.bin + tokens.u32 | 9        | ~35.1      | ~7.3     | ~15.7    | ✅        |
| dumb_v1_raw    | py   | dict.txt + output.txt  | 9        | ~35.6      | ~6.2     | ~11.5    | ✅        |
| redumb_chunked | rust | dicts + encodings      | 9        | ~35.3      | **16.9** | **71.2** | ✅        |
