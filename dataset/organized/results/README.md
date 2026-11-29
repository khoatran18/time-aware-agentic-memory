# results: kết quả chuẩn Cơ chế 1 (prompt cuối `m1_v4`)

Sinh bằng `python scripts/organize_results.py [valid|test_clean|tune]` (không gọi LLM). Chi tiết quy hoạch: `docs/process/12_DATA_LAYOUT.md`.

- `<tập>/<hệ>.jsonl`: mỗi dòng một câu (`tune` 595, `valid` 397 pipeline / 399 agent, `test_clean` 400): `id`, `question`, `targets`, `answer`, `refused`, `part`, `em`, `f1`, `contains`, `judge` (nhãn đầy đủ của GLM: `verdict`, `matches_gold`, `grounded`, `gold_in_passages`, `refusal_quality`, `label_issue`...); agent thêm `steps`, `tool_calls`, token; pipeline thêm `context_ids`, `cited`. Hệ: P1..P10, A1..A5.
- `<tập>/manifest.json`: thư mục `output/` và thư mục judge đã dùng cho từng phần, kèm `prompt` đọc từ `metrics.json`/`run_meta.json`.
- `<tập>/summary.md`: bảng tổng hợp (điểm luật + judge), cùng số với `docs/eval/14`, `15`, `16`. `summary_check.json`: EM, strict, lenient tính lại từ file jsonl.
- `judge_check/`: kiểm judge bằng đọc tay 100 câu (`check100.md`, `blind*.md`, nhãn GLM và Claude); `opencode_vs_surplus_10/`: phép kiểm 10 câu.
- Chi phí, token, thời gian: không xuất ở đây (bảng cũ chỉ phủ 200 câu `tune`); số của `valid`, `test_clean` ở `docs/eval/15` và `16` mục chi phí; từng lần gọi ở `output/<thư mục>/llm_calls.jsonl` (thư mục ghi trong `manifest.json`).

Lưu ý đọc cấu hình: `config.resolved.yaml` của thư mục truy xuất chỉ ghi giá trị trong YAML, **không** ghi các cờ dòng lệnh (`--time-mode`, `--decay-from`), nên không dùng nó để kiểm `range`/`end`. Cấu hình thật nằm ở lệnh gọi trong `local/scripts/run_{rest2,valid,test}.py` (ép `range`, `end`, top-5) và `pm_retrieval.py` (P6r, P10r của 200 câu đầu `tune`).
