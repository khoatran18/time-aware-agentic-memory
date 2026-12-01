# Time-Aware Agentic Memory

Luận văn tốt nghiệp (HUST, DATN): bộ nhớ agent nhận biết thời gian (truy xuất theo thời điểm, tóm tắt dòng thời gian, xử lý mâu thuẫn). Tài liệu bằng tiếng Việt.

- Phạm vi và thiết kế: `docs/scope/`, `docs/design/`. Kết quả đo Cơ chế 1: `docs/eval/14`, `15`, `16`.
- Mã: `src/tam/`, `scripts/`, `tests/`. Cấu hình: `configs/`.

## Dữ liệu không nằm trong repo

`dataset/`, `output/`, `data/`, `local/` bị gitignore. Dữ liệu đã quy hoạch (câu hỏi, chunk, graph, kết quả, dấu vết) phải **tải từ Hugging Face** (hai bộ `tam-bench` và `tam-runs`, **chưa đăng**; tên thật và lệnh tải ở [`docs/process/12_DATA_LAYOUT.md`](docs/process/12_DATA_LAYOUT.md) mục 0). Bố cục dữ liệu và bản chuẩn của từng kết quả cũng ở file đó.
