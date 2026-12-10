# `scripts/data_prep/`: Dựng và kiểm dữ liệu

Tách tune/valid/test, dựng bộ con, kiểm câu hỏi, crawl lịch sử chỉnh sửa Wikipedia và các phép đo về chunk, thông tin cũ.

## Mục lục

| File | Việc làm |
|---|---|
| `analyze_revision_comments.py` | Đếm comment chỉnh sửa theo nhóm revert / fix nhiễu / fix ứng viên. |
| `audit_questions.py` | Kiểm lại bộ câu hỏi đã giữ (questions.final.jsonl) của một tập: thống kê + kiểm offline bằng code + kiểm MƠ HỒ bằng LLM (hy4). |
| `build_clean_questions.py` | Gộp mọi đợt câu hỏi đã qua kiểm LLM-trả-lời (*.final.jsonl) của một tập thành <prefix>.final.jsonl (bỏ trùng, sửa dấu vết token hóa 'XYZs' -> "XYZ's"). Sau đó chạy: |
| `crawl_wiki_revisions.py` | Crawl lịch sử chỉnh sửa Wikipedia (từ 2021) của các trang trong real_subset. |
| `extend_tune_with_real.py` | Bổ sung vào tập tune các câu của bộ data 400 câu (`real`) có trang không nằm trong valid và test_clean (decisions/08, ghi chú 22/10). |
| `make_eval_subset.py` | Dựng bộ câu hỏi con (mặc định: bộ local) từ TimeQA D/test và ghi ra JSON. Không gọi LLM. |
| `make_splits.py` | Tạo bộ con tune, valid và test sạch (decisions/08) từ TimeQA, ghi vào dataset/eval/. Không gọi LLM, không nạp kho. |
| `measure_chunk_matching.py` | So ba cách nhận biết phần văn bản đã đổi giữa hai phiên bản trang (dữ liệu đã crawl bằng crawl_wiki_revisions + measure_chunk_stability): |
| `measure_chunk_stability.py` | Đo tỉ lệ chunk giữ nguyên hash sau chỉnh sửa (chunk theo đoạn và chunk cố định 100 từ). |
| `measure_cross_page_overlap.py` | Đo: sự kiện (chủ thể + đáp án) của mỗi câu trong real_subset có được trang khác trong pages.jsonl nhắc lại không. |
| `measure_old_info_retention.py` | Đo: đáp án chuẩn của bộ eval (từ bản TimeQA ~2021) còn xuất hiện trong trang Wikipedia hiện tại không, tức tải lại cả trang (replace-all) có giữ được thông tin cũ hay không. Hai cách lấy văn bản hiện tại: |
| `verify_timeqa_chunking.py` | Kiểm chứng TimeQA chia chunk nội bộ trong đoạn: ghép chunk thành nhóm (nhóm = đoạn nếu quy tắc cắt 100 từ đúng), rồi so với đoạn thật của bản Wikipedia đầu 2021 (đã crawl): |

## Tùy chọn từng script

### `analyze_revision_comments.py`

Đếm comment chỉnh sửa theo nhóm revert / fix nhiễu / fix ứng viên.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `audit_questions.py`

Kiểm lại bộ câu hỏi đã giữ (questions.final.jsonl) của một tập: thống kê + kiểm offline bằng code + kiểm MƠ HỒ bằng LLM (hy4).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--workers` | 30 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--model` | 'hy4-flash-free' | tên model LLM |
| `--no-llm` | — |  (cờ bật/tắt) |
| `--prefix` | 'questions' | tên gốc các file (vd questions_A2) |

### `build_clean_questions.py`

Gộp mọi đợt câu hỏi đã qua kiểm LLM-trả-lời (*.final.jsonl) của một tập thành <prefix>.final.jsonl (bỏ trùng, sửa dấu vết token hóa 'XYZs' -> "XYZ's"). Sau đó chạy:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--prefix` | 'questions_v7' | tiền tố tên file câu hỏi |
| `--parts` | — | danh sách phần (file) cần gộp |

### `crawl_wiki_revisions.py`

Crawl lịch sử chỉnh sửa Wikipedia (từ 2021) của các trang trong real_subset.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `extend_tune_with_real.py`

Bổ sung vào tập tune các câu của bộ data 400 câu (`real`) có trang không nằm trong valid và test_clean (decisions/08, ghi chú 22/10).

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `make_eval_subset.py`

Dựng bộ câu hỏi con (mặc định: bộ local) từ TimeQA D/test và ghi ra JSON. Không gọi LLM.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--subset` | 'local' |  (chọn: PRESETS) |
| `--seed` | 42 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--dataset-dir` | str(ROOT / 'dataset' / 'full_dataset') | thư mục dữ liệu gốc |
| `--out` | None | mặc định dataset/eval/<subset>_subset.json |

### `make_splits.py`

Tạo bộ con tune, valid và test sạch (decisions/08) từ TimeQA, ghi vào dataset/eval/. Không gọi LLM, không nạp kho.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--per-domain` | 50 | số mẫu mỗi domain |
| `--max-per-page` | 5 | số câu tối đa của một domain lấy từ một trang |
| `--clean-exclude-seen-pages` | — | test sạch loại cả trang đã nằm trong real/local (nghiêm hơn, ít câu hơn); mặc định chỉ loại idx (cờ bật/tắt) |
| `--valid-mode` | 'pooled' | pooled: gộp D/train và D/test (cùng phân phối), test sạch cân bằng domain tối đa --test-per-domain câu (military, media_arts lấy từ D/train), tune cân bằng, valid là phần D còn lại bám relation của test; match-test: valid chỉ lấy D/train, bám phân bố relation của test_clean và phủ mọi relation của nó (domain không cân bằng); balanced: tune và valid cân bằng domain, bù C (chọn: ['pooled', 'match-test', 'balanced']) |
| `--test-per-domain` | 50 | chế độ pooled: số câu tối đa mỗi domain của test sạch |
| `--valid-size` | 400 | kích thước tập valid |
| `--seed` | 42 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--dataset-dir` | str(ROOT / 'dataset' / 'full_dataset') | thư mục dữ liệu gốc |
| `--out-dir` | str(ROOT / 'dataset' / 'eval') | thư mục kết quả |

### `measure_chunk_matching.py`

So ba cách nhận biết phần văn bản đã đổi giữa hai phiên bản trang (dữ liệu đã crawl bằng crawl_wiki_revisions + measure_chunk_stability):

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `measure_chunk_stability.py`

Đo tỉ lệ chunk giữ nguyên hash sau chỉnh sửa (chunk theo đoạn và chunk cố định 100 từ).

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `measure_cross_page_overlap.py`

Đo: sự kiện (chủ thể + đáp án) của mỗi câu trong real_subset có được trang khác trong pages.jsonl nhắc lại không.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `measure_old_info_retention.py`

Đo: đáp án chuẩn của bộ eval (từ bản TimeQA ~2021) còn xuất hiện trong trang Wikipedia hiện tại không, tức tải lại cả trang (replace-all) có giữ được thông tin cũ hay không. Hai cách lấy văn bản hiện tại:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `verify_timeqa_chunking.py`

Kiểm chứng TimeQA chia chunk nội bộ trong đoạn: ghép chunk thành nhóm (nhóm = đoạn nếu quy tắc cắt 100 từ đúng), rồi so với đoạn thật của bản Wikipedia đầu 2021 (đã crawl):

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.
