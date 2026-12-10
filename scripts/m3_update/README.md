# `scripts/m3_update/`: M3 bản gốc (cập nhật / xung đột trên bản quá khứ mô phỏng)

Pilot cơ chế 3: chọn chỗ sửa, dựng trạng thái graph cũ, các hệ cập nhật (diff-replace, window-replace, LLM quyết định), sinh bản quá khứ và câu hỏi, chấm. Các script `m3_*` import lẫn nhau cùng thư mục.

## Mục lục

| File | Việc làm |
|---|---|
| `m3_action_check.py` | Cơ chế 3: kiểm quyết định của LLM theo quy tắc hành động (không gọi LLM). C: có invalidate và add | E: có mốc phase end hoặc close | F: có add | A: không invalidate/close/add. Thêm: |
| `m3_agent_by_group.py` | Cơ chế 3: exact của agent theo nhóm câu (đích / cùng chunk / cùng trang) và theo loại chỗ sửa (C/E/F/A). KHÔNG gọi LLM. |
| `m3_agent_tool_usage.py` | Phân tích agent đầy đủ công cụ trên câu mech3: agent có dùng graph (timeline) không, hay trả lời từ văn bản/vector? Dùng: m3_agent_tool_usage.py <tên>=<thư mục output> ... (chấm bằng m3_mech3_score.match; |
| `m3_build_old.py` | Cơ chế 3, pilot: dựng trạng thái graph CŨ cho các trang đã chọn (`m3_select_pilot.py` -> m3_state/<tập>/pilot.json). |
| `m3_diff.py` | Cơ chế 3, bước 1 (diff chunk): với mỗi chỗ sửa của pilot, lấy chunk bản cũ (@past) và bản mới, tách câu và so sánh. Không gọi LLM, không đụng kho. Ghi dataset/organized/m3_state/<tập>/diff.json. |
| `m3_diff_replace.py` | Cơ chế 3, hệ Diff-replace: bắt đầu từ trạng thái CŨ (m3_state/<tập>/old), chỉ trích lại chunk đổi của bản mới. |
| `m3_fixed_by_group.py` | Tách kết quả f/f′/f″ (v9_fixed_eval) theo nhóm câu (đích/cùng chunk/cùng trang) và loại sửa (C/E/F/A). Dùng: m3_fixed_by_group.py <tên>=<thư mục output> ... (subset: m3_state/tune/subset.json) |
| `m3_fixed_mech3.py` | Cơ chế 3: cấu hình cố định (không agent) đọc câu hỏi mech3. Một lượt LLM mỗi (câu, biến thể). |
| `m3_llm_update.py` | Cơ chế 3, hệ "LLM quyết định": một lượt LLM mỗi chỗ sửa (prompt trong m3_update_prompt.py), mã kiểm, rồi áp lên nút cũ. |
| `m3_make_subsets.py` | Cơ chế 3: dựng bộ câu hỏi và danh sách trang cho một trạng thái (m3_state*/<tập>/pilot.json). Không gọi LLM. Ghi trong m3_state*/<tập>/: |
| `m3_mech3_questions.py` | Câu hỏi riêng cho cơ chế 3 (questions/mech3/tune) của các chỗ sửa trong pilot -> subset cho run_agent_search.py. Dùng: |
| `m3_mech3_score.py` | Chấm câu mech3 của agent bằng luật có sẵn (validate_past_questions.match, không gọi LLM). Dùng: m3_mech3_score.py <thư mục output> ... |
| `m3_select_pilot.py` | Cơ chế 3, pilot: chọn chỗ sửa của tune, dựng cửa sổ ingest và nhóm câu hỏi cơ chế 2. Không gọi LLM, không đụng kho. |
| `m3_state_metrics.py` | Cơ chế 3: chỉ số trạng thái (không gọi LLM) cho các hệ cập nhật, theo từng chỗ sửa của pilot. |
| `m3_update_prompt.py` | Cơ chế 3, hệ "LLM quyết định": prompt cập nhật, dựng đầu vào (nút cũ mức 2) và kiểm đầu ra bằng mã. KHÔNG gọi LLM trong file này. |
| `m3_window_replace.py` | Cơ chế 3, hệ Window-replace: từ trạng thái CŨ (m3_state/<tập>/old), thay mốc của cả cửa sổ 8 chunk bằng mốc trích bản mới. |
| `make_past.py` | Sinh bản quá khứ (mô phỏng) của một số chunk để thử Cơ chế 3. Thiết kế: docs/decisions/16_MECH3_PAST_VERSION_DESIGN.md. |
| `make_past_questions.py` | Sinh câu hỏi riêng cho các chỗ sửa của bản quá khứ (Cơ chế 3). Thiết kế: docs/decisions/16_MECH3_PAST_VERSION_DESIGN.md. |
| `regen_e_pilot.py` | Thử sinh lại E (siết): câu bản cũ phải NÊU RÕ còn tiếp diễn, và năm kết thúc không còn ở bất kỳ đâu trong chunk (kiểm mức chunk). Thử trên N chỗ E của tập đã có; |
| `validate_past_questions.py` | Kiểm độc lập câu hỏi của chỗ sửa bằng cách cho LLM (hy4) TRẢ LỜI chúng, đáp án so với gold bằng code. Mỗi chỗ sửa 3 lần gọi (tất cả câu hỏi của chỗ sửa gộp một lần): real : |

## Tùy chọn từng script

### `m3_action_check.py`

Cơ chế 3: kiểm quyết định của LLM theo quy tắc hành động (không gọi LLM). C: có invalidate và add | E: có mốc phase end hoặc close | F: có add | A: không invalidate/close/add. Thêm:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_agent_by_group.py`

Cơ chế 3: exact của agent theo nhóm câu (đích / cùng chunk / cùng trang) và theo loại chỗ sửa (C/E/F/A). KHÔNG gọi LLM.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_agent_tool_usage.py`

Phân tích agent đầy đủ công cụ trên câu mech3: agent có dùng graph (timeline) không, hay trả lời từ văn bản/vector? Dùng: m3_agent_tool_usage.py <tên>=<thư mục output> ... (chấm bằng m3_mech3_score.match;

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_build_old.py`

Cơ chế 3, pilot: dựng trạng thái graph CŨ cho các trang đã chọn (`m3_select_pilot.py` -> m3_state/<tập>/pilot.json).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `step` | — | extract/finish gọi LLM; load ghi Neo4j m3 (chọn: ['inputs', 'plan', 'selftest', 'extract', 'finish', 'load']) |
| `--neo4j-url` | 'bolt://127.0.0.1:7688' | địa chỉ bolt của Neo4j |
| `--set` | 'tune' | tập câu hỏi cần chạy |

### `m3_diff.py`

Cơ chế 3, bước 1 (diff chunk): với mỗi chỗ sửa của pilot, lấy chunk bản cũ (@past) và bản mới, tách câu và so sánh. Không gọi LLM, không đụng kho. Ghi dataset/organized/m3_state/<tập>/diff.json.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--set` | 'tune' | tập câu hỏi cần chạy |

### `m3_diff_replace.py`

Cơ chế 3, hệ Diff-replace: bắt đầu từ trạng thái CŨ (m3_state/<tập>/old), chỉ trích lại chunk đổi của bản mới.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `step` | — |  (chọn: ['plan', 'extract', 'finish', 'load']) |
| `--neo4j-url` | 'bolt://127.0.0.1:7688' | địa chỉ bolt của Neo4j |
| `--set` | S0 | tập câu hỏi cần chạy |

### `m3_fixed_by_group.py`

Tách kết quả f/f′/f″ (v9_fixed_eval) theo nhóm câu (đích/cùng chunk/cùng trang) và loại sửa (C/E/F/A). Dùng: m3_fixed_by_group.py <tên>=<thư mục output> ... (subset: m3_state/tune/subset.json)

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_fixed_mech3.py`

Cơ chế 3: cấu hình cố định (không agent) đọc câu hỏi mech3. Một lượt LLM mỗi (câu, biến thể).

Điều khiển bằng biến môi trường (không có tùy chọn `--`): `VARIANTS` (`vec`, `graph`, `graph_tb`, `graph_tt`, hoặc **`chunk<K>` như `chunk10`, `chunk15`**: chỉ vector, hybrid dense + BM25 RRF top-K chunk thô, không graph, không Neo4j, dòng `[i] ngày | text chunk`, giữ chunk của trang được bỏ phiếu), `SUBSET`, `ALLOWED_PAGES_FILE`, `M3_SET`, `M3_STATE_NAME`, `WORKERS`, `LIMIT`, `DRY=1` (chỉ truy xuất), `THINKING=off`, `CACHE_DIR`, `LLM_PROFILE` (mặc định `opencode_deepseek_flash`).

### `m3_llm_update.py`

Cơ chế 3, hệ "LLM quyết định": một lượt LLM mỗi chỗ sửa (prompt trong m3_update_prompt.py), mã kiểm, rồi áp lên nút cũ.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `step` | — |  (chọn: ['run', 'load']) |
| `--neo4j-url` | 'bolt://127.0.0.1:7688' | địa chỉ bolt của Neo4j |
| `--edits` | 'all' | edit_id cách nhau dấu phẩy, hoặc all |
| `--set` | 'tune' | tập câu hỏi cần chạy |
| `--dedup` | — | bước 3 đầy đủ: gộp cặp bằng LLM giữa mốc add và nút cũ (cache m3_pair_nothink) (cờ bật/tắt) |

### `m3_make_subsets.py`

Cơ chế 3: dựng bộ câu hỏi và danh sách trang cho một trạng thái (m3_state*/<tập>/pilot.json). Không gọi LLM. Ghi trong m3_state*/<tập>/:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--set` | 'tune' | tập câu hỏi cần chạy |

### `m3_mech3_questions.py`

Câu hỏi riêng cho cơ chế 3 (questions/mech3/tune) của các chỗ sửa trong pilot -> subset cho run_agent_search.py. Dùng:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_mech3_score.py`

Chấm câu mech3 của agent bằng luật có sẵn (validate_past_questions.match, không gọi LLM). Dùng: m3_mech3_score.py <thư mục output> ...

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `m3_select_pilot.py`

Cơ chế 3, pilot: chọn chỗ sửa của tune, dựng cửa sổ ingest và nhóm câu hỏi cơ chế 2. Không gọi LLM, không đụng kho.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--set` | 'tune' | tập câu hỏi cần chạy |
| `--per-type` | 5 | số mẫu mỗi loại |
| `--seed` | 20261121 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--any-edit` | — | không đòi câu cơ chế 2 đích (chỉ để đo trạng thái và chi phí cập nhật; nhóm câu để trống nếu trang không có câu) (cờ bật/tắt) |
| `--exclude-state` | '' | tên thư mục m3_state có pilot.json (và mục excluded): các trang đó không được chọn lại (đợt mở rộng) |

### `m3_state_metrics.py`

Cơ chế 3: chỉ số trạng thái (không gọi LLM) cho các hệ cập nhật, theo từng chỗ sửa của pilot.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `systems` | ['old', 'window_replace', 'diff_replace'] | các hệ cần chạy (đối số vị trí) |
| `--set` | 'tune' | tập câu hỏi cần chạy |
| `-v` | — | in từng chỗ sửa (cờ bật/tắt) |

### `m3_update_prompt.py`

Cơ chế 3, hệ "LLM quyết định": prompt cập nhật, dựng đầu vào (nút cũ mức 2) và kiểm đầu ra bằng mã. KHÔNG gọi LLM trong file này.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `cmd` | — |  (chọn: ['show', 'sizes']) |
| `edit_id` | — | id chỗ sửa (đối số vị trí) |
| `--set` | 'tune' | tập câu hỏi cần chạy |

### `m3_window_replace.py`

Cơ chế 3, hệ Window-replace: từ trạng thái CŨ (m3_state/<tập>/old), thay mốc của cả cửa sổ 8 chunk bằng mốc trích bản mới.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `step` | — |  (chọn: ['run', 'load']) |
| `--neo4j-url` | 'bolt://127.0.0.1:7688' | địa chỉ bolt của Neo4j |
| `--set` | 'tune' | tập câu hỏi cần chạy |

### `make_past.py`

Sinh bản quá khứ (mô phỏng) của một số chunk để thử Cơ chế 3. Thiết kế: docs/decisions/16_MECH3_PAST_VERSION_DESIGN.md.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--n` | 202 | tổng số chỗ sửa |
| `--page-frac` | 0.5 | tỉ lệ trang bị đổi |
| `--per-page` | 2 | số mẫu mỗi trang |
| `--seed` | 1 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--dry` | — |  (cờ bật/tắt) |
| `--model` | 'hy4-flash-free' | tên model LLM |
| `--out` | None | đường dẫn file hoặc thư mục kết quả |
| `--redo` | — | kiểm lại offline edits.jsonl bằng luật mới, gọi lại LLM chỉ cho chỗ E hỏng (cờ bật/tắt) |
| `--swap` | '' | với --redo: edit_id (phẩy) bắt buộc thay bằng ứng viên khác thay vì thử lại |
| `--accept` | '' | với --redo: edit_id (phẩy) đã đọc tay, miễn lỗi over_edit (cắt đúng phần sau mốc kết thúc) |
| `--regen-e` | — | với --redo: sinh lại mọi chỗ E bằng prompt E mới (nêu rõ còn tiếp diễn) + kiểm mức chunk; cache riêng pastgen_e2_<model> (cờ bật/tắt) |
| `--from-current` | — | với --redo: lấy edits.jsonl hiện tại làm gốc (lưu bản sao edits_prev.jsonl) thay vì bản lượt đầu (cờ bật/tắt) |
| `--no-llm` | — | với --redo: chỉ kiểm offline, không gọi LLM (cờ bật/tắt) |

### `make_past_questions.py`

Sinh câu hỏi riêng cho các chỗ sửa của bản quá khứ (Cơ chế 3). Thiết kế: docs/decisions/16_MECH3_PAST_VERSION_DESIGN.md.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--n` | 20 | số chỗ sửa (cân bằng theo loại); 0 = tất cả |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--model` | 'hy4-flash-free' | tên model LLM |
| `--out` | None | đường dẫn file hoặc thư mục kết quả |
| `--types` | 'CEFA' | chỉ sinh cho các loại này (vd A) |

### `regen_e_pilot.py`

Thử sinh lại E (siết): câu bản cũ phải NÊU RÕ còn tiếp diễn, và năm kết thúc không còn ở bất kỳ đâu trong chunk (kiểm mức chunk). Thử trên N chỗ E của tập đã có;

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--n` | 20 | số mẫu/phần tử |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--model` | 'hy4-flash-free' | tên model LLM |

### `validate_past_questions.py`

Kiểm độc lập câu hỏi của chỗ sửa bằng cách cho LLM (hy4) TRẢ LỜI chúng, đáp án so với gold bằng code. Mỗi chỗ sửa 3 lần gọi (tất cả câu hỏi của chỗ sửa gộp một lần): real :

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'tune' | tập tune/valid/test |
| `--in` | 'questions_pilot.jsonl' | file đầu vào |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--model` | 'hy4-flash-free' | tên model LLM |
