# Nhật ký thay đổi prompt

Mỗi dòng: ngày, file prompt, đổi gì, vì sao, hiệu quả đo được (nếu có). Quyết định lớn có file riêng ở thư mục này; đây chỉ là sổ ghi để biết kết quả ở `docs/eval/` ứng với phiên bản prompt nào. Từ 2026-10-19 (sau lần 4) config dùng combo `basic-gemini-3.5-flash-lite` chỉ chứa một model, nên các lần chạy sau không còn bị đổi model ngầm; các lần trước dùng `basic-llm`. Số liệu so sánh nhiều lần chạy phải kèm lưu ý: model phía sau combo `basic-llm` của 9router **thay đổi theo thời gian** (ngày 2026-10-19 một model bị ngừng và combo chuyển sang `gemini-3.1-flash-lite`), nên khác biệt giữa hai lần chạy không hoàn toàn do prompt.

## Quy ước phiên bản (từ 2026-10-20)

- Mỗi prompt là một file `<tên>_v<N>.md`. **Sửa nội dung thì tạo file mới `_v<N+1>`, không ghi đè bản cũ**: các lần chạy benchmark cũ vẫn cần đọc lại đúng prompt đã dùng. Mọi prompt có sẵn trước ngày này là `v1`.
- Code giữ hằng `PROMPT_VERSION` cạnh `PROMPT_PATH` (`query/profiler.py`, `query/range_profiler.py`, `ingestion/time_extraction.py`); `profile_eval.py` ghi `prompt_version` vào từng dòng `profiler.jsonl`.
- Cache LLM khóa theo tên schema, model và **nội dung** prompt (`llm/cache.py`), không theo tên file: đổi tên file mà nội dung giữ nguyên thì cache cũ vẫn trúng (đã kiểm: 330/330 lô ingestion và 399/400 câu Profiler v1 vẫn từ cache sau khi đổi tên); prompt mới thì khóa mới, cache cũ nằm yên và còn dùng được cho lần chạy cũ.

| Prompt | Phiên bản | Ghi chú |
|---|---|---|
| `ingestion_time` | `v1` | Bản mặc định, dùng ở mọi kết quả đến 2026-10-20 |
| `ingestion_time` | `v3` | **Đã chạy cả bộ thật** (2026-10-21; kết quả `eval/05` mục 6.13): v2 + phân biệt "các giai đoạn riêng" với "một nhiệm kỳ đang diễn ra" khi chunk có nhiều mốc. Chọn bằng `--prompt-version v3` |
| `ingestion_time` | `extra` | **Chỉ cho bộ extra, không phải M1** (2026-12-02; file `ingest_extra_m1.md`, = q9 của `eval/17`): v3 + `dates`, dòng năm quét bằng mã, quy tắc cùng giai đoạn. Kèm mã hỏi lại chunk thiếu, `end_from_dates`. M1 vẫn dùng v3 |
| `time_extractor` (Profiler) | `extra` | **Chỉ cho bộ extra, không phải M1** (2026-12-02; file `profiler_extra_m1.md`): v2 + early/mid/late (4 năm đầu/3 giữa/3 cuối) + "before X" đặt X ở `t_start`, kèm mã `repair_before` (X ở `t_end` thì chuyển sang `t_start`). 64/66 và 47/50 câu đúng (`eval/17` mục 34); "before X" giữ `before_lower="point"`. M1 vẫn dùng v2 Dùng với `RangeProfiler(repair_before=True, use_facets=False)`: bỏ `domain`/`country` khỏi bộ lọc (kho extra không có `country`; xem docs/eval/17 mục 36.6). |
| `ingest_extra_m2` | `v10` | **Chỉ cho bộ extra của M2 (ECT-QA, so với TG-RAG), không thay `ingest_m2`** (2026-12-03; file `ingest_extra_m2.md`): v3 thêm grounding và `evidence` nguyên văn, v8 thêm `kind`/`scope` và bỏ danh sách khóa, v10 thêm `basis` hai nhãn và `is_current`. Chạy kèm mã `postfilter.py` (lọc, chuẩn hóa khóa, gán kỳ). Trên 6 bài: bịa 1/167; trên EOG 20 quý: 14/15 câu evidence chuẩn có mặt, 10/11 câu hỏi đủ evidence. Các bản v0–v9 ở `archive/` |
| `ingestion_time` | `v2` | **Thử nghiệm** (2026-10-20): sự việc một lần khác sự việc mở trạng thái; chunk nhiều mốc lấy mốc sớm nhất và muộn nhất; chunk mở đầu về chủ thể. Chọn bằng `scripts/m1_temporal/ingest.py --prompt-version v2` (mặc định `v1`); nạp vào collection riêng `tam_chunks_dev_real_v2` |
| `time_extractor` (Profiler) | `v1` | Trả một điểm `t_req` (`Profiler`, schema `Extraction`); dùng ở mọi kết quả đến 2026-10-20 |
| `time_extractor` (Profiler) | `v2` | Trả khoảng `t_start`/`t_end` ở độ mịn câu hỏi + `bound` (exact/after/before/none) (`RangeProfiler`, schema `RangeExtraction`); decisions/07 đề xuất 1. Khác schema nên là lớp riêng, `v1` không đổi |
| `time_extractor` (Profiler) | `v3` | **Dự kiến, chưa viết** (xem mục dưới) |

## `src/tam/llm/prompts/ingestion_time_v1.md` (gán mốc và domain cho chunk)

| Ngày | Đổi gì | Vì sao | Hiệu quả |
|---|---|---|---|
| trước 2026-10-19 | Cho phép lấy ngày từ chunk khác của trang; ba trạng thái của `end`; 5 ví dụ nhiều chunk | Chunk thiếu năm riêng bị bỏ oan | Chưa đo (`process/05` mục 3) |
| 2026-10-19 | Thêm trường `reason_end_date` (đặt trước `end`, `ongoing`) | Cần biết vì sao LLM suy ra `end`/`ongoing` | Phát hiện 42 chunk lý do tự mâu thuẫn với `ongoing` |
| 2026-10-19 | Thêm `domain` (danh sách đóng 8 + `other`, tối đa 3 nhãn), ví dụ gán nhãn tự đặt, mục "Output format" với JSON mẫu | Điểm cộng domain ở retrieval (decisions/01) | Nhãn có cho mọi chunk; 32/39 chunk đáp án khớp domain suy từ P (thước đo thô) |
| 2026-10-19 | Thêm `reason_domain` (trước `domain`) | Truy lại vì sao lệch nhãn | Cho thấy 7 ca lệch đều theo nội dung chunk; lệch nằm ở thước đo P→domain |
| 2026-10-19 | Thêm `ongoing_evidence` và siết quy tắc `ongoing` ("thiếu ngày kết thúc không phải bằng chứng") | `basic-llm` đặt `ongoing` bừa (decisions/02) | `ongoing` trên chunk đã nạp 170 → 35 |
| 2026-10-19 | Thử "bằng chứng nằm trong chính chunk", **đã gỡ** | Nghi `Casus_Belli` mượn câu của chunk khác; điều tra lại thì suy luận chéo chunk là đúng | Không áp dụng (xem decisions/02) |
| 2026-10-19 | Thử cho LLM viết năm âm cho mốc trước Công nguyên rồi **gỡ**; giữ "trước Công nguyên = không có mốc" | 3 chunk `Zambia` bị `invalid_time` | Không áp dụng (decisions/05: loại) |

### Dự kiến, chưa làm
- ~~Quy tắc ưu tiên "lĩnh vực của chủ thể hơn khía cạnh"~~ **bỏ** (2026-10-19): domain chỉ cộng điểm và gắn theo khía cạnh được hỏi, chunk được mang tới 3 nhãn gồm cả hai loại, nên không cần chọn một. Xem docs/eval/01 mục 3.
- Ghi nhận: `ingestion_time_v1.md` có thời gian sửa 11:48 giữa lần 2 và lần 4 mà sổ này không có dòng tương ứng; nội dung thay đổi chưa dựng lại được. Từ nay mỗi lần đổi prompt phải ghi dòng ở đây trước khi chạy.

## `src/tam/llm/prompts/ingestion_time_v2.md` (gán mốc và domain cho chunk)

Mục đích: giảm lỗi nhãn thời gian của chunk đúng (92/123 câu sai của cấu hình nền có nhãn lệch thời điểm hỏi: `eval/05` mục 6.12; đề xuất 9 ở `decisions/07`). Phần `domain` giống hệt v1 (đã diff) để chỉ đổi phần thời gian. `v1` không đổi.

| Ngày | Đổi gì | Vì sao | Hiệu quả |
|---|---|---|---|
| 2026-10-20 | Thay mục "ba trạng thái" bằng thứ tự quyết định cho `end` (một lần / nhiều mốc / chunk mở đầu / tình huống bắt đầu) | v1 tự mâu thuẫn: `end` định nghĩa "ngày muộn nhất của sự việc" mà trạng thái 3 bảo null; nhiều chunk có lý do "nothing says whether it stopped" vẫn điền `end` = năm `start` | Xem dưới |
| 2026-10-20 | Tách sự việc một lần khỏi sự việc mở trạng thái (nguyên tắc "hôm sau còn đúng không?" + 5 ví dụ khác loại, không liệt kê động từ) | LLM sao chép ngày bổ nhiệm/chuyển nhà vào `end` (khoảng 18 chunk sai) | |
| 2026-10-20 | Chunk nhiều mốc hoặc có khoảng ("1963–64"): `end` là mốc muộn nhất, không null | Khoảng 25 chunk danh sách bị rút thành một mốc | |
| 2026-10-20 | Chunk mở đầu về chủ thể: cả vòng đời (sinh/thành lập → mất/giải thể, không thì unknown), không áp "ngày sinh là cả sự việc" | Khoảng 9 chunk bị gán một ngày | |
| 2026-10-20 | Ví dụ tự bịa: giải thưởng, bổ nhiệm, danh sách giám đốc, tiểu sử người còn sống, công ty giải thể ở chunk khác, nơi ở Lisbon → Madrid, kể chuyện theo mùa | Mỗi quy tắc một ví dụ | |
| 2026-10-20 | **Không đụng chính sách `ongoing`** | Giữ như `decisions/02` (cần cụm nguyên văn) | |

**Ba lần thử trên 3 trang (113 chunk, `--dry-run`, 5 request mỗi lần)**, so với v1 về `end_status`:

| Bản | known / unknown | Nhận xét |
|---|---|---|
| v1 | 80 / 9 | |
| v2a (bản đầu) | 77 / 15 | Danh sách và lịch sử nhiều năm được khoảng rộng đúng hơn (1 Hanover Square, 1. FC Köln #33–35), nhưng 9 chunk kể mùa giải ("1977–78", "2012–13") bị chuyển sang `unknown`, chỉ còn năm bắt đầu (hồi quy) |
| **v2b (bản chọn)** | 76 / 19 | Đổi thứ tự: nhiều mốc hoặc khoảng đứng trước tình huống bắt đầu; thêm ví dụ kể chuyện; hồi quy mùa giải sửa được. Còn vài chunk lỡ sang `unknown` dù có hai năm (landmark 1965 và 1999) |
| v2c (thêm bước `Dates:` ở `reason_end_date`) | 59 / 35 | **Tệ hơn**, LLM nhỏ coi nhiều chunk hơn là "mở trạng thái"; đã gỡ |

Kết luận tạm: LLM nhỏ (Gemini 3.5 flash-lite) tuân thủ thứ tự quyết định chưa ổn định; 3 trang không đủ để chọn tiếp. Bản chọn là v2b; kết quả cuối phải đo bằng chỉ số truy xuất.

## `src/tam/llm/prompts/ingestion_time_v3.md` (gán mốc và domain cho chunk)

Bản thảo, đã thử 3 trang (113 chunk, 5 request) nhưng chưa đo bằng chỉ số truy xuất. Dựa trên v2 (bản v2b), sửa một chỗ; `v2` giữ nguyên để khớp kết quả đã chạy.

| Ngày | Đổi gì | Vì sao | Hiệu quả |
|---|---|---|---|
| 2026-10-20 | Bước 2 của "What `end` means" tách hai trường hợp: (a) các mốc là giai đoạn riêng (mùa giải, năm của một lịch sử, mục của danh sách) → chỉ dùng mốc trong chính chunk, chuyện tiếp ở chunk sau không kéo dài chunk này; (b) các mốc là các phần của **một** nhiệm kỳ/công việc/hôn nhân/nơi ở đang diễn ra mà chunk khác nói đã kết thúc → `end` là mốc kết thúc đó | v2b có xung đột chưa kiểm: chunk "bổ nhiệm 2004 ... thắng cúp 2005" nhận `end` 2005 (mốc muộn nhất trong chunk) dù chunk sau nói "rời chức 2007" cùng nhiệm kỳ. Ngược lại, coi cả mạch kể là một sự việc sẽ kéo mọi chunk của trang đến mốc cuối trang, mất khả năng phân biệt thời gian | |
| 2026-10-20 | Thêm hai ví dụ đối lập tự bịa (lịch sử đội theo mùa so với một nhiệm kỳ giám đốc) | Mỗi nhánh một ví dụ | |

Thử 3 trang (`--dry-run`, 5 request): `end_status` v1 80 known / 9 unknown / 1 ongoing; v2b 76 / 19 / 1; **v3 75 / 16 / 2** (20 chunk không mốc). Tức v3 ≈ v2b, vẫn nhiều `unknown` hơn v1. Hai ca xung đột nhắm tới (cùng nhiệm kỳ nhưng bước 2 cho `end` sớm) không có trong 3 trang này nên chưa kiểm. Còn lại: landmark 1965/1977 (Hanover #5), #29 (hai năm 1870, 1871 nhưng `unknown`), #8 vẫn `unknown` chỉ còn năm bắt đầu; Köln #1 thành `ongoing` (bằng chứng "as of 1 August 2019"). Rủi ro như v2c: thêm quy tắc có thể làm LLM nhỏ tuân thủ kém đi; phải đo trước khi tin.

## `src/tam/llm/prompts/time_extractor_v1.md` (Profiler)

Chưa đổi prompt. Phát hiện 2026-10-19: với `basic-llm`, các ví dụ dạng `semantic_query: ... | t_req: ...` khiến combo trả văn bản tự do thay vì JSON (40/40 câu lỗi). Xử lý bằng code (`tam/llm/structured.py`: đọc JSON từ văn bản, thử lại), không đổi prompt. Sau đó 0/40 lỗi.

## Dự kiến `time_extractor_v3` (chưa viết, 2026-10-20)

**Lỗi phát hiện ở `v2`** (chạy 400 câu bộ thật, `output/20261020_173521/profiler.jsonl`): 2 câu có cụm "late 1900s" (Alexander Imich `#P27#0`, John Francis Charles) bị đọc thành `t_start 1997`, `t_end 1999`, tức thập niên 1990, trong khi nhãn của bộ dữ liệu là 1903–1918 và 1906–1911 (thập niên 1900). Cả hai câu cùng mất khoảng thời gian đúng, nên Profiler `v2` giao khoảng nhãn ở 395/400 câu chứ không phải 400/400. Cùng lỗi ở `v1` (`t_req` 1999-12-31).

**Cách sửa dự kiến**: không thêm một ví dụ riêng cho "1900s" (sẽ khớp lỗi này nhưng dễ vấp lỗi kế cận). Viết một quy tắc chung cho các cách nêu thập niên và thế kỷ, kèm **vài ví dụ khác nhau** để mô hình hiểu nguyên tắc, như:
- "the Ns" (N chia hết cho 10) là mười năm `N` đến `N+9` **trong đúng thế kỷ được viết**, không bao giờ đổi sang thế kỷ khác (ví dụ khác nhau: 1850s, 1920s, 1960s, 2010s, 1900s đều xử lý cùng một cách).
- "early/mid/late" cộng thập niên: nửa đầu, giữa, nửa cuối của thập niên đó (không phải của thế kỷ).
- Thế kỷ viết bằng chữ ("the 19th century", "early 20th century") có quy tắc riêng, nêu rõ quy ước chọn (ví dụ thế kỷ 20 = 1900–1999).
- Khi một cụm có thể hiểu theo hai cách, chọn cách thứ tự gần với **chữ được viết** nhất.
Sau khi viết, kiểm trên hai câu lỗi ở trên và một mẫu câu có thập niên khác; không sửa `v1`/`v2`.

**Kết quả v3 trên cả bộ thật (2026-10-21):** `known` 3974 → 4596, `unknown` 1238 → 924 (ngược với 3 trang thử). Truy xuất ghép cặp so với v1: `ans_valid@5` +0.063 ± 0.042, `hit@5` +0.033 ± 0.036, `mrr` +0.016 ± 0.029. v2 (bản b) chưa được nạp cả bộ (ngừng sau 5 trang vì quá chậm), nên chưa có so sánh v2 và v3 đầy đủ.

## `src/tam/llm/prompts/answer_v1.md` … `answer_v4.md` (sinh đáp án ngắn)

Prompt sinh câu trả lời ngắn từ các chunk đã truy xuất (`src/tam/generation/answerer.py`); mỗi request gộp 4 câu độc lập, đầu ra JSON `{answers: [{n, answer, evidence}]}`. Chọn trên **valid** (98 câu, chia đều theo domain, 2 hệ thống: Temporal Retrieval + bge-reranker-v2-m3 và Plain RAG + bge-reranker-v2-m3), Gemini 3.5 flash-lite.

| Phiên bản | Khác nhau | EM Temporal / Plain RAG + bge | Từ chối (Temporal) |
|---|---|---|---|
| v1 | chỉ văn bản chunk; "chỉ một đáp án"; null nếu đoạn không có đáp án cho thời điểm đó | 0.531 / 0.449 | 27.6% |
| v2 | v1 + khoảng hiệu lực `(start – end)` trước mỗi đoạn | 0.531 / 0.469 | 24.5% |
| v3 | v1 nới điều kiện từ chối (chỉ null khi không đoạn nào liên quan; nhận đáp án có thời gian chồng lấn hoặc gần nhất) | 0.510 / 0.469 | 20.4% |
| v4 | v2 + nới điều kiện từ chối | 0.531 / 0.520 | 22.4% |

Δ EM so với v1 (ghép cặp, gộp hai hệ thống, n = 196): v2 +0.010 ± 0.028; v3 +0.000 ± 0.019; v4 +0.036 ± 0.027. Không prompt nào hơn v1 từ 2 sai số chuẩn trở lên nên chọn **v1** (quy tắc đặt trước: giữ phiên bản đơn giản hơn khi không phân biệt được). Lỗi phát hiện ở lần chạy đầu: v1/v2 từ chối cả khi đáp án nằm trong ngữ cảnh (23/27 câu bị từ chối ở Temporal có đáp án trong 15 chunk), nên viết v3/v4; nới từ chối chỉ chuyển câu từ "từ chối" sang "trả lời sai" nên EM gần như không đổi. Bản lặp đầu của quy tắc 4 khuyến khích liệt kê nhiều đáp án, đã sửa thành "chỉ một đáp án" trước mọi lần chạy valid chính thức. Chi tiết: [`eval/07`](../eval/07_TUNE_VALID_RESULTS.md) mục 7.

**Kiểm lại ở top-5 (2026-10-28, 29):** trên `valid`, top-5 (98 câu, 2 hệ thống), Δ EM so với v1: Gemini 3.1 v2 −0.005 ± 0.017, v3 +0.015 ± 0.015, v4 +0.031 ± 0.023; Gemini 3.5 v2 +0.010 ± 0.020, v3 +0.010 ± 0.018, v4 +0.000 ± 0.022; Gemma 26B v4 +0.036 ± 0.022; Gemma 31B v3 +0.046 ± 0.017, v4 +0.036 ± 0.018. Với Gemini (hai LLM dùng cho test) không prompt nào hơn v1 từ 2 sai số chuẩn nên **v1 vẫn là prompt chính**; v4 chạy thêm trên test (Gemini 3.5, top-5) để so sánh, mức tăng EM +0.013 đến +0.025 chưa phân biệt được. Chi tiết: [`eval/07`](../eval/07_TUNE_VALID_RESULTS.md) mục 7.

- 2026-12-03: `ingest_extra_m2.md` (v10) cho ECT-QA: các bản v0–v9 ở `src/tam/llm/prompts/archive/ingest_extra_m2_v*.md`; vòng tune, mã lọc và số liệu ở `docs/research/benchmarks_for_comparison/07_SELECTION_CRITERIA.md` mục 4.1f–4.1g.

## `profiler_extra_m2.md`, `answer_extra_m2.md`, `judge_extra_m2.md` (ECT-QA, M2, 2026-12-03)

GPT-4o-mini qua Surplus; nhóm tune 50 câu (10 refuse + 40 trả lời được) trong 91 câu nhắc EOG, SPG, Autodesk (`local/profiler/tune50_idx.json`, `group91_idx.json`). Mỗi bản chạy một lần, không đo nhiễu giữa các lần.

**Profiler** (`scripts/ect_extra_m2/profile_tune.py`, `profile_track_check.py`): v0 cửa sổ khớp đúng 37/40, track 29/40 (5 câu trả `[]`; câu 357 "each quarter in 2021" trả null-null). Bản hiện tại (luật "có năm thì không null", "mơ hồ thì cửa sổ rộng", lưỡng lự thì liệt kê cả hai track, mô tả deferred revenue/RPO → `balance_sheet`, billings → `revenue`, retention → `operations_kpi`): cửa sổ khớp đúng 38/40, track 34/40 (5 trong 6 câu lệch do phép ghép bằng chứng). Trên 81 câu có bằng chứng của nhóm 91: cửa sổ 76/81, track 68/81.

**Prompt trả lời** (`scripts/ect_extra_m2/answer_tune.py`), 50 câu tune, K = 5 mỗi công ty, graph theo metric:

| Bản | Khác nhau | Correct (40) | Incorrect | Từ chối nhầm | Refuse đúng (10) |
|---|---|---|---|---|---|
| a1 | quy tắc chung (chỉ dùng sự kiện, metric phải khớp, danh sách khi từ chối) | 24 | 16 | 0 | 5 |
| a2 | + bảng `checks` từng mục, luật từ chối | 26 | 9 | 5 | 8 |
| **a3** | + số âm / "use of cash" là giá trị, chỉ từ chối khi so sánh thiếu mục, câu liệt kê thiếu thì trả phần có | **29** | 11 | 0 | 7 |
| a4 | a3 + ép mỗi công ty trong câu có một mục, quy đổi đơn vị | 26 | 13 | 1 | 5 |

Chọn **a3**. a3 với K = 15: 27 correct. Thêm vào header một dòng do mã tính ("công ty trong câu hỏi không có sự kiện thuộc track được hỏi trong kỳ hỏi"): không đổi kết quả (29/40, 7/10), giữ lại. Trên cả 91 câu (81 trả lời được, 10 refuse): K = 5 theo metric 57 correct / 23 incorrect / 1 từ chối nhầm, refuse đúng 7/10; K = 20 theo metric 54 / 25 / 2, 7/10; theo track K = 5 54 / 25 / 2, 8/10; K = 20 52 / 27 / 2, 6/10. Chốt graph theo metric.

**Judge** (`judge_extra_m2.md`): nhãn correct/incorrect/refusal tách dữ kiện chính; prompt của mình, chưa có mã chấm gốc của paper. Chưa kiểm chéo bằng người; thấy sai nhẹ ở 41 và 78 (88% so với 88,5%).

**Judge `judge_extra_m2.md` đổi sang kiểu paper (2026-12-03):** j1 chấm cả câu một nhãn (nghiêm: đúng 2/3 dữ kiện thì Incorrect cả câu); paper chấm từng yếu tố của câu trả lời. j2 liệt kê yếu tố và trả số đếm; luật hậu xử lý theo định nghĩa (gold `unanswerable` thì từ chối là từ chối đúng, gold có đáp án thì từ chối là từ chối nhầm) vì judge từng gán nhầm 30% câu không trả lời được. Trên 656 câu: j1 Correct 0,630 / Refusal 0,041 / Incorrect 0,329 (K = 5); j2 0,772 / 0,074 / 0,154 (K = 5), 0,792 / 0,050 / 0,158 (K = 20). j2 không phạt ý bị bỏ sót (như cách đếm của paper); số câu đúng trọn vẹn 0,619.

## `agent_extra_m2.md` (agent ECT-QA, M2, 2026-12-04)

Agent cho Bảng III của ECT-QA (so với pipeline M2 và TG-RAG): `AgentLoop` + công cụ ở `scripts/ect_extra_m2/agent_tools.py` (`search_events`, `timeline`, `compare_values`, `coverage`), chạy bằng `scripts/ect_extra_m2/agent_run.py`, GPT-4o-mini qua Surplus, `max_steps` 8, chấm j2 (`judge_extra_m2.md`). Tune trên 50 câu cũ (`local/profiler/tune50_idx.json`), tối đa 3 lần, mỗi lần: chạy 50 câu, đọc mọi câu sai, sửa, test 4 câu. Bản đang dùng là **v3**; các bản khác ở `archive/agent_extra_m2_*.md`.

| Bản | Thay đổi | Correct trên 50 câu cũ |
|---|---|---|
| v1 | luật cơ bản: danh sách 24 mã công ty, định dạng quý và event id, 10 track, luật từ chối | 0,734 (3 câu bị judge 404 tính sai) |
| v2 | tìm lại hai lần trước khi chốt `null`; tìm từng quý; so RMB và USD theo số; mẫu `Checks` có ví dụ; công cụ `compare_values` | 0,786 |
| **v3** | nhãn `[MULTI-QUARTER]`; `search_events` ưu tiên sự kiện nằm trọn cửa sổ; đếm đủ quý trong `Checks`; từ chối bằng một câu chung; `timeline` tự tìm điểm xuất phát (company + query) | **0,831** |
| v4 | v3 + tự kiểm `Checks`, ví dụ từ chối, ép `timeline` khi ≥3 quý, `compare_values` đủ công ty | không tốt hơn v3 trên 91 câu (0,784 so với 0,816); bỏ |

Pipeline trên cùng 50 câu: K = 5 0,795, K = 20 0,783. Trên 91 câu: v3 0,809, pipeline K = 5 0,820, K = 20 0,811. Chi tiết, lỗi còn lại và diễn giải: `docs/research/benchmarks_for_comparison/07_SELECTION_CRITERIA.md` mục 4.1n. `agent_extra_m2_v3_notimeline.md` = v3 bỏ `timeline` (mục "Several quarters" viết lại thành tìm từng quý bằng `search_events`), dùng cho ablation graph.

## `agent_extra_m2_t4.md`, `agent_extra_m2_t4_notimeline.md` (agent ECT-QA Bảng IV, 2026-12-04)

Cùng nội dung với `agent_extra_m2.md` (v3) và `archive/agent_extra_m2_v3_notimeline.md`, chỉ đổi phạm vi kho "2020-Q1 to 2023-Q4" thành "2020-Q1 to 2024-Q4" (hai chỗ: mô tả quý và luật từ chối) vì corpus Bảng IV có thêm 96 bài 2024. Không tune thêm. Số đo ở `07_SELECTION_CRITERIA.md` mục 4.1q.

## `company_extract_m2.md` (trích tên công ty, ECT-QA M2, 2026-12-05)

Prompt tiếng Anh, đầu ra `{"companies": [...]}`: chép tên công ty đúng như trong câu hỏi, chỉ công ty được nêu tên (cụm chung như "tech companies" không tính), ví dụ hư cấu, **không có danh mục công ty** (quyết định của người dùng: danh mục làm bước trích quá đóng). Mã chỉ so bằng nhau với `company` trong metadata; tên không khớp đi vào nhóm bù (truy vấn vector trên các công ty còn lại, K×n). Không tune nhiều vòng; đo ở `07_SELECTION_CRITERIA.md` mục 4.1s. Cache: `data/llm_cache/company_extract/`.

## 2026-12-05: `metadata_extract_extra_m3`, `update_extra_m3`, `changelog_extra_m3` (M3 trên VersionQA-Software)

- `metadata_extract_extra_m3.md`: chép nguyên văn prompt trích thuộc tính của VersionRAG (MIT, `attribute_extractor.py`). Chạy đủ 882 file (gpt-5.4-mini, thinking tắt): chỉ LLM đúng 875/882 (document), 878/882 (version), 882/882 (category, doc_type); sau mã ghi đè 882/882. Ghi chú: đáp án chấm document/category suy từ thư mục nên số sau mã không phải bằng chứng chất lượng.
- `update_extra_m3.md`: v0 (keep/modify/remove/add, noise theo prompt) → v1 (luật chrome của trang, luật "reformat thì keep"; chưa đủ, khoảng 8/63 nhiễu) → v2 (cấm dùng "boilerplate" và "placeholder" cho nội dung thật; chrome lọc bằng mã). Thử 20 cặp docs, đọc tay. `archive/update_extra_m3_v0.md`, `_v1.md`.
- `changelog_extra_m3.md`: v0 (bỏ danh sách PR; gộp nhiều gạch đầu dòng vào một mục; 25 khoảng dòng sai, numpy 2.0.1 và scipy 1.15.2 gần như rỗng) → v1 (một mục mỗi gạch đầu dòng, nhận PR/issue có mô tả, trần 30 dòng; 6 khoảng dòng sai trên 469 mục). Thử 20 file, đọc tay. `archive/changelog_extra_m3_v0.md`.
- `update_extra_m3.md` v3 (2026-12-05): cặp có section mới > 1.000 token chỉ nhận diff (cũ → mới, 3 dòng ngữ cảnh), không nhận cả hai bản đầy đủ; lô gọi LLM đổi từ "≤ 8 section, ≤ 20.000 token" thành "≤ 8 section, tổng ≤ 1.000 token section mới, section dài hơn đi một mình". Thử lại đúng 20 cặp của lần trước (`--same-as`): 30 → 48 lần gọi, token vào 87.680 → 48.360 (chưa tính prompt hệ thống), modify/add/keep/remove 54/24/22/1 → 49/24/27/1, lô phải thử lại 2 → 5, 1 lô phải sửa bằng mã. Còn nhiễu cosmetic (đọc tay, không có đáp án chuẩn). `archive/update_extra_m3_v2.md`.
- `update_extra_m3.md` v4 (2026-12-05): đổi luật 4 từ "không chắc thì keep" thành "keep chỉ khi mọi khác biệt đều là hình thức/link" (keep nhầm một thay đổi thật làm mất nội dung ở version mới); thêm luật 9 (ví dụ keep/modify tổng quát), 10 (trước khi keep phải rà từng dòng +/-), 11 (trước khi remove phải tìm thông tin ở mọi section; nội dung tài liệu thật không phải boilerplate). Thử lại đúng 20 cặp: v3 → v4 modify/add/keep/remove 49/24/27/1 → 55/24/21/1; lô thử lại 5 → 1; 0 lô phải sửa bằng mã (v3: 1). 7 mục keep → modify (phần lớn là thay đổi thật: thêm ví dụ), 1 mục modify → keep (chỉ đổi link). `archive/update_extra_m3_v3.md`.
- `changelog_extra_m3.md` v2 (2026-12-05): định nghĩa chung cho `add`/`modify`/`remove` kèm ví dụ ("removed" đứng một mình không đủ thành `remove`), luật danh sách dài và danh sách lồng, bỏ danh sách của bản khác, Known issues, tiêu đề. Thử 20 file: 3/7 nhãn `remove` vẫn sai. `archive/changelog_extra_m3_v1.md`.
- `changelog_extra_m3.md` v3 (2026-12-05, bản chốt 2026-12-06): `remove` chỉ cho tính năng người dùng thấy đã biến mất; dọn nội bộ, thu hồi, thông báo deprecated là `modify`. 20 file: 670 mục (580 modify, 82 add, 8 remove, 4/8 remove vẫn lệch). 50 file (20 cũ + 30 mới, 63 đoạn, 0 lỗi): 2.539 mục (2.050 modify, 408 add, 81 remove); 20 file cũ cho kết quả y hệt. `archive/changelog_extra_m3_v2.md`.
- `changelog_extra_m3.md` v4 và v5 (2026-12-06, **không dùng**): v4 thêm "add gồm khả năng mới của thứ đã có", ví dụ "moving out" là modify, dòng nối tiếp thuộc cùng mục, MAINT/DOC/TST là mục; v5 bỏ luật MAINT/DOC/TST. Cùng 50 file: v4 mất 220 mục (mới 16), v5 mất 146 (mới 39); `numpy 2.0.1` từ 25 xuống 1 mục, `scipy 1.16.0` mất 103–183 mục "Issues closed". Khôi phục v3. `archive/changelog_extra_m3_v4_regress.md`, `_v5_nomaint.md`.
- Mã đi kèm changelog (không đổi prompt): đoạn ≤ 8.000 token và ≤ 120 bullet; mục dài hơn 30 dòng giữ một node; bù bằng mã các bullet và đoạn văn bị sót trong mục LLM đã phủ ≥ 50% (50 file: 39 mục).
- Mã docs đi kèm `update_extra_m3.md` v4 (không đổi prompt): bỏ `[src]`/backtick khỏi id; ghép theo hash, tiêu đề lá, rồi độ giống text (Jaccard ≥ 0,6) trước LLM; sau LLM chuyển `keep` thành `modify` khi khác ≥ 3 từ, đổi nhãn "boilerplate" của section ≥ 30 từ. 7 document lỗi: `remove` 64 → 38, nhãn boilerplate 20 → 6, section khác ≥ 3 từ 5 → 0.
- `query_parse_extra_m3.md`, `answer_content_extra_m3.md`, `answer_listing_extra_m3.md`, `answer_change_extra_m3.md` (2026-12-06): chép nguyên văn từ VersionRAG (MIT; `retrieval/query_parser.py`, `generation/prompts.py`), chưa chạy. `judge_extra_m3.md`: viết riêng vì `evaluator.py` của họ chỉ là TODO và họ không công bố prompt judge (bài chỉ nói judge gpt-5.4, nhị phân đúng/sai). Ghi chú sửa 2026-12-06: trước đó mình ghi "theo CODEBOOK của họ" là sai, vì `gold_audit/CODEBOOK.md` là hướng dẫn cho hai người gán nhãn kiểm đáp án chuẩn có đúng với corpus không, không phải prompt chấm câu trả lời.
- Luật liên kết (code, không đổi prompt, 2026-12-06): hash của section chỉ bỏ chữ số, dấu chấm và chuỗi tiêu đề trong đích liên kết; sau LLM, `keep` mà tập địa chỉ liên kết (bỏ chữ số, dấu chấm, `#…`) khác nhau thì thành `modify` ("(auto) link …", 171 node). Luật 9 của `update_extra_m3.md` v4 vẫn ghi "thêm hoặc bỏ liên kết [source] là keep"; mã ghi đè khi chạy.
- `update_extra_m3.md` v5 (2026-12-06, chưa nạp graph): `note` của `modify`, `remove`, `add` là danh sách thay đổi (mỗi mục một dòng "- ", một câu ≤ 30 từ, giữ nguyên tên, giá trị, đoạn URL; giá trị đổi ghi "cũ -> mới"); `modify` gồm cả liên kết trỏ sang đường dẫn/commit/nhánh khác, thêm hoặc bỏ liên kết `[source]`, sửa chính tả đổi từ (theo INCLUDE của prompt implicit của VersionRAG). Thử 20 tài liệu: 643 lô, 2.204.851 token vào, 111.987 ra, recall câu (i) bằng `note` 9/14 (v4: 0/14). Bản v4 ở `archive/update_extra_m3_v4.md`.
- `update_extra_m3.md` v6 (2026-12-06, bản đang dùng): mọi cặp section chỉ nhận `OLD NOTE` (note của node cũ, làm bối cảnh, dặn không chép lại) và `DIFF` (cũ → mới, 3 dòng ngữ cảnh), không nhận text của hai bản; section chỉ-cũ chỉ nhận tiêu đề và `OLD NOTE`, section chỉ-mới nhận đủ text. Mã: `trial_ingest.py` `DIFF_MIN_TOK = 0`, `unit_of` mang `note`. Thử 20 tài liệu: 640 lô, 2.008.659 token vào (−9% so với v5), 121.276 ra, recall câu (i) bằng `note` 13/14 (câu còn lại do đo nhầm phiên bản), token đặc trưng của dòng thêm có trong `note` 0,40 so với 0,34 (v5). Bản v5 ở `archive/update_extra_m3_v5.md`. Mất: ghép section đổi tên (5 `modify` thành `add`), `remove` ghi chung ("section removed: <tiêu đề>").
- Bộ lọc nhiễu bằng mã (không đổi prompt, 2026-12-06, `sections.py`): `USE_BACKBONE = True`; cặp mà mọi dòng đổi chỉ khác khoảng trắng, dấu câu văn xuôi, ký hiệu markdown hoặc chữ hoa/thường coi như giống nhau, không gửi LLM (chép tinh thần `filter_diff_noise` của VersionRAG). Không bỏ chữ số và ký hiệu của code (`_ = ( ) { } < > / - +`) để "30 -> 60", `alice_secret` -> `aliceSecret`, `==` -> `===` vẫn tới LLM. Trên 4 tài liệu có nhiễu: bỏ 22 node `modify` (1.058 → 1.036); chưa chạy docs đủ.
- Mã `diff_note` (không đổi prompt, 2026-12-06, `ingest_docs.py`): node `keep` do mã chuyển thành `modify` (liên kết đổi hoặc khác ≥ 3 từ) có `note` là chính các dòng khác nhau (cũ `-`, mới `+`, bỏ cặp chỉ khác chữ số, tối đa 2.000 ký tự) thay cho vài từ đơn lẻ.
- Chạy docs đủ v6 (2026-12-06, `output/20261206_122551`): 40 tài liệu, 313 phiên bản, 462 lần gọi thật + 617 trúng cache, 1.358.391 token vào, 49.240 ra, 197 giây, 0 lỗi; 2.513 node, 798 hiệu lực khớp file cuối; đã nạp Neo4j và Qdrant (`versionqa_docs_extra_m3`, 3.218 điểm). Số đo và điểm yếu ở note 06 §9.4g.
- `judge_extra_m3.md` (2026-12-06, bản đang dùng = v4; lưu ở `archive/judge_extra_m3_v1_target_fact.md`, `_v2_neutral.md`, `_v3_strict.md`): 4 bản thử trên 50 câu (profile judge `gpt-5.4`, thinking tắt): v1 chỉ so "target fact" 49/50; v2 trung lập 48/50; v3 theo các quy tắc của CODEBOOK (đáp án chuẩn nhiều ý thì phải đủ ý, "No information" phải nói thẳng) 46/50, chặt quá, bắt oan #27 (nói "không tìm thấy" thay vì "No information available") và #29 (đáp án chuẩn có thêm câu "được thêm ở bản nào" mà câu hỏi không hỏi); v4 = v1 cộng quy tắc phiên bản so theo giá trị (go1.23.0 = 1.23.0 = v1.23.0), danh sách phải nêu đủ mục, nhiều ý thì đủ các ý được hỏi (không cần phần chỉ là bổ sung), "không tìm thấy / không được đề cập" cùng nghĩa "No information available" 49/50. Câu sai duy nhất của v4 là `ContainsFunc` (đáp án chuẩn nhiễu). Điểm yếu đã biết: nhóm Content Complex vẫn chấm lỏng (câu #12 thiếu ý "API cũ phải tạo instance" vẫn được đúng).
- `changelog_extra_m3.md` v6 (2026-12-06, bản đang dùng; bản v3 cũ ở `archive/changelog_extra_m3_v3.md`; **chưa nạp changelog đủ**): `note` không còn giới hạn một câu 25 từ mà là mô tả đầy đủ 1–3 câu, giữ tên hàm/lớp/tuỳ chọn, giá trị trước và sau, nguyên nhân/hiệu ứng; thêm trường `identifiers` (LLM liệt kê mọi mã trong mục: CVE, advisory, Bug #, WL #, PR/issue, JDK-…, chép nguyên văn), mã ghép vào cuối `note` bằng code (`trial_ingest.note_with_ids`) nếu `note` chưa nhắc; không có regex. Thử 20 file cùng mẫu: mục có mã mà `note` giữ đủ 2/226 (v3) → 223/349 (chỉ viết lại `note`) → 287/412 (thêm quy tắc mã ở cuối mục) → 383/385 (thêm `identifiers`); `note` trung vị 9 → 14 từ; gạch đầu dòng phủ 689 → 791/926; thử lại 2/20 file; 103.464 token vào, 43.436 ra (token ra gấp ~2,8 lần v3). Lý do đổi: 6 câu Change (e) sai vì `note` mất mã (CVE, số bug) mà `text` còn.
- Mã (không đổi prompt, 2026-12-06): `sections.USE_BOILERPLATE = False` (không còn bỏ chrome của trang bằng mẫu cố định, như VersionRAG): trước đó 32 cặp section (ROS 2 và Kubernetes) bị coi là giống nhau vì banner bị xoá, làm mất 9 câu về banner EOL của ROS 2. Thử 20 tài liệu: banner EOL được ghi thành node `modify`; 637 lô nhưng chỉ 32 lần gọi thật (còn lại trúng cache); thêm khoảng 46 node nhiễu chrome (Kubernetes "Last modified…", "documentation version changed…") và mất khoảng 36 node sửa hình thức ở Node.js (chưa rõ nguyên nhân). Chưa nạp đủ 40 tài liệu.
- Danh mục tài liệu cho `query_parse_extra_m3.md` (code `query_run.World.describe_docs`, không đổi prompt, 2026-12-06): mỗi tài liệu docs thêm mô tả = tiêu đề cấp 1 + tối đa 10 tiêu đề cấp 2 của các section đang hiệu lực (≤ 300 ký tự), tài liệu changelog thêm tên sản phẩm lấy từ tiêu đề phổ biến nhất của mục thay đổi; không LLM, không luật từ khóa. Họ không có mô tả (danh mục chỉ có tên, loại, số phiên bản): đây là cải tiến thêm so với họ. Danh mục 2.945 → 7.707 ký tự, prompt phân loại ~1.609 → ~2.570 token. Thử 20 câu từng sai về chọn tài liệu: 12 trong 19 câu sai nay đúng; câu còn lại không đổi. Chưa chạy đủ 869 câu (chưa biết có làm hỏng câu đang đúng).
- Truy vấn (code, 2026-12-06): `K_CONTENT` có cờ `--k-content` (mặc định 5; đã chạy 5 và 15); `llm.roles.answer_extra_m3 = surplus_gpt_5_4_mini`, `judge_extra_m3 = surplus_gpt_5_4` trong `configs/config.dev.yaml`; thụt lề các dòng của `note` dưới bước thay đổi của chúng (sửa câu #6). Lọc theo `document` vẫn là lọc cứng, đúng chuỗi, như VersionRAG (người dùng chốt 2026-12-06).
- Nạp lại (2026-12-06): `changelog_extra_m3.md` v6 nạp đủ (38.613 node, 5,47 triệu vào + 2,28 triệu ra, 798 s); docs nạp lại với chrome tắt (2.560 node, 18 lô gọi thật); chạy 869 câu K=5 → 811/869 = 0,933 (chi tiết note 06 §9.4i). Không đổi prompt.
- `agent_extra_m3.md` (2026-12-08, bản chốt; hai agent dùng CHUNG một prompt, khác nhau chỉ ở mô tả công cụ; mã `scripts/versionqa_extra_m3/agent_tools.py` + `agent_run.py`; so với pipeline M3 như M2 extra so agent với pipeline). Agent A (vector + graph: `list_documents`, `list_versions`, `search_content`, `get_changes`, `section_history`; dùng đúng hàm truy xuất của pipeline nên K = 5 chunk, 20 mục changelog, ≤ 6 section) và agent B (file thuần: `list_files`, `grep`, `read_file`, `diff_files`; giới hạn: đọc ≤ 200 dòng và 8.000 ký tự, grep mặc định 30 tối đa 100 dòng, diff ≤ 200 dòng). gpt-5.4-mini thinking tắt, judge gpt-5.4 prompt v4, trần `max_steps` = 5 (đồng bộ với agent chính thức và M1 extra; M2 extra dùng 8, không có lý do ghi lại), 20 luồng, cache `data/llm_cache/agent_extra_m3_{a,b}<tag>`. Tune trên bộ 44 câu cũ của pipeline (hợp của `--sample 20` và `--sample 30`), 3 vòng, mỗi vòng chạy lại câu sai rồi cả bộ; câu nhiễu bỏ qua (#408 ContainsFunc):
- `agent_extra_m3.md` chạy đủ 869 câu (2026-12-08, không đổi prompt): agent A (vector + graph) 809/869 = 0,931, agent C (chỉ vector, bỏ `get_changes` và `section_history`, `--agent c`) 783 = 0,901, agent B (file text) 732 = 0,842; pipeline 811 = 0,933. Chạm trần 5 bước: A 4, C 7, B 110. Token vào trung bình mỗi câu: A 9.795, C 10.429, B 8.352. Ablation pipeline `query_run.py --no-change` (bỏ Change = bỏ graph): K=5 0,901, K=15 0,914. Bảng đủ và dữ liệu: note 06 §9.4j, §9.5; `docs/eval/18_ABLATION_COVERAGE.md`.
  - Tách prompt riêng (A có catalog trong prompt, B có cấu trúc thư mục) → gộp thành MỘT prompt chung; catalog đưa vào mô tả `list_documents`, bản đồ thư mục hai cấp vào mô tả `list_files`.
  - Sửa công cụ: `get_changes` của docs thu khoảng phiên bản về một phiên bản (lỗi #624), sửa `retrieve` thành `(from, to]` rồi bỏ hẳn `version_from`/`version_to` khỏi công cụ (khoảng không giúp: câu "khi nào X thêm" không biết khoảng; không câu nào của bộ cần khoảng; pipeline phân loại ra khoảng ở 0/267 câu Change); lỗi `path` trả thư mục cha gần nhất; mô tả `list_files` có ví dụ đường dẫn thật và dặn không tự ghép tên file, ghi phiên bản dạng có dấu chấm.
  - Prompt: tìm bằng từ khóa của chính câu hỏi (mô tả `query` dặn chép nguyên câu hỏi, vì agent viết lại truy vấn làm trượt đoạn đúng, #175); đọc cả đoạn; trả lời đủ mọi vế; giải thích "vì sao" từ văn bản (bản đầu dặn "nói không có lý do" bị judge phạt, #355); đối chiếu bản nháp với mọi thứ công cụ trả về; có thông tin liên quan thì dùng (như prompt trả lời của pipeline); mô tả `get_changes` dặn nêu mọi dòng cùng một sự kiện; mô tả `read_file` dặn đọc cả đoạn quanh kết quả grep.
  - Kết quả 44 câu (đúng): A 40 → **42**, B 41 → **41**, pipeline 42. Số liệu: A 2,16 bước, 1,25 công cụ, 9.491 token vào, 104 ra, 0 câu chạm trần; B 3,25 bước, 2,95 công cụ, 8.046 vào, 173 ra, 6 câu chạm trần; chi tiết ở note 06 §9.4j. Các bản prompt chung trung gian được sửa tại chỗ nên không còn file riêng.
- Mã truy vấn (2026-12-08): `query_run.retrieve` với documentation và có đủ `version_from`, `version_to` lọc `seq` trong `(from, to]` (trước đó khoảng bị thu về đúng `version_to`); không đổi điểm pipeline vì pipeline không câu nào phân loại ra khoảng.

## `agent_extra_m2_text.md`, `agent_extra_m2_text_t4.md` (agent chỉ text ECT-QA, M2 extra, 2026-12-08)

Agent chỉ text (không vector, không graph, không sự kiện đã trích): đọc thẳng transcript bằng `list_files`, `grep`, `read_file` (`scripts/ect_extra_m2/agent_text_tools.py`). Chép nguyên văn `agent_extra_m2.md` (t3) và `agent_extra_m2_t4.md` (t4), chỉ đổi 13 dòng phụ thuộc công cụ (không còn nhắc `search_events`, `timeline`, `compare_values`, `coverage`, `event_id`, `[MULTI-QUARTER]`); luật từ chối, so sánh, định dạng `Checks/Refusal/Answer`, danh sách công ty giữ y hệt. Không tune; chưa chạy. Mục đích: bậc "chỉ text" của thang agent (`docs/eval/18_ABLATION_COVERAGE.md`).
