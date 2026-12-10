# scripts/m2_timeline/v9_eval

Bộ chấm và các script đo câu timeline v9 (bản chính; bản cũ ở `local/` bị gitignore). Mỗi script làm gì, lệnh đã chạy và nơi lưu kết quả: `docs/eval/11_REPRODUCE_V9_RUNS.md`.

`v9_chunk_eval.py` đọc thêm biến môi trường `LLM_PROFILE` (mặc định `opencode_deepseek_flash`) và `CACHE_DIR` (mặc định `data/llm_cache/chunk_eval[_nothink]`), cùng `VARIANTS`, `K`, `WORKERS`, `LIMIT`, `SUBSET`, `COLLECTION`, `THINKING=off`.
