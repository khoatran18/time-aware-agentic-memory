# `scripts/m2_timeline/`: M2 (Timeline, graph)

Dựng graph lý tưởng và bộ con câu timeline v9. Chấm và chạy cấu hình nằm ở `v9_eval/` (xem `v9_eval/README.md`).

## Mục lục

| File | Việc làm |
|---|---|
| `build_timeline_gold.py` | Dựng graph lý tưởng (oracle) và bộ câu hỏi cấu trúc của Cơ chế 2 từ chú thích TimeQA. Không gọi LLM. |
| `make_v9_graph_subset.py` | Tạo bộ con câu hỏi v9 (timeline) thuộc các trang đã có trong graph Neo4j. KHÔNG gọi LLM. |

## Tùy chọn từng script

### `build_timeline_gold.py`

Dựng graph lý tưởng (oracle) và bộ câu hỏi cấu trúc của Cơ chế 2 từ chú thích TimeQA. Không gọi LLM.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--subset` | 'real' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--predictions` | None | thư mục lần chạy truy xuất có predictions.jsonl của bộ con này |

### `make_v9_graph_subset.py`

Tạo bộ con câu hỏi v9 (timeline) thuộc các trang đã có trong graph Neo4j. KHÔNG gọi LLM.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--collection` | 'tam_chunks_dev_tune' | kho vector dùng để kiểm chunk có đủ |
| `--out` | str(ROOT / 'dataset/eval/v9_graph_subset.json') | đường dẫn file hoặc thư mục kết quả |
