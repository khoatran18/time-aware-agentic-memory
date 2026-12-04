# Prompt LLM của đồ án

Tên file theo dạng `<vai trò>_<cơ chế>.md`, không có số phiên bản (bộ extra, so với DyG-RAG, dùng `<vai trò>_extra_m1`: thuộc Cơ chế 1, tách khỏi M1, M2, M3): file ở thư mục này là **bản đang dùng**. Bản cũ nằm trong `archive/` và vẫn chạy được: `prompt_path` (`tam/llm/prompt_files.py`) tìm ở đây trước, rồi `archive/`; bảng `ALIASES` ánh xạ tên cũ (`agent_v5`, `ingestion_time_v3`, `time_extractor_v2`...) sang file đang dùng, nên `--prompt v5` hay `--prompt-version v3` vẫn chạy. Prompt đổi nội dung thì chép bản cũ sang `archive/` kèm hậu tố phiên bản (vd `agent_m1_v1.md`) và ghi dòng vào "Lịch sử" ở cuối.

Khóa cache LLM gồm nội dung prompt, không gồm tên file. Các prompt tách từ script (đánh dấu ★) đã kiểm giống hệt nguyên văn trước khi tách, nên không đổi khóa cache.

## Đang dùng

| File | Việc | Cơ chế | Dùng ở | Ghi chú |
|---|---|---|---|---|
| `ingest_m1.md` | nạp kho vector: gán `start`, `end`, `domain` cho từng chunk | 1 | `scripts/ingest.py --prompt-version v3` | = bản v3 (`ingestion_time_v3`); kho tune, valid, test_clean dựng bằng bản này; `extractions.jsonl` ghi `prompt_version = v3` |
| `ingest_extra_m1.md` | nạp kho cho bộ extra (so với DyG-RAG): như `ingest_m1.md` kèm `dates`, dòng năm quét bằng mã, quy tắc cùng giai đoạn | 1 (bộ extra) | `TimeExtractor(prompt_version="extra")` | **không thay M1**; = q9 của `docs/eval/17`, tune bằng GPT-4o-mini (Surplus); bật thêm hỏi lại chunk thiếu và `end_from_dates` trong mã |
| `profiler_extra_m1.md` | Profiler cho bộ extra: như `profiler_m1.md` kèm quy tắc early/mid/late và "before X" đặt X ở `t_start` | 1 (bộ extra) | `RangeProfiler(prompt=..., repair_before=True)` | **không thay M1**; `docs/eval/17` mục 34; "before X" giữ `before_lower="point"` Dùng với `RangeProfiler(repair_before=True, use_facets=False)`: bỏ `domain`/`country` khỏi bộ lọc (kho extra không có `country`; xem docs/eval/17 mục 36.6). |
| `answer_extra_m1.md` | trả lời của pipeline bộ extra (top-20 chunk, MỘT câu mỗi lệnh gọi, không có đường `null`, schema `answer` bắt buộc) | 1 (bộ extra) | `scripts/answer_run.py`, `scripts/dyg_run.py` (`docs/eval/17_ingest_prompt_tune/scripts/`) | **không thay M1**; = a4 (`docs/eval/17` mục 36.2); các bản a1, a3, a5, a6 ở `archive/` (a2 chỉ còn số liệu, không lưu văn bản prompt) |
| `agent_extra_m1_v2.md` | agent A2/A4/A5 cho bộ extra (không có profiler; quy tắc: trả lời theo mốc được hỏi, trạng thái giữ đến khi đổi, luôn đưa đáp án, tên đầy đủ, nhiều đáp án ngăn bằng ` \| `) | 1 (bộ extra) | `agent_run.py --preset v2` (`--prompt extra_m1_v2`, kèm `--no-refuse`, `--fix-read-chunk`) | **không thay M1**; tên giữ hậu tố `_v2` theo yêu cầu (ngoại lệ so với quy ước không có số phiên bản); nội dung = `archive/agent_extra_m1_v0.md`; bản v1 ở `archive/agent_extra_m1_v1.md` (không chọn) |
| `profiler_m1.md` | Profiler: câu hỏi → khoảng thời gian `t_req`/`t_end`, bộ lọc | 1 | `query/range_profiler.py` (`PROMPT_VERSION = "v2"`) | = bản v2 (`time_extractor_v2`); `profiler.jsonl` ghi `prompt_version = v2` |
| `answer_m1.md` | trả lời của pipeline P1–P10 (top-5 chunk) | 1 | `generate_answers.py --prompt m1` | **= `archive/answer_m1_v4.md`** (chốt 2026-11-25 sau tune trên 200 câu; `docs/planning/03` mục 13) |
| `agent_m1.md` | agent A1–A5 | 1 | `run_agent_search.py --prompt m1` | **= `archive/agent_m1_v4.md`** (chốt 2026-11-25); không nêu tên công cụ (5 cấu hình dùng chung) |
| `judge_m1.md` | LLM judge chấm câu trả lời Cơ chế 1 (pipeline và agent): `verdict`, `matches_gold`, bịa, trung thực, từ chối đúng lúc, trích dẫn, lý do | 1 | `scripts/judge_answers.py --prompt judge_m1` (profile `opencode_glm_5_3`) | **bản đang dùng = `judge_m1.md` (= `archive/judge_m1_v5.md` + trường `grounded` thay `supported_by_passages`)**; v1 đến v6 trong `archive/judge_m1_v1..v6.md` (v6 thêm quy tắc 12 và 13, kém ổn định hơn, không dùng) (thử trên 37 câu, chưa duyệt tay; `docs/planning/03` mục 16) |
| `ingest_m2.md` ★ | nạp graph: trích sự kiện có ngày theo từng mục của trang | 2 | `dataset/eval/timeline_pilot/outline_trial/pass3_p10b_oc.py` | bản `p10b` (log `out_p10b_*`); chưa kiểm bản nào dùng cho từng tập |
| `ingest_extra_m2.md` | nạp sự kiện cho ECT-QA (so với TG-RAG): mỗi transcript (công ty × quý) thành danh sách sự kiện có track (10 nhãn), khóa `metric`, `kind`, `scope`, `value`, `evidence` nguyên văn, `period_start/end`, `basis` (actual/guidance), `is_current` | 2 (bộ extra) | `scripts/ect_extra_m2/ingest_trial10.py v10`, kèm `postfilter.py` | **không thay M2**; = v10 (`docs/research/benchmarks_for_comparison/07_SELECTION_CRITERIA.md` mục 4.1f–4.1g); model Gemini 2.5 Flash-Lite (Surplus, Flex), thinking không có; các bản v0–v9 ở `archive/` |
| `profiler_extra_m2.md` | hồ sơ truy vấn cho ECT-QA (M2): từ câu hỏi trả JSON `{period_start, period_end, tracks}` (quý `YYYY-Qn`, "before X" thì start null, 0-3 track mềm trong 10 nhãn đóng; kỳ mơ hồ thì chọn cách đọc rộng). Công ty khớp bằng mã (`scripts/ect_extra_m2/company_match.py`), không qua prompt. GPT-4o-mini, đo ở `scripts/ect_extra_m2/profile_tune.py`. |
| `answer_extra_m2.md` | trả lời ECT-QA (M2) từ danh sách sự kiện đã truy xuất: bảng `checks` từng mục (công ty × quý) rồi mới quyết định; từ chối khi so sánh mà thiếu giá trị của một mục, hoặc header báo kỳ ngoài kho / không công ty nào khớp; số âm và dòng "use of cash" tính là giá trị. Đầu ra JSON `{checks, refusal, answer}`. Bản chốt = a3. |
| `judge_extra_m2.md` | chấm ECT-QA (M2) kiểu paper TG-RAG: liệt kê yếu tố của câu trả lời, phân loại từng yếu tố (correct / incorrect / correct_refusal / wrong_refusal), trả số đếm kèm `n_missing`; Correct/Refusal/Incorrect là tỉ lệ yếu tố mỗi câu rồi lấy trung bình (`scripts/ect_extra_m2/rejudge.py`). Dựng lại từ mô tả trong paper, không phải nguyên văn. Bản chấm cả câu (j1) ở `archive/judge_extra_m2_j1.md`. |
| `agent_extra_m2.md` | agent ECT-QA (M2): công cụ `search_events` (Qdrant, lọc cứng công ty và cửa sổ quý), `timeline` (đi theo `[TIẾP_THEO]` cùng metric, trả cả danh sách), `compare_values`, `coverage`; prompt có sẵn 24 mã công ty, định dạng quý và event id, 10 track, luật từ chối; trả `Checks / Refusal / Answer` | 2 (bộ extra, ECT-QA) | `scripts/ect_extra_m2/agent_run.py` (`--prompt extra_m2`) | **= `archive/agent_extra_m2_v3.md`** (chốt 2026-12-04, tune 50 câu cũ, 3 lần); công cụ ở `scripts/ect_extra_m2/agent_tools.py`; số đo ở `07_SELECTION_CRITERIA.md` mục 4.1n |
| `pair_m2.md` ★ | gộp cặp sự kiện: `same` / `different` | 2, 3 | `local/ingest_eval/judge.py`, `graph_build{,_T,_V,_C}.py`, `scripts/m3_build_old.py` | Cơ chế 3 dùng lại khi dựng trạng thái cũ |
| `answer_m2.md` ★ | trả lời phương pháp cố định (không agent) trên timeline: LLM chọn `selected_ids` | 2 | `scripts/v9_eval/v9_fixed_eval.py` | đầu vào là timeline đã trích; cấu hình `vec` (nút của chunk top-k, không đi dọc ô) và `graph*` (chunk → nút → đi dọc ô) dùng cùng prompt này, chỉ khác cách truy xuất. Cả hai đều đọc nút từ Neo4j |
| `agent_m2.md` | agent timeline, đầu ra JSON `{kind, number, events, evidence}` | 2 | `run_agent_search.py --prompt m2` | = `agent_v5` cũ |
| `update_m3.md` ★ | hệ "LLM quyết định": cập nhật graph khi một chunk bị sửa (`keep`/`close`/`invalidate`/`add`) | 3 | `scripts/m3_update_prompt.py` | |
| `answer_m3.md` ★ | trả lời phương pháp cố định cho câu hỏi Cơ chế 3, đọc dòng "(ended …)" | 3 | `scripts/m3_fixed_mech3.py` | có chỗ `{t_now}` |
| `agent_m3.md` | agent chỉ có công cụ graph (`timeline`, `events_of_chunk`, `list_pages`) | 3 | `run_agent_search.py --graph-only --prompt m3` | = `agent_v6` cũ |

Window-replace và Diff-replace (Cơ chế 3) không gọi LLM nên không có prompt.

## File đang dùng ↔ file trong `archive/`

| File đang dùng | Quan hệ với `archive/` |
|---|---|
| `ingest_m1.md` | là `ingestion_time_v3.md` đổi tên; bản trước ở `archive/ingestion_time_v1.md`, `ingestion_time_v2.md` |
| `profiler_m1.md` | là `time_extractor_v2.md` đổi tên; bản trước ở `archive/time_extractor_v1.md` (một điểm) |
| `answer_m1.md` | **sửa từ `archive/answer_v4.md`** (cùng cách ghi khoảng hiệu lực trong ngoặc, cùng 3 ví dụ); thêm quy tắc "một trạng thái giữ nguyên đến khi đoạn nói nó đổi" (rule 3), tách "không đoán, không dùng kiến thức ngoài" ra rule 4. Các bản gốc `answer_v1`..`v3` cũng ở `archive/`. Các bản tune: `archive/answer_m1_v1.md` (nháp đầu) đến `answer_m1_v6.md`; bản đang dùng = v4 (v3 + 'đúng một đáp án'). Xem Lịch sử |
| `agent_m1.md` | **viết lại**, không phải bản sao. Mượn ý từ `archive/agent_v3.md`, `agent_v4.md` (nêu giá trị kèm mốc, mốc phủ một phần thì vẫn đưa giá trị, dừng khi hết thông tin mới); khác: thêm "trả lời đúng mốc hỏi", bỏ dòng `Type:`, `Answer:` là cụm ngắn nhất (chấm EM/F1). Các bản tune: `archive/agent_m1_v1.md` đến `agent_m1_v6.md`; bản đang dùng = v4 |
| `agent_m2.md`, `agent_m3.md` | là `agent_v5.md`, `agent_v6.md` đổi tên (không còn bản cũ ở `archive/`) |
| `ingest_m2.md`, `pair_m2.md`, `answer_m2.md`, `answer_m3.md`, `update_m3.md` | tách nguyên văn từ hằng trong script, không có bản trong `archive/` |

## `archive/` (bản cũ, giữ để tái lập)

| File | Là gì |
|---|---|
| `agent_v1.md` | P0, agent đối chứng trung tính (`planning/02`) |
| `agent_v2.md`, `agent_v3.md`, `agent_v4.md` | P1 đến P3, agent đối chứng trên TimeQA, kiểu A và B (`planning/02` mục 11) |
| `answer_v1.md` | trả lời pipeline, chọn trên `valid` cho Gemini; cho phép từ chối |
| `answer_v2.md` | v1 + khoảng hiệu lực của chunk |
| `answer_v3.md`, `answer_v4.md` | v1, v2 nới điều kiện từ chối (`eval/07`) |
| `ingestion_time_v1.md`, `ingestion_time_v2.md` | bản cũ của prompt nạp (v1 là mặc định của `ingest.py` nếu không đặt `--prompt-version`) |
| `time_extractor_v1.md` | Profiler một điểm (`query/profiler.py`) |
| `ingest_extra_m1_q1.md` … `ingest_extra_m1_q8.md`, `ingest_extra_m1_q10.md` | các bản prompt nạp của bộ extra trong lúc tune (q9 là bản chọn, đang dùng là `ingest_extra_m1.md`); dòng phả hệ và lý do từng bản: `docs/eval/17_ingest_prompt_tune/PROMPT_VERSIONS.md` (trước 2026-12-02 chúng nằm ở `docs/eval/17_ingest_prompt_tune/prompts/`, đã chuyển vào đây và xóa bản trùng) |
| `answer_extra_m1_a1.md`, `answer_extra_m1_a3.md`, `answer_extra_m1_a5.md`, `answer_extra_m1_a6.md` | các bản prompt trả lời bộ extra khi tune (a4 đang dùng là `answer_extra_m1.md`; a1 là bản đầu, chạy bằng `--prompt`) |
| `agent_extra_m1_v0.md`, `agent_extra_m1_v1.md` | bản agent bộ extra: v0 = bản chọn (đang dùng là `agent_extra_m1_v2.md`, cùng nội dung); v1 thêm quy tắc cụm đầy đủ và giới hạn liệt kê, không tốt hơn trên 90 câu dev (`docs/eval/17` mục 38.1) |
| `ingest_extra_m2_v0.md` … `ingest_extra_m2_v9.md` | các bản prompt nạp sự kiện ECT-QA khi tune (v10 đang dùng là `ingest_extra_m2.md`); v3 thêm grounding và `evidence`, v6 thêm `compared_to` (bỏ), v8 viết lại có `kind`/`scope`, v9 khôi phục luật năm tài chính; lý do và số liệu ở note 07 mục 4.1f |
| `profiler_extra_m2_v0.md`, `answer_extra_m2_a1.md` … `a4.md` | bản cũ khi tune profiler (v0 là bản đầu, bản hiện tại thêm luật "có năm thì không null", lưỡng lự thì liệt kê cả hai track, mô tả deferred revenue/RPO/retention) và prompt trả lời (a1 đầu tiên; a2 thêm `checks`; a3 chốt; a4 thêm ép đủ công ty + quy đổi đơn vị, tệ hơn a3). |
| `agent_extra_m2_v1.md` … `v4.md`, `agent_extra_m2_v3_notimeline.md` | các bản agent ECT-QA khi tune: v1 bản đầu (0,734 Correct trên 50 câu), v2 sau tune 1 (tìm lại hai lần trước khi chốt `null`, luật tìm từng quý, so RMB/USD, thêm `compare_values`: 0,786), **v3 = bản đang dùng** (nhãn `[MULTI-QUARTER]`, đếm đủ quý, từ chối một câu chung, `timeline` tự tìm điểm xuất phát: 0,831), v4 (v3 + tự kiểm `Checks`, ví dụ từ chối, ép `timeline` khi ≥3 quý: không tốt hơn, bỏ), `v3_notimeline` = v3 bỏ công cụ `timeline` (chỉ cho ablation graph) |
| `answer_m2_chunk.md` ★ | **đối chứng của Cơ chế 2**: trả lời bộ v9 từ top-k chunk thô (cấu hình `a` dense, `b` hybrid), không có timeline đã trích và không dùng graph; LLM tự viết sự kiện, đầu ra JSON `{kind, number, events}` (`scripts/v9_eval/v9_chunk_eval.py`). Chỉ để so với `answer_m2.md`, không phải đường chính. Tách nguyên văn từ hằng `SYSTEM` của script |

## Không phải thành phần hệ thống (không tách)

| Nơi | Là gì | Dùng để làm gì |
|---|---|---|
| `local/ingest_eval/judge.py` (`EV_PROMPT`) | kiểm các sự kiện ingest không khớp timeline gold: `duplicate`, `in_scope_missing`, `out_of_scope`, `unsupported` | **đo chất lượng nạp graph** (độ chính xác), không chạy lúc vận hành |
| `local/ingest_eval/reader.py` (`SYSTEM`) | LLM đọc timeline gold hoặc timeline ingest và chọn mốc trả lời câu v9 | đo **tác động của chất lượng nạp lên câu trả lời** |
| `scripts/make_past.py` (`PROMPTS`) | sinh bản quá khứ của chunk | tạo dữ liệu thử Cơ chế 3 |
| `local/prompts/*.md` (40 file) | sinh và rà soát bộ câu hỏi, rà gold | dựng bộ dữ liệu đánh giá |

## Lịch sử

- 2026-11-25: lưu bản nháp đầu của `answer_m1`, `agent_m1` vào `archive/answer_m1_v1.md`, `archive/agent_m1_v1.md` (chạy được bằng `--prompt m1_v1`); các bản sửa khi tune là `m1_v2`, `m1_v3`; chốt bản nào thì chép vào `answer_m1.md`/`agent_m1.md`.
- 2026-11-25: đổi sang dạng `<vai trò>_<cơ chế>.md` (`ingestion_time_v3` → `ingest_m1`, `time_extractor_v2` → `profiler_m1`, `agent_v5` → `agent_m2`, `agent_v6` → `agent_m3`; bản cũ vào `archive/`); thêm `agent_m1`, `answer_m1` (bản nháp, viết cho DeepSeek, chưa chạy); tách ra file `ingest_m2`, `pair_m2`, `answer_m2`, `answer_m3`, `update_m3` và `archive/answer_m2_chunk` (đối chứng, không phải đường chính), giống hệt nguyên văn.
- Quy ước tune Cơ chế 1 (chốt 2026-11-25): chỉ trên tập `tune` (`tune50` để sửa, `tune50b` để chốt), không dùng `valid` hay `test_clean`.
- 2026-11-25 (tune `answer_m1`, `agent_m1`, chi tiết `docs/planning/03` mục 13): các bản trong `archive/` (chạy bằng `--prompt m1_v1`..`m1_v6`): v1 = nháp đầu; v2 = đối chiếu mốc với khoảng hiệu lực, chỉ từ chối khi không đoạn nào nêu giá trị (không tăng); v3 = đáp án chỉ là tên thực thể, không danh hiệu hay chú thích, hai đáp án đều đúng thì liệt kê; **v4 = v3 nhưng đúng MỘT đáp án (đang dùng)**; v5 = v4 + không dùng đoạn có mốc bắt đầu sau thời điểm hỏi + chép từng ký tự (quy tắc mốc làm agent từ chối thêm); v6 = v4 + chép từng ký tự (ngang v4, chênh dưới 1 sai số chuẩn). v1 đến v4 chạy trên `tune50` và `tune100`, v4 đến v6 thêm `tune100c` (câu mới, chưa dùng để chọn). Chốt v4 theo luật chỉ đổi khi hơn 2 sai số chuẩn.
- 2026-11-26: thêm `judge_m1.md` (judge GLM-5.3, một lần gọi cho mỗi cặp câu hỏi - đáp án); các bản trong `archive/judge_m1_v1..v4.md`. v1 = verdict, match_type, lý do; v2 = kiểm mốc dù khớp nhãn; v3 = thêm trung thực, bịa, từ chối đúng lúc, trích dẫn; v4 = `matches_gold` tách khỏi `verdict`, `relevant_passages`, `borderline`; bản hiện tại thêm quy tắc JSON hợp lệ, đúng và đủ tách nhau, cấp độ khác là sai, nhãn không phải đáp án.
- 2026-12-02: thêm `ingest_extra_m1.md`, `profiler_extra_m1.md` và `answer_extra_m1.md` (bộ extra, GPT-4o-mini); `ingest_m1.md`, `profiler_m1.md`, `answer_m1.md` không đổi (bản `answer_extra` đầu ở `archive/answer_extra_m1_a1.md`).
- 2026-12-02 (bộ extra, GPT-4o-mini): thêm `answer_extra_m1.md` (= a4), `agent_extra_m1_v2.md` (cấu hình chốt khi so với DyG-RAG, `docs/eval/17` mục 38); lưu các bản tune vào `archive/` (`ingest_extra_m1_q1..q8, q10`, `answer_extra_m1_a1/a3/a5/a6`, `agent_extra_m1_v0/v1`). `ingest_m1.md`, `profiler_m1.md`, `answer_m1.md`, `agent_m1.md` không đổi.
- 2026-12-03: thêm `ingest_extra_m2.md` (= v10, ECT-QA/TG-RAG, Gemini 2.5 Flash-Lite Flex); các bản v0–v9 ở `archive/ingest_extra_m2_v*.md`. `ingest_m2.md` và các prompt M1, M3 không đổi.
- 2026-12-03: `ingest_extra_m2.md` không đổi nội dung; khi chạy chế độ tách khối (đường lui cho bài bị lặp) mỗi chunk thêm dòng "Part i of n of the prepared remarks of this call" vào tin nhắn người dùng, không vào prompt hệ thống (`scripts/ect_extra_m2/ect_split.py`).
- 2026-12-03: thêm `profiler_extra_m2.md`, `answer_extra_m2.md` (= a3), `judge_extra_m2.md` cho ECT-QA/TG-RAG (M2, GPT-4o-mini); các bản cũ ở `archive/profiler_extra_m2_v0.md`, `archive/answer_extra_m2_a1…a4.md`. Số đo và vòng tune: `docs/research/benchmarks_for_comparison/07_SELECTION_CRITERIA.md` mục 4.1k.
- 2026-12-04: thêm `agent_extra_m2.md` (= v3, agent ECT-QA/M2, GPT-4o-mini); v1, v2, v4 và `v3_notimeline` ở `archive/agent_extra_m2_*.md`. Số đo và vòng tune: `docs/research/benchmarks_for_comparison/07_SELECTION_CRITERIA.md` mục 4.1n. Các prompt khác không đổi.
- 2026-12-04: thêm `agent_extra_m2_t4.md` (= v3, kho 2020-Q1..2024-Q4) và `agent_extra_m2_t4_notimeline.md` (= v3 không `timeline`, kho 2024) cho Bảng IV; số đo ở `07_SELECTION_CRITERIA.md` mục 4.1q. Các prompt khác không đổi.
