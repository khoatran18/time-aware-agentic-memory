# `scripts/ect_extra_m2/`: M2 extra (ECT-QA, hai bộ t3/t4)

Ingest transcript thành sự kiện, truy xuất, trả lời, agent (có chỉ mục và chỉ text), judge. Chọn bộ bằng biến môi trường `ECT_PROFILE` (t3 mặc định, t4 = 480 bài). `ingest_v10.md` là ghi chú ingest.

## Mục lục

| File | Việc làm |
|---|---|
| `agent_run.py` | Agent M2 trên ECT-QA Bảng III (tune trên 50 câu cũ): AgentLoop + công cụ search_events / timeline / coverage (agent_tools.py), chấm bằng judge j2 như pipeline. |
| `agent_text_tools.py` | Công cụ cho agent M2 CHỈ TEXT trên ECT-QA (không vector, không graph, không sự kiện đã trích): đọc thẳng transcript. |
| `agent_tools.py` | Công cụ cho agent M2 trên ECT-QA (Qdrant + Neo4j của pipeline M2). Ba công cụ, mô tả có sẵn mã công ty, định dạng kỳ, id sự kiện để agent khỏi phải dò. search_events : |
| `answer_run.py` | Chạy đủ pipeline M2 trên Bảng III (656 câu): khớp công ty -> profiler -> truy xuất (Qdrant + Neo4j) -> trả lời -> chấm; đo đủ metric. |
| `answer_tune.py` | Tune prompt trả lời (M2, ECT-QA Bảng III): retrieval -> LLM trả lời -> LLM chấm (correct/incorrect/refusal) trên một nhóm câu có hồ sơ profiler. |
| `build_index.py` | Dựng chỉ mục sự kiện ECT-QA (Cơ chế 2): đọc events_pf.json của Bảng III (`t3_old`) và IV (`t4_new`), nhúng, nạp Qdrant và Neo4j. |
| `company_extract.py` | Trích tên công ty từ câu hỏi bằng LLM (không danh mục, không bí danh, không mã quy tắc), rồi so khớp với tên công ty trong metadata của kho Qdrant. |
| `company_match.py` | Khớp tên công ty trong câu hỏi bằng mã (không LLM). Bí danh = tên đầy đủ, tên bỏ hậu tố pháp lý, từ đầu đặc trưng (>=5 ký tự, duy nhất). Khớp nguyên từ, ưu tiên bí danh dài nhất. |
| `ect_cfg.py` | Cấu hình kho cho ECT-QA M2, chọn bằng biến môi trường ECT_PROFILE (mặc định t3 = Bảng III, giữ nguyên hành vi cũ; t4 = Bảng IV). t3: |
| `ect_schema.py` | Schema sự kiện ECT-QA và bước hậu xử lý sau LLM (grounding, ESG, bỏ trùng). Sao từ ingest_trial10.py (bản chốt v10), tách khỏi mã chạy. |
| `ect_split.py` | Tách transcript theo KHỐI phát biểu ("Tên / -- / Chức danh / lời nói", cả khối Operator), gộp các khối liền nhau đến ~target token. |
| `ect_split_run.py` | Chạy tách khối (cộng dồn đến --min-tokens) cho một danh sách bài; ghi `local/ect_trial/out_<tag>.json` cùng dạng `out_v10.json` (dùng được với recall.py và postfilter.py <tag>). |
| `freqpen_trial.py` | Thử `frequency_penalty` nhỏ trên các đầu vào đã bị model lặp đến hết token (finish_reason=length). Một lần chạy mỗi đầu vào, cache riêng data/llm_cache/ect_freqpen_<giá trị>/. |
| `ingest_ect.py` | Ingest ECT-QA thành sự kiện (prompt `ingest_extra_m2`, một transcript = một lần gọi LLM, độc lập nhau), nhiều luồng song song. |
| `ingest_trial10.py` | Ingest thử ECT-QA: mỗi transcript (1 công ty x 1 quý) -> danh sách sự kiện theo 10 track + khóa chỉ số. Cache riêng, Flex, một lần. Chạy từ gốc repo: set -a; . ./.env; set +a; |
| `make_profiles_cm.py` | Dựng profile mới (công ty do LLM trích, so khớp metadata) cho các thư mục kết quả cũ, và liệt kê câu có profile công ty SAI (chỉ những câu này phải chạy lại). |
| `postfilter.py` | Lọc sau ingest (mã thuần, không gọi LLM). |
| `profile_track_check.py` | So track dự đoán (local/profiler/last_run.json) với track của event trong kho khớp evidence vàng (độ trùng token >= 0,6), chỉ câu có evidence. python scripts/ect_extra_m2/profile_track_check.py [run.json] |
| `profile_tune.py` | Chạy profiler (câu hỏi -> cửa sổ quý + track mềm) trên nhóm tune 50 câu rồi đo: cửa sổ phủ hết quý bằng chứng chưa, bề rộng cửa sổ, track. |
| `rebuild_from_raw.py` | Dựng lại kết quả các bài `split`/`split_partial` từ phản hồi thô đã có (output/*/llm_raw.jsonl), KHÔNG gọi LLM. |
| `recall.py` | Đo độ sót: câu evidence chuẩn trong file câu hỏi (cho các transcript đã ingest) có được sự kiện đã trích phủ không. Không gọi API. |
| `rejudge.py` | Chấm lại các câu trả lời đã có (k<K>.jsonl) bằng judge kiểu paper (từng yếu tố của câu trả lời): không chạy lại truy xuất hay trả lời. |
| `retrieve.py` | Truy xuất sự kiện ECT-QA cho Cơ chế 2: Qdrant (lọc cứng công ty + cửa sổ, cosine, thưởng track mềm) -> Neo4j (đi theo [TIẾP_THEO] để phủ các quý) -> danh sách sự kiện theo ngân sách token. Không từ chối sớm: |
| `retrieve_eval.py` | Đo truy xuất: recall của sự kiện vàng (bằng chứng vàng ghép với event_id, độ trùng token >= 0,6 theo câu ngắn hơn) trong tập trước và sau mở rộng graph, số sự kiện và token cuối. |
| `salvage.py` | Cứu phần JSON hoàn chỉnh từ phản hồi bị cắt (finish_reason=length) trong llm_raw.jsonl. Không gọi LLM. |

## Tùy chọn từng script

### `agent_run.py`

Agent M2 trên ECT-QA Bảng III (tune trên 50 câu cũ): AgentLoop + công cụ search_events / timeline / coverage (agent_tools.py), chấm bằng judge j2 như pipeline.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--tag` | — | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--idx` | 'local/profiler/tune50_idx.json' | chọn câu theo chỉ số (số, khoảng, hoặc `all`) |
| `--prompt` | 'extra_m2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--max-steps` | 8 | số bước tối đa của agent |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--limit` | — | chỉ chạy N phần tử đầu (thử nhanh) |
| `--profile` | 'surplus_gpt_4o_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--retries` | 8 | số lần thử lại khi gọi LLM lỗi |
| `--text` | — | agent CHỈ TEXT: đọc thẳng transcript (agent_text_tools.TextTools: list_files, grep, read_file), không vector, không graph; dùng --prompt extra_m2_text (t3) hoặc extra_m2_text_t4 (t4) (cờ bật/tắt) |
| `--no-timeline` | — | ablation: bỏ công cụ timeline (dùng kèm --prompt extra_m2_v3_notimeline) (cờ bật/tắt) |

### `agent_text_tools.py`

Công cụ cho agent M2 CHỈ TEXT trên ECT-QA (không vector, không graph, không sự kiện đã trích): đọc thẳng transcript.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `agent_tools.py`

Công cụ cho agent M2 trên ECT-QA (Qdrant + Neo4j của pipeline M2). Ba công cụ, mô tả có sẵn mã công ty, định dạng kỳ, id sự kiện để agent khỏi phải dò. search_events :

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `answer_run.py`

Chạy đủ pipeline M2 trên Bảng III (656 câu): khớp công ty -> profiler -> truy xuất (Qdrant + Neo4j) -> trả lời -> chấm; đo đủ metric.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--stage` | — |  (chọn: ['profile', 'answer']) |
| `--k` | 5 | số kết quả lấy (top-K) |
| `--tag` | 't3_old' | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--merge-from` | — | tag cũ: câu KHÔNG nằm trong --idx lấy nguyên dòng kết quả cũ (không gọi API), để summary đủ cả tập |
| `--workers` | 16 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 8 | số lần thử lại khi gọi LLM lỗi |
| `--idx` | — | file JSON liệt kê chỉ số câu cần chạy (mặc định: cả 656) |
| `--no-graph` | — | ablation: bỏ bước mở rộng [TIẾP_THEO] của Neo4j, giữ vector + bộ lọc (cờ bật/tắt) |
| `--limit` | — | chỉ chạy N phần tử đầu (thử nhanh) |
| `--budget` | 12000 | ngân sách (token/lần gọi) tối đa |

### `answer_tune.py`

Tune prompt trả lời (M2, ECT-QA Bảng III): retrieval -> LLM trả lời -> LLM chấm (correct/incorrect/refusal) trên một nhóm câu có hồ sơ profiler.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--idx` | 'local/profiler/tune50_idx.json' | chọn câu theo chỉ số (số, khoảng, hoặc `all`) |
| `--profiles` | 'local/profiler/profiles91.json' | danh sách profile LLM (trong `configs/config.dev.yaml`) |
| `--k` | 5 | số kết quả lấy (top-K) |
| `--prompt` | 'answer_extra_m2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--judge` | 'judge_extra_m2' | role/profile judge |
| `--tag` | 'a1' | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--expand-track` | — |  (cờ bật/tắt) |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--show` | 40 | số dòng hiển thị |

### `build_index.py`

Dựng chỉ mục sự kiện ECT-QA (Cơ chế 2): đọc events_pf.json của Bảng III (`t3_old`) và IV (`t4_new`), nhúng, nạp Qdrant và Neo4j.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--tags` | None | mặc định theo ECT_PROFILE (t3: t3_old; t4: t3_old t4_new) |
| `--stage` | [] |  (chọn: ['embed', 'qdrant', 'neo4j']) |
| `--collection` | COLLECTION | tên collection Qdrant |
| `--profile` | 'openai_small_surplus' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--dry-run` | — |  (cờ bật/tắt) |
| `--limit` | — | chỉ lấy N sự kiện đầu (thử nhỏ) |

### `company_extract.py`

Trích tên công ty từ câu hỏi bằng LLM (không danh mục, không bí danh, không mã quy tắc), rồi so khớp với tên công ty trong metadata của kho Qdrant.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--prompt` | 'company_extract_m2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--idx` | — | chọn câu theo chỉ số (số, khoảng, hoặc `all`) |
| `--tag` | — | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 4 | số lần thử lại khi gọi LLM lỗi |

### `company_match.py`

Khớp tên công ty trong câu hỏi bằng mã (không LLM). Bí danh = tên đầy đủ, tên bỏ hậu tố pháp lý, từ đầu đặc trưng (>=5 ký tự, duy nhất). Khớp nguyên từ, ưu tiên bí danh dài nhất.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `ect_cfg.py`

Cấu hình kho cho ECT-QA M2, chọn bằng biến môi trường ECT_PROFILE (mặc định t3 = Bảng III, giữ nguyên hành vi cũ; t4 = Bảng IV). t3:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `ect_schema.py`

Schema sự kiện ECT-QA và bước hậu xử lý sau LLM (grounding, ESG, bỏ trùng). Sao từ ingest_trial10.py (bản chốt v10), tách khỏi mã chạy.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `ect_split.py`

Tách transcript theo KHỐI phát biểu ("Tên / -- / Chức danh / lời nói", cả khối Operator), gộp các khối liền nhau đến ~target token.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `name` | — | tên (đối số vị trí) |
| `--target` | 1500 | collection/đích ghi |
| `--dry-run` | — |  (cờ bật/tắt) |
| `--per-block` | — | mỗi khối một lần gọi, không gộp (cờ bật/tắt) |

### `ect_split_run.py`

Chạy tách khối (cộng dồn đến --min-tokens) cho một danh sách bài; ghi `local/ect_trial/out_<tag>.json` cùng dạng `out_v10.json` (dùng được với recall.py và postfilter.py <tag>).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `tag` | — | nhãn lần chạy (đối số vị trí) |
| `names` | — | tên cần xử lý (đối số vị trí) |
| `--min-tokens` | 600 | số token tối thiểu |
| `--workers` | 12 | số luồng song song (quy ước dự án: tổng ~20 luồng) |

### `freqpen_trial.py`

Thử `frequency_penalty` nhỏ trên các đầu vào đã bị model lặp đến hết token (finish_reason=length). Một lần chạy mỗi đầu vào, cache riêng data/llm_cache/ect_freqpen_<giá trị>/.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `ingest_ect.py`

Ingest ECT-QA thành sự kiện (prompt `ingest_extra_m2`, một transcript = một lần gọi LLM, độc lập nhau), nhiều luồng song song.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | 'old' | old = Bảng III (384 bài); new = 96 bài thêm của Bảng IV (chọn: ['old', 'new', 'all']) |
| `--only` | — | glob theo tên bài, vd 'energy-EOG-*' |
| `--limit` | — | chỉ chạy N phần tử đầu (thử nhanh) |
| `--workers` | 20 | tổng luồng song song (quy ước 20; không chạy hai tiến trình cùng lúc) |
| `--profile` | 'surplus_gemini_25_flash_lite_flex' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--prompt` | 'ingest_extra_m2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--cache` | 'ect_trial_v10' | thư mục con của data/llm_cache; mặc định dùng lại cache lần thử v10 (cùng prompt, model, định dạng tin nhắn) |
| `--tag` | 't3_old' | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--out` | — | mặc định local/ect_ingest/<tag> |
| `--max-rounds` | 6 | số vòng gọi lại khi lỗi hạ tầng (Flex 400/503...); chờ 30, 60, 90... giây giữa các vòng |
| `--retry-failed` | — |  (cờ bật/tắt) |
| `--dry-run` | — | không gọi LLM: chỉ báo số bài, số trúng cache, ước lượng (cờ bật/tắt) |
| `--max-tokens` | 16000 | giới hạn token đầu ra |
| `--no-split` | — | tắt đường lui tách khối (cờ bật/tắt) |
| `--split-min-tokens` | 600 | số token tối thiểu khi tách |
| `--split-cache` | 'ect_split_v10' | cache của các phần tách (cùng định dạng tin nhắn 'Part i of n') |

### `ingest_trial10.py`

Ingest thử ECT-QA: mỗi transcript (1 công ty x 1 quý) -> danh sách sự kiện theo 10 track + khóa chỉ số. Cache riêng, Flex, một lần. Chạy từ gốc repo: set -a; . ./.env; set +a;

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `make_profiles_cm.py`

Dựng profile mới (công ty do LLM trích, so khớp metadata) cho các thư mục kết quả cũ, và liệt kê câu có profile công ty SAI (chỉ những câu này phải chạy lại).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--stage2` | — |  (cờ bật/tắt) |

### `postfilter.py`

Lọc sau ingest (mã thuần, không gọi LLM).

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `profile_track_check.py`

So track dự đoán (local/profiler/last_run.json) với track của event trong kho khớp evidence vàng (độ trùng token >= 0,6), chỉ câu có evidence. python scripts/ect_extra_m2/profile_track_check.py [run.json]

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `profile_tune.py`

Chạy profiler (câu hỏi -> cửa sổ quý + track mềm) trên nhóm tune 50 câu rồi đo: cửa sổ phủ hết quý bằng chứng chưa, bề rộng cửa sổ, track.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--prompt` | 'profiler_extra_m2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--idx` | 'local/profiler/tune50_idx.json' | chọn câu theo chỉ số (số, khoảng, hoặc `all`) |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |

### `rebuild_from_raw.py`

Dựng lại kết quả các bài `split`/`split_partial` từ phản hồi thô đã có (output/*/llm_raw.jsonl), KHÔNG gọi LLM.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--tag` | 't3_old' | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--dry-run` | — |  (cờ bật/tắt) |

### `recall.py`

Đo độ sót: câu evidence chuẩn trong file câu hỏi (cho các transcript đã ingest) có được sự kiện đã trích phủ không. Không gọi API.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `rejudge.py`

Chấm lại các câu trả lời đã có (k<K>.jsonl) bằng judge kiểu paper (từng yếu tố của câu trả lời): không chạy lại truy xuất hay trả lời.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--k` | — | số kết quả lấy (top-K) |
| `--tag` | 't3_old' | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--workers` | 16 | số luồng song song (quy ước dự án: tổng ~20 luồng) |

### `retrieve.py`

Truy xuất sự kiện ECT-QA cho Cơ chế 2: Qdrant (lọc cứng công ty + cửa sổ, cosine, thưởng track mềm) -> Neo4j (đi theo [TIẾP_THEO] để phủ các quý) -> danh sách sự kiện theo ngân sách token. Không từ chối sớm:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `retrieve_eval.py`

Đo truy xuất: recall của sự kiện vàng (bằng chứng vàng ghép với event_id, độ trùng token >= 0,6 theo câu ngắn hơn) trong tập trước và sau mở rộng graph, số sự kiện và token cuối.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--profiles` | 'local/profiler/last_run.json' | danh sách profile LLM (trong `configs/config.dev.yaml`) |
| `--k` | 100 | số kết quả lấy (top-K) |
| `--budget` | 12000 | ngân sách (token/lần gọi) tối đa |
| `--no-bonus` | — |  (cờ bật/tắt) |
| `--no-union` | — |  (cờ bật/tắt) |
| `--no-expand` | — |  (cờ bật/tắt) |
| `--expand-track` | — |  (cờ bật/tắt) |
| `--quota` | 2 | hạn mức mẫu |
| `--seeds` | 20 | danh sách hạt giống |

### `salvage.py`

Cứu phần JSON hoàn chỉnh từ phản hồi bị cắt (finish_reason=length) trong llm_raw.jsonl. Không gọi LLM.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.
