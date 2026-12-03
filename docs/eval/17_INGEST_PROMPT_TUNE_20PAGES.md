# 17. Tune prompt ingest Cơ chế 1: 20 trang, Qwen2.5-14B và GPT-4o-mini (2026-12-02)

Mục đích: đo xem prompt ingest (gán `[start, end]` cho từng chunk) có làm chunk chứa đáp án bị bộ lọc thời gian loại nhầm hay không, và so Qwen2.5-14B-Instruct-AWQ với GPT-4o-mini trên cùng prompt. Chỉ ingest, chưa chạy truy hồi hay profiler. Dữ liệu và script ở `docs/eval/17_ingest_prompt_tune/`.

## 1. Thiết lập

- **Trang:** 20 trang đầu của danh sách A (`pages_run20.txt`; danh sách A có 60 trang trong `pages_A_60.txt`, B có 30 trang trong `pages_B_30.txt`, B chưa dùng). Đều thuộc `C/dev.hard` (TimeQA, nhóm C hard), ngoài test.
- **Chunk:** 416 chunk (chia theo repo: tiêu đề `doc.title | section.title` gắn đầu chunk), ingest theo lô một trang mỗi lần gọi.
- **Câu hỏi:** 66 câu dev.hard thuộc 20 trang (`questions_20pages.jsonl`); 60 câu chấm được, 6 câu bỏ vì không đọc ra mốc thời gian trong câu hỏi bằng regex. Mỗi câu có 1 chunk vàng, 39 chunk vàng khác nhau trong 60 câu.
- **Model:** Qwen2.5-14B-Instruct-AWQ qua vLLM trên Kaggle (profile `kaggle_qwen`); GPT-4o-mini qua Surplus (profile `surplus_gpt_4o_mini`). Nhiệt độ 0, không thinking, `structured_output: false`, cache riêng mỗi lần chạy (`data/llm_cache/ingest_*`).
- **Prompt:** `ingest_m1.md` (bản v3 trong `src/tam/llm/prompts/ingest_m1.md`), `ingest_extra_m1_q1.md` (v3 cộng 2 quy tắc: trả đủ mục cho mọi chunk; ngày viết dạng chuỗi), `ingest_extra_m1_q2.md` (q1 cộng quy tắc liệt kê mọi mốc của chunk trước khi chọn `end`, và 3 ví dụ).
- **Chỉ số "lọc nhầm":** chunk vàng của câu hỏi bị bộ lọc loại, tức khoảng `[start, end]` do LLM gán không phủ mốc hỏi (`start` sau đầu trên của mốc hỏi; `end` trước đầu dưới), hoặc chunk không có `start` (`no_time`, `llm_error`). Chunk vàng định vị bằng offset đoạn (xem `scripts/score.py`). Đây là chỉ số tự định nghĩa, không phải chỉ số của DyG-RAG.

## 2. Kết quả (60 câu chấm được, 416 chunk)

| Lần chạy | Model | Prompt | Lọc nhầm | `end` trước mốc hỏi | `start` sau mốc hỏi | `no_time` | `llm_error` |
|---|---|---|---|---|---|---|---|
| base | Qwen | v3 | 31/60 = 51,7% | 12 | 4 | 8 | 7 |
| q1 | Qwen | q1 | **22/60 = 36,7%** | 17 | 3 | 2 | 0 |
| q2 | Qwen | q2 | 23/60 = 38,3% | 18 | 2 | 3 | 0 |
| gpt_q2 | GPT-4o-mini | q2 | 27/60 = 45,0% | 19 | 5 | 3 | 0 |

Tính theo chunk vàng khác nhau (39 chunk): base 21, q1 17, q2 18, gpt_q2 21 chunk vàng bị lọc nhầm (54%, 44%, 46%, 54%).

Chỉ số phụ trên toàn bộ 416 chunk (`results.json`):

| Lần chạy | `start` null | `end_status` known | unknown | ongoing | `llm_error` |
|---|---|---|---|---|---|
| base | 192 | 145 | 267 | 4 | 79 |
| q1 | 121 | 151 | 262 | 3 | 0 |
| q2 | 80 | 194 | 220 | 2 | 0 |
| gpt_q2 | 126 | 127 | 287 | 2 | 0 |

`end_status=unknown` gồm cả chunk không có `start` (không có mốc nào). Chỉ tính chunk có `start`: base 75, q1 141, q2 140, gpt_q2 161 chunk có `end` không xác định. `unknown` không phải lỗi: chunk có `end` null không bị lọc theo đầu `end`; nó chỉ làm khoảng gán rộng hơn. Lỗi "lọc nhầm" nằm ở `end` đã gán nhưng sai (sớm hơn thực tế).

## 3. Kiểm thống kê (McNemar trên cặp câu, `results.json`)

| So | Chỉ lần A sai | Chỉ lần B sai | Cùng sai | p (hai phía, kiểm nhị thức) |
|---|---|---|---|---|
| base so q1 | 12 | 3 | 19 | 0,035 |
| base so q2 | 14 | 6 | 17 | 0,115 |
| q1 so q2 | 8 | 9 | 14 | 1,000 |
| q2 (Qwen) so gpt_q2 | 6 | 10 | 17 | 0,454 |

- q1 giảm lọc nhầm so với base có ý nghĩa ở mức 0,05 (p = 0,035), nhưng mẫu nhỏ (60 câu, 20 trang) và mọi câu của cùng một trang không độc lập, nên p thực tế lỏng hơn.
- q2 so q1, và Qwen so GPT-4o-mini trên q2: không có bằng chứng khác biệt (p lần lượt 1,000 và 0,454). Không được kết luận model hay prompt nào tốt hơn từ các cặp này.
- Qwen và GPT-4o-mini sai chủ yếu ở cùng 17 câu (cùng chung nhóm lỗi `end` trước mốc hỏi), phần còn lại tản ra ở mỗi bên.

## 4. Nhóm lỗi còn lại ở q2 (đã đọc từng ca)

- Chunk là một mục của danh sách hoặc một giai đoạn (Ministry of Economy, Peter Lorimer, Ola Kamara, Crawford): LLM gán đúng năm của sự kiện trong chunk nhưng nhãn vàng phủ cả giai đoạn sau, vì tình huống kéo dài đến khi có sự kiện kế. Prompt cấm đoán `end`, nên `end` bị đặt bằng năm của sự kiện.
- `end` nằm ở chunk khác hoặc không có trong văn bản (Hoyer, Parliament House, Dina Merrill `no_time`).
- Nhãn vàng `time_start`/`time_end` kiểu Wikidata, đôi khi rộng hơn văn bản (Ola Kamara, Jonny Brain); chỉ dùng như gợi ý.

## 5. Lưu ý khi dùng trong báo cáo

- Chỉ 20 trang, 60 câu, một lần chạy mỗi cấu hình (không đo nhiễu giữa các lần chạy theo quy định đã chốt); số trên là mẫu nhỏ trên dev.
- Cảnh báo "mốc sai định dạng" (ví dụ `1751-1753`, `1779?`) trong log: Qwen q2 có 1, GPT-4o-mini q2 có 5 (đếm dòng cảnh báo trong log chạy, log ở `local/tune_ingest/*.log`, không lưu vào repo).
- Điểm benchmark hai model và cách viết: xem mục 14.5 của `docs/research/benchmarks_for_comparison/temporal_retrieval/05_NEW_TEMPORAL_RETRIEVAL_CANDIDATES.md`.
- Tái lập: `scripts/run.py` (cần `KAGGLE_QWEN_URL`, `KAGGLE_QWEN_KEY` cho Qwen; `SURPLUS_API_KEY` cho GPT-4o-mini; không lưu khóa trong repo), `scripts/score.py --tag <tag> --pages A` (đọc `local/tune_ingest/out/`, nên chép `extractions/*.jsonl` về đó trước), `scripts/compare.py`. Script `run.py` và `score.py` là bản chạy trong `local/tune_ingest/`, đường dẫn tương đối theo gốc repo.

## 6. Đính chính cách hiểu chỉ số "lọc nhầm" (2026-12-02)

Đã đọc lại truy hồi (`src/tam/retrieval/temporal/filters.py`, `scoring.py`, `configs/config.dev.yaml: end_mode: "stored"`): bộ lọc cứng chỉ loại chunk không có `start` hoặc `start > t_req` (và `invalidated_at`, facet). `end` không phải bộ lọc cứng; nó chỉ ảnh hưởng điểm `Temporal_Score` (TH1 = 1,0 nếu phủ mốc, TH2 giảm theo năm nếu không). Với `end_mode: stored`, chunk `unknown` có `end` lưu bằng `start`; với `end_mode: open`, `unknown` và `ongoing` được coi là còn hiệu lực.

Vì vậy chỉ số "lọc nhầm" ở mục 2 gộp hai việc khác nhau. Tách ra (60 câu, 20 trang A):

| Lần chạy | Lỗi bộ lọc cứng (start sau mốc hỏi + no_time + llm_error) | `end` trước mốc hỏi, `end_mode` stored | `end` trước mốc hỏi, `end_mode` open (chỉ chunk `known`) |
|---|---|---|---|
| base (Qwen, v3) | 19/60 | 12 | 4 |
| q1 (Qwen) | 5/60 | 17 | 3 |
| q2 (Qwen) | 5/60 | 18 | 5 |
| gpt_q2 (GPT-4o-mini) | 8/60 | 19 | 5 |
| gpt_q3 (GPT-4o-mini, thêm trường `dates`) | 8/60 | 18 | 5 |

Đọc: lỗi bộ lọc cứng (chunk vàng bị loại hẳn) giảm từ 19 xuống 5 ở Qwen với q1/q2 và là 8 ở GPT-4o-mini; phần lớn "lọc nhầm" còn lại là `end` trước mốc hỏi, chỉ làm chunk bị chấm điểm thời gian thấp hơn chứ không bị loại, và phần này phụ thuộc `end_mode`. Số trong các mục 2 và 3 giữ nguyên làm chỉ số tổng hợp cũ; dùng bảng này khi viết về bộ lọc cứng.

## 7. Nhãn tham chiếu do Claude tự đọc (2026-12-02)

Cách làm: đọc toàn văn 39 chunk vàng (chunk chứa đáp án của 60 câu chấm được) cùng các câu hỏi và nhãn vàng TimeQA, rồi tự gán `start` và mốc `end` tối thiểu theo luật của prompt v3 (`start` là mốc sớm nhất, `end` không sớm hơn mốc muộn nhất mà các sự việc của chính chunk nêu; chunk mở đầu là cả vòng đời). **Một người đọc (Claude), chưa có người đọc thứ hai**, nên chỉ dùng để tune, chưa phải tập kiểm độc lập. File: `reference_labels.json`; chấm bằng `scripts/score_ref.py` (không gọi LLM).

Đạt khi năm `start` trùng nhãn và `end` không sớm hơn `ref_end_min` (hoặc chunk `ongoing`). Chunk Ola Kamara #1 không có năm trong văn bản nên bỏ (38 chunk).

| Lần chạy | Đạt cả hai | `start` đúng | `end` đủ |
|---|---|---|---|
| base (Qwen, v3) | 14/38 | 18 | 21 |
| q1 (Qwen) | 16/38 | 23 | 25 |
| q2 (Qwen) | **21/38** | 29 | **25** |
| gpt_q2 (GPT-4o-mini) | 16/38 | 30 | 21 |
| gpt_q3 (GPT-4o-mini, trường `dates`) | 20/38 | **34** | 21 |

Mô hình hay sai: GPT-4o-mini đặt `end = start` ở chunk nhiều mốc (Emerson, Jonny Brain #0, Ola Kamara, Abbot, Crawford); Qwen co `end` về mục đầu của danh sách hoặc giai đoạn (Lorimer, Ministry, Parliament House); cả hai bỏ sót mốc muộn trong cùng chunk (Crawford 1850–51, Lorimer #4, Bowes 1852) và không gán mốc cho hai chunk Dina Merrill dù có ngày. Hai chunk vàng không đủ mốc trong văn bản (Dubček #7 chỉ có 1948 trong khi nhãn vàng nhắc 1939; Ola Kamara #1).

Từng chunk (nhãn của mình; `ref_end_min` là mốc `end` tối thiểu; ✓/✗ theo tiêu chí trên):

| Chunk | `start` | `ref_end_min` | q2 (Qwen) | | gpt_q3 | |
|---|---|---|---|---|---|---|
| Alexander_Dubček#0 | 1921-11-27 | 1992-11-07 | 1921-11→1992-11 | ✓ | 1921-11→1969-04 | ✗ |
| Alexander_Dubček#7 | 1948 | 1948 | 1948-01→1969-04 | ✓ | 1948-01→1948-12 | ✓ |
| Alexander_Dubček#31 | 1989 | 1989 | 1989-01→1989-12 | ✓ | 1989-01→1989-12 | ✓ |
| Alexander_Dubček#35 | 1992 | 1992 | 1992-01→1992-11 | ✓ | 1992-01→1992-12 | ✓ |
| Andreas_Stratos#0 | 1905 | 1981-08-30 | 1905-01→1981-08 | ✓ | 1905-01→1981-08 | ✓ |
| British_Rail_Class_56#2 | 1976 | 1984 | 1976-01→1984-12 | ✓ | 1976-01→1984-12 | ✓ |
| Craig_Emerson#9 | 2007-12-03 | 2009-06 | 2007-12→2013-12 | ✓ | 2007-12→2007-12 | ✗ |
| Craig_Emerson#10 | 2010-09-14 | 2012-10-28 | 2010-09→2013-12 | ✓ | 2010-09→2010-09 | ✗ |
| Craig_Emerson#11 | 2013-03 | 2013-06 | 2013-06→2013-12 | ✓ | 2013-03→2013-12 | ✓ |
| Dina_Merrill#12 | 1946 | 1986 | null | ✗ | null | ✗ |
| Dina_Merrill#13 | 1989 | 2017-05-22 | null | ✗ | null | ✗ |
| Ferdinando_Fuga#0 | 1699-11-11 | 1782-02-07 | 1699-11→1782-02 | ✓ | 1699-11→1782-02 | ✓ |
| Givanildo_Oliveira#1 | 1969 | 1983 | 1969-01→1983-12 | ✓ | 1969-01→1983-12 | ✓ |
| Henriette_Wegner#0 | 1805-10-01 | 1875-11-25 | 1805-10→1875-11 | ✓ | 1805-10→1875-11 | ✓ |
| John_Bowes_(art_collector)#8 | 1832 | 1852 | 1832-01→1847-12 | ✗ | 1832-01→1847-12 | ✗ |
| John_Mark_Gannon#9 | 1953-11-25 | 1966-12-09 | 1920-08→1966-12 | ✗ | 1953-11→1966-12 | ✓ |
| Jonny_Brain#0 | 1983-02-11 | 2013-07 | 1983-02→2014-03 | ✓ | 1983-02→1983-02 | ✗ |
| Jonny_Brain#3 | 2006-06 | 2006-11-25 | 2006-06→2006-11 | ✓ | 2006-11→2006-11 | ✓ |
| Louis-Abraham_van_Loo#8 | 1686 | 1694 | 1687-01→1694-12 | ✗ | 1686-01→1694-12 | ✓ |
| Louis-Abraham_van_Loo#9 | 1695 | 1698 | 1695-01→1698-12 | ✓ | 1695-01→1698-12 | ✓ |
| Louis-Abraham_van_Loo#10 | 1699 | 1712 | 1699-01→1712-12 | ✓ | 1699-01→1712-12 | ✓ |
| Marco_Andreolli#1 | 2003 | 2006-11-29 | 2003-01→2007-07 | ✓ | 2003-01→2006-11 | ✓ |
| Marco_Andreolli#2 | 2007-07-27 | 2009-06 | 2007-07→2010-08 | ✓ | 2007-07→2008-12 | ✗ |
| Ministry_of_Economy_and_Finance_(South_Korea)#17 | 2002-04 | 2014-07 | 2002-01→2002-12 | ✗ | 2002-01→2008-12 | ✗ |
| Ministry_of_Economy_and_Finance_(South_Korea)#18 | 2014-07 | 2016-01 | 2008-01→2008-12 | ✗ | 2014-01→2016-12 | ✓ |
| Ministry_of_Economy_and_Finance_(South_Korea)#19 | 2016-01 | 2018-12 | 2014-01→2014-12 | ✗ | 2016-01→2018-12 | ✓ |
| Ola_Kamara#1 | – | – | 1989-10→1989-10 | – | null | – |
| Ola_Kamara#4 | 2009 | 2009 | 2009-01→2012-12 | ✓ | 2009-01→2009-12 | ✓ |
| Ola_Kamara#9 | 2012 | 2013-06 | 2013-01→2013-12 | ✗ | 2012-01→2012-12 | ✗ |
| Ola_Kamara#10 | 2013 | 2013 | 2013-01→2013-12 | ✓ | null | ✗ |
| Ola_Kamara#12 | 2015-01-28 | 2015-08-04 | 2015-01→2015-12 | ✓ | 2015-01→2015-01 | ✗ |
| Parliament_House,_Melbourne#1 | 1855 | 1927 | 1855-01→1855-12 | ✗ | 1855-01→1927-12 | ✓ |
| Peter_Lorimer#4 | 1962-05 | 1962-09-29 | 1962-05→1962-05 | ✗ | 1962-05→1962-05 | ✗ |
| Peter_Lorimer#9 | 1979 | 1983-01 | 1979-05→1979-05 | ✗ | 1979-01→1983-12 | ✓ |
| Peter_Lorimer#10 | 1983 | 1986 | 1983-05→1983-05 | ✗ | 1983-01→1985-06 | ✗ |
| Samuel_W._Crawford#4 | 1846 | 1851 | 1846-01→1846-12 | ✗ | 1846-01→1846-12 | ✗ |
| Steny_Hoyer#4 | 1963 | 1966 | 1960-01→1960-12 | ✗ | 1963-01→1963-12 | ✗ |
| William_Wright_Abbot#2 | 1939 | 1946 | 1922-05→2009-08 | ✗ | 1939-01→1939-12 | ✗ |
| William_Wright_Abbot#3 | 1946 | 1953 | 1946-01→1946-12 | ✗ | 1953-01→1953-12 | ✗ |

## 8. 20 trang từ kho `tune` cũ của Cơ chế 1: GPT-4o-mini so với nhãn ingest cũ (2026-12-02)

Chọn 20 trang ngẫu nhiên (seed 42) trong các trang `tune` có câu hỏi và có 15–45 chunk (`pages_T20_tune.txt`): 541 chunk, 32 câu (`tune20_cases.json`, mỗi câu có `gold_chunk_ids`). Chunk dựng lại bằng mã hiện tại **khớp 20/20 trang** với chunk của kho cũ `dataset/organized/vector/tune/chunks.jsonl`. Chạy GPT-4o-mini (Surplus, ghim nhà cung cấp OpenAI) với prompt q2 (`gpt_tq2`) và q3 (`gpt_tq3`); không rõ model nào đã gán nhãn cũ (tệp không ghi model).

Token và tốc độ (đo bằng callback, chỉ tính lần gọi thật): q2 vào 191.221 / ra 33.775 / cache đọc 29.568, 63,9 giây; q3 vào 194.110 / ra 35.232 / cache đọc 29.568, 51,3 giây (12 luồng). Giá niêm yết khoảng 0,05 USD mỗi lần; Surplus tính khoảng 13% (ước tính).

Khác biệt lớn nhất so với nhãn cũ: **160/541 chunk (30%) nhãn cũ có mốc mà GPT-4o-mini trả không có mốc** (13 chunk ngược lại; 77 chunk cả hai không mốc). Nhãn cũ thường gán mốc cho chunk không có ngày riêng bằng ngữ cảnh của trang (Luftflotte 3 danh sách máy bay 1939–1944, Volvo 9700 #26 năm 2013); GPT-4o-mini với prompt q2/q3 trả "No date anywhere in the document for this fact". Chunk không mốc bị bộ lọc cứng loại khi truy hồi theo thời gian, nên đây là điều cần xử lý.

Chấm theo nhãn tham chiếu do Claude tự đọc 24 chunk vàng có mốc (`reference_labels_tune20.json`; 3 chunk không có ngày trong văn bản bị bỏ; một người đọc, chưa độc lập; script `scripts/score_ref_tune.py`):

| Nguồn nhãn | Đạt cả hai | `start` đúng | `end` đủ |
|---|---|---|---|
| nhãn cũ (kho M1) | **18/24** | 22 | **19** |
| GPT-4o-mini q2 | 14/24 | **23** | 14 |
| GPT-4o-mini q3 | 14/24 | **23** | 15 |

Nhãn cũ cũng có lỗi (Toungoo #5 không mốc dù có 1485–1599; GMMTV #1 `end` bằng `start`; Quelli che... il Calcio #1 `end` 1993 dù văn bản có chuỗi đến 2017 và "from 2017"), nhưng ở mẫu này nhãn cũ vẫn đạt nhiều hơn GPT-4o-mini hai bản prompt hiện tại, chủ yếu ở `end` (GPT hay đặt `end = start` ở chunk `unknown`).

## 9. Lần tune q4 trên GPT-4o-mini (2026-12-02)

`ingest_extra_m1_q4.md` = q3 cộng hai quy tắc: (1) chunk không có ngày riêng nhận mốc từ chunk cùng mục hoặc chunk kế cận (kèm ví dụ danh sách "Fighters"); (2) chunk có từ hai năm khác nhau trở lên thì `end` bắt buộc có giá trị (mốc muộn nhất). Chạy GPT-4o-mini, 12 luồng, cache riêng (`gpt_tq4`, `gpt_q4`).

Token và tốc độ (đo bằng callback): 20 trang `tune`: vào 211.575, ra 38.220, cache đọc 45.184, 73,4 giây; 20 trang dev.hard A: vào 168.223, ra 29.013, cache đọc 14.976, 47,1 giây.

| Tập | q2 | q3 | q4 |
|---|---|---|---|
| 20 trang `tune`, chunk vàng đạt cả hai (24 chunk, nhãn tự đọc) | 14 | 14 | 14 |
| 20 trang dev.hard A, chunk vàng đạt cả hai (38 chunk) | 16 | 20 | 20 |
| 20 trang `tune`, chunk không mốc (trên 541) | 237 | 219 | 212 |
| 20 trang `tune`, nhãn cũ có mốc mà mới null (trên 541) | 160 | 141 | 134 |
| 20 trang dev.hard A, lỗi lọc cứng (trên 60 câu) | 8 | 8 | 8 |

Kết luận: q4 gần như không đổi so với q3 (chỉ số trên chunk vàng bằng nhau; chunk không mốc giảm 219 xuống 212). Quy tắc kế thừa mốc từ ngữ cảnh gần như không được GPT-4o-mini tuân theo; 134/541 chunk vẫn null trong khi nhãn cũ có mốc. Hướng thử tiếp: kế thừa mốc bằng mã sau ingest (chunk null nhận khoảng của chunk gần nhất cùng mục) thay vì bằng prompt.

## 10. Suy mốc bằng mã sau ingest (`src/tam/ingestion/infer_time.py`), thử trên đầu ra GPT-4o-mini q4 (2026-12-02)

Mã có sẵn trong repo (decisions/07 đề xuất 11, mặc định tắt, không gọi LLM): `start_rule` cho chunk không có `start` lấy mốc của chunk có mốc gần nhất đứng TRƯỚC (`prev_start`: lấy `start` của nó; `prev_end`: lấy `end` nếu `known`; `prev_end_cap`: như `prev_end` nếu khoảng không quá 10 năm); `end_rule = next_start` cho chunk có `end` không rõ (`unknown`) lấy `start` của chunk có mốc kế tiếp sau nó (nếu muộn hơn). Chunk được suy mang cờ `time_inferred`. Script thử: `scripts/inherit_test.py` (tag `gpt_tq4` và `gpt_q4`). Chỉ số: số chunk vàng đạt cả hai theo nhãn tự đọc.

| Quy tắc | Chunk vàng `tune` (24) | Chunk vàng dev.hard A (38) | Khớp năm `start` với nhãn cũ ở 134 chunk (cũ có mốc, GPT null) |
|---|---|---|---|
| không suy (q4 gốc) | 14 | 20 | 0 |
| `prev_start` | 14 | 20 | 58 |
| `prev_end` | 14 | 21 | 31 |
| `prev_end_cap` | 14 | 21 | 35 |
| `prev_start` + `next_start` | 18 | 28 | 58 |
| `prev_end_cap` + `next_start` | 18 | 29 | 35 |

Nhãn cũ (kho M1) đạt 18/24 trên chunk vàng `tune`; `prev_start` + `next_start` đưa GPT-4o-mini lên 18/24 (cùng mức) và dev.hard A từ 20 lên 28/38.

Đọc: phần cải thiện chủ yếu đến từ `next_start` (sửa `end = start` ở chunk `unknown`), không phải từ việc gán mốc cho chunk không mốc (`start_rule` không đổi điểm chunk vàng vì chunk vàng hầu hết đã có mốc). Lưu ý phép chấm: tiêu chí "end không sớm hơn mốc muộn nhất" không phạt `end` quá dài, mà `next_start` làm `end` dài; chưa đo tác hại của `end` dài lên truy hồi thật. Nhãn tham chiếu do một người đọc (Claude) gán, chưa độc lập.

## 11. Lần tune q5 (few-shot đầy đủ) trên GPT-4o-mini (2026-12-02)

`ingest_extra_m1_q5.md` = q4 cộng mục "Worked examples in the full output format": hai tài liệu mẫu tự bịa (Tomas Brandt 6 chunk, Port of Valmora 6 chunk), mỗi tài liệu có đầu vào `[i] ...` đúng định dạng và JSON đầu ra đầy đủ mọi trường (trường `dates` viết trước `start`). Các ví dụ nhắm các lỗi đã thấy: chunk giới thiệu có sự nghiệp, `end` từ chunk khác, danh sách có ngày, chunk không ngày thừa kế mục cùng tiêu đề, `ongoing` có cụm bằng chứng, dòng trích dẫn. GPT-4o-mini, 12 luồng, cache riêng (`gpt_tq5`, `gpt_q5`).

Token và tốc độ (đo bằng callback): `tune` 20 trang: vào 255.886, ra 50.777, cache đọc 43.008, 70,6 giây; dev.hard A 20 trang: vào 222.581, ra 41.212, cache đọc 27.904, 66,0 giây.

| Chỉ số (nhãn tự đọc) | q3 | q4 | q5 | q5 + `prev_start` + `next_start` |
|---|---|---|---|---|
| dev.hard A 20 trang: chunk vàng đạt cả hai (38) | 20 | 20 | **28** | **31** |
| dev.hard A: `start` đúng / `end` đủ | 34 / 21 | 34 / 21 | 31 / **30** | |
| dev.hard A: `end` trước mốc hỏi (stored, trên 60 câu) | 18 | 20 | **10** | |
| dev.hard A: lỗi lọc cứng (trên 60 câu) | 8 | 8 | 9 | |
| `tune` 20 trang: chunk vàng đạt cả hai (24) | 14 | 14 | 15 | **18** |
| `tune`: `start` đúng / `end` đủ | 23 / 15 | 23 / 14 | 20 / 16 | |
| `tune`: chunk GPT không mốc mà nhãn cũ có mốc (trên 541) | 141 | 134 | 150 | |

Đọc: few-shot đầy đủ giảm mạnh lỗi `end` trên dev.hard A (đạt 20 lên 28, `end` trước mốc hỏi 20 xuống 10), và cộng suy mốc bằng mã lên 31/38. **Lưu ý rò rỉ tune:** ví dụ tự bịa nhưng quy tắc và ví dụ được viết sau khi xem lỗi chính 20 trang A này, nên số trên A là số tune (dễ lạc quan). Tập `tune` 20 trang chỉ tăng 1 chunk (14 lên 15; `start` đúng giảm 23 xuống 20, `end` đủ tăng 14 lên 16), nên mức cải thiện ngoài tập tune nhỏ hơn nhiều. Chunk không mốc còn tăng nhẹ (225), nên vấn đề kế thừa mốc chưa giải quyết bằng prompt; mã suy mốc cho 18/24 trên `tune`. Cần kiểm trên tập chưa dùng (danh sách B, 30 trang) trước khi kết luận.

## 12. Đọc kỹ lỗi của q5 (2026-12-02, không gọi LLM mới)

Đọc đầu ra thô trong cache và nhãn của 9 chunk vàng `tune` mà q5 còn sai:
- **Đính chính:** trường `dates` KHÔNG được lưu: schema `ChunkTime` (`src/tam/ingestion/time_extraction.py`) không có trường `dates`, pydantic bỏ qua trường lạ nên cache chỉ chứa đối tượng đã phân tích; cả 937 mục (q3) và 944 mục (q5) có `dates` = null. Vì vậy không biết model có điền `dates` không, và nhận định trước đó "model không điền `dates`" ở ca Humongous là sai. Muốn quan sát phải thêm trường vào schema cục bộ.
- **`end` bỏ trống dù lý do nêu mốc muộn** (Humongous #6, Telekids #1, #2): câu mô tả `reason_end_date` trong prompt có quy tắc "nếu lý do nói không có gì cho biết nó đã dừng thì `end` phải null"; model chép cụm đó rồi bỏ trống `end` dù chunk có nhiều mốc, mã lưu `end` = `start`. Số mục có lý do nói "latest/later/continue" mà `end` null và `ongoing` false: q3 165/937 (17,6%), q5 48/944 (5,1%).
- **`ongoing` bị mã hạ**: Quelli #1 model trả `ongoing` đúng với bằng chứng "from 2017", mã hạ vì bằng chứng thiếu dấu hiệu còn hiệu lực (`_ONGOING_CUES`, chủ ý của decisions/02). Meet the Press #2 ("moderator since 2014") model đặt `end` 2014, không `ongoing`: lỗi model.
- **Nhãn lệch sang chunk kế tiếp:** Sirotkin chunk 9, 10, 11 (nội dung 2014/2015, 2015, 2016) bị gán 2015, 2016, 2017. Đếm trên các chunk có năm trong văn bản mà `start` không nằm trong đó: `tune` q5 29 chunk, trong đó 12 khớp năm của chunk SAU (1 khớp chunk trước); q3 là 23 chunk với 5 khớp chunk sau; dev.hard A q5 là 24 chunk với 4 khớp sau (phép đếm thô, văn bản chunk lưu chỉ 300 ký tự đầu). Dấu hiệu lệch chỉ số theo lô 30 chunk ở trang dài (Sirotkin, Volvo 9700), tăng ở q5 (output dài hơn). Cách thử: giảm `batch_size` (mặc định 30) hoặc thêm trường neo (vài chữ đầu của chunk).
- **Không có ngày thì null** (Oxenstierna #18 có "in 1804" nhưng trả null kèm lý do chép từ ví dụ trích dẫn).

## 13. q6 (sửa mô tả `reason_end_date`, thêm ví dụ "since YEAR", lưu `dates`) trên `tune` 20 trang (2026-12-02)

GPT-4o-mini, 12 luồng, cache riêng. `gpt_tq6` lô 30 chunk; `gpt_tq6b12` cùng prompt, lô 12 chunk.

| | q5 (lô 30) | q6 (lô 30) | q6 (lô 12) |
|---|---|---|---|
| chunk vàng đạt cả hai (24) | 15 | 12 | 11 |
| `start` đúng / `end` đủ | 20 / 16 | 21 / 13 | 20 / 14 |
| mục "lý do muộn/tiếp diễn mà `end` null" | 48/944 (dev+tune) | 53/530 | 34/537 |
| token vào / ra, giây | 255.886 / 50.777, 70,6 | 259.072 / 50.546, 77,3 | 476.656 / 54.392 (cache đọc 407.808), 82,8 |

Kết luận: sửa mô tả `reason_end_date` KHÔNG cải thiện (12 so với 15); giảm lô xuống 12 giảm mục lý do-muộn-mà-end-null (53 xuống 34) nhưng điểm vàng không tăng (11), nên lệch chỉ số theo lô không phải nguyên nhân chính của điểm thấp; lô nhỏ tốn gấp đôi token vào. Trên 24 chunk một chunk là 4 điểm phần trăm nên chênh 11 đến 15 nằm trong dao động, không kết luận hơn được. Không dùng q6; không chạy lần hai (quy tắc không đo nhiễu). Giữ q5 làm bản tốt nhất đến nay; nhãn M1 cũ vẫn cao hơn (18/24) trên `tune`.

## 14. q5 trên 20 trang `tune` mới (T20b) so với ingest M1 gốc (2026-12-02)

20 trang khác hoàn toàn với T20, A và B (319 chunk, 27 câu, 8 domain; chọn ngẫu nhiên seed 42 trong 37 trang có chunk khớp kho cũ). Nhãn tham chiếu (`reference_labels_tune20b.json`, 24 chunk vàng, 23 chấm được) viết TRƯỚC khi xem đầu ra; một người đọc (Claude), một số `ref_end_min` lỏng (chỉ cần phủ mốc nêu trong chunk). Chạy một lần, GPT-4o-mini, 12 luồng, thinking tắt: 188.658 vào, 30.880 ra, cache đọc 6.144, 55,6 giây. Script `scripts/score_ref_tune20b.py`, trang `pages_T20b_tune.txt`.

| (23 chunk vàng) | M1 gốc | q5 GPT-4o-mini |
|---|---|---|
| đạt cả hai | **16** | 14 |
| `start` đúng | 19 | 18 |
| `end` đủ | 16 | 17 |
| chunk không mốc (trên 319) | 56 (17,5%) | **115 (36,0%)** |

Sai của q5 (9 chunk): 3 chunk trả null/`end`=`start` (Batty #6, Eastern Army #11, Milan #4 với `end` = `start`); 3 `start` sai do lấy mốc muộn trong chunk (Exxon 2008, TU Leuna 1909, Mellon #6 2009); Sevilla `end` 2008 thiếu 2009; Talk im Turm `end` 1990 thiếu 1991; FOMR không nhận `ongoing` ("since 2018" ở dòng cuối danh sách). Chỗ q5 tốt hơn gốc: World Union (gốc 1926-1926), Batty #5, Downs #18, Konrad Wolf (gốc null). Mô hình gốc không rõ.

Đọc: ngoài tập đã tune, q5 không hơn M1 gốc mà hơi kém (14 so với 16 trên 23 chunk, chênh 2 chunk, chưa kết luận khác biệt), cùng kết luận với T20 (15 so với 18). Điểm yếu rõ nhất không nằm ở chunk vàng mà ở toàn kho: q5 để 36% chunk không mốc, gấp đôi gốc (82 chunk gốc có mốc mà q5 null; 23 chiều ngược lại). Chunk không mốc bị lọc cứng khỏi truy hồi, nên đây là rủi ro lớn hơn điểm vàng. Hướng chưa thử: kế thừa mốc bằng mã (đã đưa T20 từ 15 lên 18) hoặc ép model trả mốc cho chunk không ngày (q4 đã thử bằng prompt, không giảm).

## 15. Mã gán mốc trên T20b (q5), đã đọc chunk (2026-12-02, không gọi LLM)

**Suy mốc từ chunk lân cận** (`prev_start` + `next_start`, `infer_time.py`): suy 139 chunk nhưng **chunk vàng không tăng** (14/23). Trong 73 chunk mà nhãn M1 cũ có mốc còn q5 null, chỉ 25 trùng năm `start` với cũ. Đọc 16 chunk bất đồng: suy mốc thường sai khi chunk đứng trước mốc q5 bỏ sót (Rezidor #7 "April 2005" suy 1995; Mellon #9 "late June 2013" suy 2009), hoặc chunk cùng mục nhưng chunk có mốc gần nhất ở mục khác (TU Leuna "Restructuring" suy 1964). Hai chunk vàng suy sai: Batty #6 (suy 1966, văn bản có "In 1990") và Eastern Army #11 (suy 2000, văn bản có 1941). Kết luận trên T20b: không dùng.

**Phát hiện chính khi đọc:** trong 115 chunk q5 trả null, 26 chunk **có năm ngay trong văn bản** (model bỏ sót, không phải chunk không có ngày); 89 chunk không có năm nào. Quy tắc regex "`start` = năm sớm nhất, `end` = năm muộn nhất trong chunk" cho các chunk bỏ sót này: trùng năm `start` của nhãn cũ 21/24 (trong 24 chunk nhãn cũ có mốc), `end` 11/24 (end khác nhiều vì cũ lấy mốc ngoài chunk). Áp dụng vào chunk vàng: **16/23** (Batty #6 và Eastern Army #11 được cứu), bằng M1 gốc (16/23). Số chunk không mốc 115 xuống 89 (27,9%, gốc 17,5%). Lưu ý: regex nhặt cả năm trong trích dẫn (Fulk #24 "Sources ... 1932, 1984"), và chỉ thay đổi các chunk model bỏ sót; kiểm trên T20 và A để biết có ổn định chưa.

**89 chunk không năm:** nhãn cũ vẫn gán mốc cho 58 chunk trong số này. Đọc mẫu 14: một số hợp lý nhờ ngữ cảnh mục (Exxon #5 oil spill 1989, Diane Downs #9 vụ bắn 1983), một số không kiểm được từ văn bản (Swedish AF "Currently Lund University" cũ 1996; Federal Office phần giới thiệu cũ 1953; Fulk #18 cũ 1089 đến 1143). Chunk không năm không có chân lý từ văn bản, nên không chấm được; đây là chỗ nhãn cũ không chắc đúng.

## 16. Quy tắc regex trên ba tập, và vì sao LLM bỏ sót ngày có sẵn (2026-12-02, không gọi LLM)

Script `scripts/regex_rescue.py`: chunk q5 trả không mốc mà văn bản có năm thì `start` = năm sớm nhất, `end` = năm muộn nhất (`known`).

| q5, nhãn tự đọc | chunk vàng trước → sau | chunk không mốc trước → sau |
|---|---|---|
| T20b (tune mới) | 14/23 → **16/23** (M1 gốc 16/23) | 115/319 → 89 (cứu 26) |
| T20 (tune) | 15/24 → **17/24** (M1 gốc 18/24) | 225/541 → 187 (cứu 38) |
| A20 (dev.hard) | 28/38 → **30/38** | 104/416 → 79 (cứu 25) |

Nhất quán trên cả ba tập: cộng 2 chunk vàng. Hạn chế: lấy cả năm trong trích dẫn và số nhà; `end` lấy mốc muộn nhất trong chunk (không dùng mốc ngoài chunk).

**Vì sao LLM không gán dù chunk có năm (T20b, 26 chunk, đọc đầu ra thô trong cache):**
- ~~11 chunk model không trả mục~~ **Đính chính (mục 17):** con số 11 là lỗi ghép lô (TU Leuna có 32 chunk, lô thứ hai bị ghép nhầm). Đếm lại khớp từng lô: chỉ **4 chunk thật sự thiếu mục** (Mellon #8-10, Rezidor #16), model dừng sớm ở cuối lô dù prompt có dòng "return exactly one item for EVERY chunk".
- 3 chunk model trả **mục rỗng** (không dates, không lý do), cả 3 ở Fulk.
- 12 chunk model trả mục có lý do kiểu "No date anywhere for this fact, and it is unrelated to a dated episode" dù chunk có "1972", "mid-2009", "1566", "1990–1998". Câu lý do này chép lại gần nguyên văn từ ví dụ few-shot (chunk "Personal life" của Brandt) trong q5: khả năng cao ví dụ làm model bắt chước kết luận "không ngày".
- **Không phải do định dạng ngày:** các năm bị bỏ là chuỗi 4 chữ số thông thường hoặc "mid-2009", "late June 2013"; prompt đã nêu định dạng `YYYY`, `YYYY-MM`, `YYYY-MM-DD`. Thêm giải thích định dạng không giải quyết nguyên nhân thật.


## 17. q7, q8 và hai sửa bằng mã trên T20b, T20, A (2026-12-02)

Đọc lại đầu ra thô: model dừng sớm ở cuối lô trên 2 trang (Mellon 8/11, Rezidor 16/17; 4 chunk), giống nhau ở q5 và q7. Ngoài ra 24 chunk (q5) và 19 chunk (q7) có năm trong văn bản mà model trả `dates` rỗng với lý do "không có ngày" (ví dụ "1560", "mid-2009", "1972").

Ba thay đổi, thử lần lượt trên T20b (một lần mỗi cấu hình, GPT-4o-mini, 12 luồng, thinking tắt):
- **q7** (q5 sửa prompt): ép quét năm trong `dates`, mục "Reading dates written in words", danh sách tự kiểm, đổi hai câu lý do mẫu. Kết quả không cải thiện: chunk vàng 13/23 (q5 14), null có năm 24 xuống 19.
- **Hỏi lại chunk thiếu** (`run.py --retry-missing`, mã gọi lại cho đúng các chỉ số thiếu, tối đa 2 lần): lấy lại đủ 4 chunk, chi phí phụ khoảng 19.000 token vào. Điểm vàng không đổi (14/23), null 115 xuống 112.
- **q8 = q7 + dòng kiểm năm bằng mã** (`run.py --year-hints`: dưới mỗi chunk thêm "(Years found in this chunk by a text scan: ...)"; prompt có mục "The year checklist under each chunk": mỗi năm phải nằm trong `dates` hoặc bị loại kèm lý do). Null có năm trong T20b: 24 xuống **1** (còn lại "1785 Massachusetts Avenue", loại đúng).

| nhãn tự đọc | q5 | q7 | **q8 (+ hỏi lại)** | M1 gốc |
|---|---|---|---|---|
| T20b (23 chunk vàng, tune mới) | 14 | 13 | **16** | 16 |
| T20 (24, tune) | 15 | | 14 | 18 |
| A20 dev.hard (38) | 28 | | **30** | không có |
| `start` đúng: T20b / T20 / A | 18 / 20 / 31 | 18 | **22 / 24 / 35** | 19 / 22 / |
| chunk không mốc: T20b / T20 (trên 319 / 541) | 112 / 225 | 110 | **100 / 207** | 56 / 90 |
| lỗi lọc cứng A (60 câu) | 9 | | **5** | |

Đọc: q8 sửa đúng chỗ đã chẩn đoán: `start` đúng tăng ở cả ba tập (T20 đạt 24/24) và lỗi lọc cứng A từ 9 xuống 5. Điểm vàng tăng 2 ở T20b và A, giảm 1 ở T20, vì `end` kém ổn định hơn (T20 mất 6 chunk do `end` = `start`, được 5 chunk khác; chunk mất: GMMTV, Imperial, Meet the Press #11, Gethard, Volvo 9700). Dòng kiểm năm khiến model hay coi năm duy nhất là mốc mở (end unknown). Cảnh báo: T20b là tập dùng để tìm lỗi, T20 và A từng dùng khi tune q2 đến q5; chưa có tập chưa thấy. Tổng ba tập: q5 57/85, q8 60/85 (chunk vàng).

Danh sách các bản prompt q1 đến q8, các sửa trong mã thử nghiệm và bảng kết quả theo bản: xem `17_ingest_prompt_tune/PROMPT_VERSIONS.md`.

## 18. Prompt M1 gốc (v3) chạy trên GPT-4o-mini: tách ảnh hưởng của model và của prompt (2026-12-02)

Câu hỏi: số chunk không mốc của q8 (T20 207/541, T20b 100/319) cao hơn nhãn M1 cũ (90/541 và 56/319); do prompt q8 hay do model? Chạy chính `src/tam/llm/prompts/ingest_m1.md` (giống hệt bản `base`, v3) trên GPT-4o-mini, schema nguyên bản của repo (`PLAIN_SCHEMA=1`, không có `dates`), không hỏi lại chunk thiếu, không dòng quét năm; một lần mỗi tập, 12 luồng, thinking tắt, cache `ingest_surplus_gpt_4o_mini_gpt_v3`.

| | M1 cũ (Gemini 3.5 flash-lite, xem mục 27) | v3 trên GPT | q8 trên GPT |
|---|---|---|---|
| T20b: chunk vàng (23) | 16 | 11 | **16** |
| T20b: không mốc / 319 | 56 | 129 | **100** |
| T20: chunk vàng (24) | 18 | 11 | **14** |
| T20: không mốc / 541 | 90 | 256 | **207** |
| T20: `llm_error` | | 27 chunk (1 trang) | 0 |

Đọc: với cùng prompt v3, GPT-4o-mini để nhiều chunk không mốc hơn nhãn cũ (129 so với 56; 256 so với 90). Phần lớn chênh lệch với nhãn cũ vì vậy đến từ **model khác**, không phải do các sửa đổi của q-prompt; q8 giảm null so với v3 trên cả hai tập (100 so với 129; 207 so với 256) và tăng chunk vàng (16 so với 11; 14 so với 11). q8 vẫn chưa bằng nhãn cũ ở T20. Quy tắc suy mốc từ chunk khác đã có sẵn trong v3 (dòng 39 và 40: dùng ngày của chunk khác khi chunk "clearly continues the same episode as a neighbouring chunk"), GPT-4o-mini áp dụng ít.

**Bổ sung (2026-12-02, người dùng xác nhận):** ingest M1 gốc (nhãn trong `dataset/organized/vector/*/chunks.jsonl`) chạy bằng **DeepSeek**, không phải GPT-4o-mini. Những chỗ trong note này ghi "model không rõ" nên đọc là DeepSeek (chưa biết chính xác phiên bản, thinking bật hay tắt). Hệ quả: so q-prompt trên GPT-4o-mini với nhãn cũ là so khác model; chênh lệch (v3 trên GPT 11/23, M1 cũ 16/23 ở T20b) đúng với kỳ vọng DeepSeek mạnh hơn. Phép so cùng model công bằng là chạy v3 và q8 trên DeepSeek (profile `opencode_deepseek_flash`, thinking tắt, cache riêng); chưa chạy.

## 19. q8 còn sai ở đâu: `end` (2026-12-02, đọc đầu ra thô, không gọi LLM mới)

Liệt kê mọi chunk vàng q8 còn sai: T20 10/24 (cả 10 là `end`), T20b 7/23 (6 `end`, 1 `start`: TU Leuna 1905 thay 1954), A20 8/38 (5 `end`, 2 `start`, 1 null). Tức **22 trong 25 lỗi là `end`**, và trong phần lớn các ca model đã tự ghi `dates` có mốc muộn nhưng để `end` rỗng:
- Federal Office #12: `dates` đến 2018, `end` null, lý do "The latest entry is 2018; nothing indicates it stopped".
- Daniel Fleetwood #7: `dates` đến 2020, `end` null, lý do "The latest date in the chunk is 2020; nothing says it stopped".
- Department of Computing #1: `dates` 1964 và 1966, `end` null. Meet the Press #11: 1953 và 1965, `end` null. Humongous #6: `dates` đến 2000, lý do "acquired by Infogrames indicates the situation ended with the acquisition" nhưng `end` null.
- Gethard, Telekids #1, Volvo #2: model đặt `ongoing` = true nhưng mã hạ vì bằng chứng thiếu dấu hiệu còn hiệu lực; còn lại `end` null thì `end` bằng `start` dù `dates` có 2 đến 3 mốc.
- Talk im Turm, Sevilla #0: `dates` ít mốc, lý do "nothing says the show ended / suggests the situation has changed" (khó hơn).
Quy tắc "hai năm trở lên thì `end` là mốc muộn nhất" có trong prompt (q5 trở đi) nhưng model không tuân thủ, như nó không tuân thủ quy tắc kế thừa mốc.

**Thử sửa bằng mã** (`scripts/end_from_dates.py`, không gọi LLM): nếu `end` rỗng, chunk không `ongoing` (kể cả bị hạ) và `dates` của chính LLM có từ hai năm khác nhau thì `end` = mốc muộn nhất trong `dates` (known). Chunk vàng:

| q8 | trước | sau | chunk đổi `end` | M1 gốc |
|---|---|---|---|---|
| T20b | 16/23 | **17/23** | 20/319 | 16/23 |
| T20 | 14/24 | **20/24** | 36/541 | 18/24 |
| A20 | 30/38 | **32/38** | 28/416 | không có |

Hạn chế quan trọng: phép chấm chunk vàng chỉ kiểm `end` không sớm hơn mốc tham chiếu, không phạt `end` quá dài, nên điểm tăng này có thể đi kèm chunk phủ thời gian rộng hơn thực tế (kéo dài khoảng hiệu lực, tăng dương tính giả khi truy hồi). Chưa kiểm bằng truy hồi thật. Cần đo `hit@5`, `mrr` trước khi nhận.

Qwen: B30 đã xong lúc 10:38 (30/30 trang, `llm_error` = 0, 2.959 giây); A60 xong lúc 09:49 (60/60 trang, 1 trang 17 chunk `llm_error`). Chưa chạy lại GPT q2 cho A60 và B30.

## 20. Qwen và GPT-4o-mini cùng prompt q2 trên 90 trang (A60 + B30), nhãn đọc tay (2026-12-02)

Cùng prompt `ingest_extra_m1_q2.md`, một lần mỗi model. Qwen2.5-14B (Kaggle, 8 luồng): A60 mất 4.034 giây, B30 mất 2.959 giây, 1 trang (Julie-Ann Russell, 17 chunk) `llm_error`. GPT-4o-mini (Surplus, 15 luồng): A60 370.981 token vào, 67.618 ra, 103 giây; B30 270.565 vào, 46.208 ra, 84 giây. Hai bản trích: `extractions/q2_A90_*`, `q2_B90_*`, `gpt_q2_A90_*`, `gpt_q2_B90_*`.

Nhãn tham chiếu: đã đọc 164 chunk vàng của A21 đến 60 và B1 đến 30 (`gold_A21_B30.json`, chunk tìm bằng offset như `score.py`), viết nhãn `reference_labels_A21_B30.json`: 144 chunk chấm được (85 A, 59 B), 20 chunk bỏ vì không có ngày hoặc mơ hồ (ví dụ chunk "Sources", "France .", năm 1945 ghi nhầm cho 1845). Quy ước như mục 7: `ref_start` = ngày sớm nhất của sự việc chunk nêu, `ref_end_min` = ngày muộn nhất chunk nêu; một người đọc, nhãn không phải chuẩn tuyệt đối. Script `scripts/score_ref_AB.py`.

| | Qwen q2 | GPT-4o-mini q2 |
|---|---|---|
| chunk vàng đạt cả hai (144) | 60 | **66** |
| `start` đúng | 96 | **125** |
| `end` đủ | **78** | 73 |
| chunk vàng không mốc | 18 | **10** |
| chỉ một bên đúng | 17 | 23 |
| McNemar chunk vàng | p = 0,430 | |
| A: đạt cả hai (85) / B (59) | 34 / 26 | 35 / 31 |

Chấm theo câu hỏi (287 câu: A 186 và B 103, `score.py`): lọc nhầm gộp Qwen 147 (51,2%), GPT 162 (56,4%), McNemar p = 0,082; lỗi lọc cứng (start muộn hơn mốc hỏi, không mốc, `llm_error`) Qwen 65, GPT 56, p = 0,150; `end` trước mốc hỏi (stored) Qwen 82, GPT 106. A60 theo câu: Qwen 86/186 = 46,2%, GPT 101/186 = 54,3%; B30: 62/103 = 60,2% ở cả hai. (Con số 84/182 ở lần báo trước là dòng tóm tắt trong log chạy; chấm lại bằng `score.py` cho 86/186.)

Đọc: ở mức chunk vàng, cùng prompt q2 hai model không khác nhau có ý nghĩa thống kê (66 so với 60, p = 0,43), nhưng profile lỗi khác nhau. GPT gán `start` đúng hơn nhiều (125 so với 96 trên 144) vì Qwen hay lấy mốc của chunk khác hoặc kiến thức ngoài (Bourges Cathedral 1195 thay 1829, Lake Station 1984 thay 1908, Packwood 1968 thay 1974). Qwen kéo `end` dài hơn nên "end đủ" cao hơn (78 so với 73) và ít bị "end trước mốc hỏi" (82 so với 106 câu), còn GPT để `end` = `start` (unknown) nhiều. Ở mức câu hỏi Qwen ít lọc nhầm hơn (147 so với 162, p = 0,08, sát ngưỡng); lỗi lọc cứng thì GPT nhỉnh hơn (56 so với 65, p = 0,15). Không có chỉ số nào cho kết luận "tương đương" rõ ràng: chênh nhỏ hoặc trái chiều, cỡ mẫu 144 chunk và 287 câu chưa đủ để loại chênh 5 điểm. Nên báo "chưa phát hiện khác biệt có ý nghĩa, profile lỗi khác nhau" và nêu hai lỗi chính của từng model.

## 21. Độ đồng thuận và tương quan giữa Qwen và GPT-4o-mini trên ingest (q2, 90 trang, 2026-12-02)

Chỉ so ingest (không truy hồi). 2.111 chunk chung (bỏ chunk `llm_error`), tính trực tiếp từ hai bản trích q2 (không dùng nhãn đọc tay):
- Cùng không mốc 462; cùng có mốc 1.163; chỉ Qwen có mốc 330; chỉ GPT có mốc 156.
- Trong 1.163 chunk cả hai đều có `start`: cùng năm 71,6%; lệch không quá 1 năm 76,0%; Pearson giữa hai năm `start` 0,940 (hệ số cao một phần vì năm trải rộng nhiều thế kỷ).
- `end`: cùng năm 53,3% (1.149 chunk cùng có `end`); cùng `end_status` 66,3%.
- Theo trang: tương quan Pearson của tỉ lệ chunk có mốc giữa hai model 0,692 (89 trang); của tỉ lệ lọc nhầm 0,613 (90 trang).

Dùng cùng các bằng chứng ở mục 20 (nhãn đọc tay, McNemar) và bảng benchmark (doc 05, mục 14.5). Giới hạn: đồng thuận 72% ở `start` và 53% ở `end` nghĩa là hai model cho nhãn khác nhau ở khoảng một phần ba số chunk; chỉ nên báo "tương quan vừa đến cao ở mức trang và mức năm, bất đồng ở chi tiết `end`".

## 22. Đánh giá độ lệch giữa Qwen và GPT-4o-mini, cách dùng trong báo cáo (2026-12-02)

**Cỡ mẫu thực dùng.** Tổng 306 câu của 90 trang (A60: 199, B30: 107); chấm được 289 (186 và 103), 17 câu bỏ vì `qtime` (regex đọc mốc câu hỏi) không hiểu cách viết ("early 1990s", "late 1930s"...); ghép cặp Qwen với GPT dùng 287 câu (hai câu trùng cặp trang và nội dung). Mức chunk dùng 144 chunk vàng đọc tay (164 chunk, bỏ 20). Hạn chế của `qtime` như nhau cho hai model nên không làm lệch phép so.

**Chênh và khoảng tin cậy (ghép cặp, GPT trừ Qwen).** Sai số chuẩn = căn(b + c − (b − c)²/n)/n, coi các câu độc lập (câu cùng trang không độc lập nên khoảng thực rộng hơn):

| Chỉ số | n | Qwen | GPT | GPT trừ Qwen | Khoảng tin cậy 95% | TOST ±5 (90%) | TOST ±10 (90%) |
|---|---|---|---|---|---|---|---|
| Chunk vàng đạt cả hai | 144 | 41,7% | 45,8% | +4,2 | −4,4 đến +12,7 | không đạt | không đạt |
| Lọc nhầm gộp (tỉ lệ sai) | 287 | 51,2% | 56,4% | +5,2 | −0,2 đến +10,7 | không đạt | đạt |
| Lỗi lọc cứng (tỉ lệ sai) | 287 | 22,6% | 19,5% | −3,1 | −6,9 đến +0,6 | không đạt | đạt |

(Hướng khác nhau: GPT có `start` đúng hơn nên ít lỗi lọc cứng hơn; Qwen kéo `end` dài hơn nên ít "end trước mốc hỏi" hơn.)

**Về con số "300 câu cho biên 5 điểm".** Công thức n ≈ 1,645²·p/δ² (p ≈ 0,27 tỉ lệ cặp bất đồng) cho nửa độ rộng của khoảng tin cậy 90% khoảng 5 điểm khi n khoảng 300; đo được là ±4,6 (sai số chuẩn 2,8), đúng dự kiến. Đó là độ chính xác của phép đo, không phải kết luận: muốn nói "chênh dưới 5 điểm" cần chênh quan sát cộng 1,645 lần sai số chuẩn dưới 5; hiện là 9,8 / 6,3 / 11,4 nên không đạt. Với chỉ số lỗi lọc cứng (chênh 3,1) cần khoảng 780 câu; chỉ số có chênh quan sát ≥ 5 thì không đạt được bằng thêm mẫu.

**Cách viết trong báo cáo.**
- Nên: "Trên 90 trang TimeQA, hai model gán cùng năm bắt đầu cho 72% chunk (76% nếu cho phép lệch một năm); tương quan theo trang r ≈ 0,6 đến 0,7; so với nhãn tham chiếu đọc tay không phát hiện khác biệt có ý nghĩa thống kê (66 so với 60 trên 144 chunk, McNemar p = 0,43); hai model sai theo kiểu khác nhau (GPT `start` đúng hơn: 125 so với 96 trên 144; Qwen `end` đủ hơn: 78 so với 73)." Kèm bảng benchmark ở doc 05 mục 14.5 làm lập luận nền.
- Không nên: "tương đương" hay "chênh dưới 5 điểm". Khoảng tin cậy chưa loại được chênh 5 đến 7 điểm; đồng thuận `end` chỉ 53% (cùng năm), `end_status` 66%.

**Cách củng cố cho riêng ingest (chưa làm, cần bạn duyệt).** (1) Chạy q8 cho cả hai model trên 90 trang, so tốt nhất với tốt nhất (Qwen khoảng 2 giờ Kaggle, GPT vài phút; nhãn đọc tay đã có); (2) khoảng tin cậy theo trang (bootstrap) cho đúng hơn; (3) một người đọc thứ hai 30 chunk để ước lượng nhiễu nhãn; (4) thêm trang (khoảng 250 trang cho 800 câu) nếu cần biên ±5.

**Ghi chú khác trong ngày.**
- Ingest M1 gốc chạy bằng DeepSeek (người dùng xác nhận); `t_unknown = 0,1` thuộc cấu hình M1 tốt nhất (`docs/eval/07`, `end_mode = decay`, `decay_from = start`), nên chunk không mốc vẫn được tìm ra với điểm thời gian cố định thấp, không bị loại hẳn.
- Hai collection Qdrant `tam_chunks_dev_tune_t40_q8`, `tam_chunks_dev_tune_t40_q8e` do mình tạo nhầm (bản sao của kho tune, đổi nhãn 860 chunk); chưa chạy `evaluate.py`; **đã xóa ngày 2026-12-02** cùng `dataset/eval/t40_subset.json` (dựng lại được bằng `scripts/build_variant_collections.py`).

## 23. Thêm mã cho q8: đo cả mặt phủ lẫn mặt nhiễu (2026-12-02, không gọi LLM mới)

Hai quy tắc mã chạy sau LLM trên đầu ra q8 đã có (`scripts/end_from_dates.py`, mới `scripts/heading_run_rule.py`, `scripts/end_rule_precision.py`):
- `end_from_dates`: `end` rỗng hoặc unknown, chunk không ongoing, `dates` của chính LLM có ≥ 2 năm khác nhau thì `end` = năm muộn nhất.
- `heading_run` (mới): các chunk liền nhau có cùng dòng tiêu đề `Title | Section` coi là một giai đoạn, `end` của mỗi chunk (không ongoing) = `end` muộn nhất trong dãy.

Chunk vàng đạt cả hai (nhãn đọc tay):

| q8 | gốc | + `end_from_dates` | + `heading_run` | M1 cũ (Gemini 3.5 flash-lite) |
|---|---|---|---|---|
| T20b (23) | 16 | 17 | **20** | 16 |
| T20 (24) | 14 | 20 | **21** | 18 |
| A20 (38) | 30 | 32 | **34** | không có |

Mặt nhiễu (mới, A20 q8, 60 câu có mốc đọc được): với mỗi câu, chunk vàng có vào Case 1 (`start ≤ mốc hỏi ≤ end`) không, và bao nhiêu chunk khác của cùng trang cũng vào Case 1 (trung bình 17,9 chunk khác mỗi câu).

| | gốc | + `end_from_dates` | + `heading_run` |
|---|---|---|---|
| chunk vàng vào Case 1 (/60) | 46 | 48 | 50 |
| chunk khác vào Case 1 (TB/câu) | 2,02 | 2,13 | **4,25** |
| chunk đổi nhãn | | 28/416 | 166/416 |

Đọc: `end_from_dates` gần như miễn phí (+0,11 chunk nhiễu mỗi câu, +2 chunk vàng). `heading_run` thêm 2 chunk vàng nhưng làm nhiễu tăng gấp đôi (đổi 40% chunk): chưa nên bật, cần đo bằng `hit@5`/`mrr` truy hồi thật. Một người đọc, A20 là tập đã dùng để tune.

Còn 10 câu sai sau `end_from_dates` (12 − 2 do chunk vàng đã đúng sau quy tắc) có 3 nguyên nhân:
1. **Giai đoạn kéo dài qua nhiều chunk, `end` chỉ ghi mốc của chunk mình** (Jonny Brain #3 Macclesfield: `end` 2006-11-25 do chấn thương, trong khi giai đoạn kéo đến 2010; Craig Emerson, Ola Kamara, Marco Andreolli). Prompt đã có quy tắc (dòng 22 "one episode still running … another chunk says it ended" và dòng 42 cùng tiêu đề) nhưng model đọc từng chunk như độc lập và lấy "mốc muộn nhất trong chunk" làm `end` (lý do hay ghi "The latest date is …, with no further events"). Cơ chế sai nằm ở chỗ **mô hình đọc theo chunk, không dựng giai đoạn**.
2. `start` sau mốc hỏi (Dubček, Gannon, Crawford): chunk nói về sự kiện sau, nhãn vàng theo offset đoạn có thể là chunk không phải bằng chứng; chưa kiểm hết, có thể là nhãn câu hỏi/offset chứ không phải lỗi ingest.
3. Không `start` (Ola Kamara #1/#10 là chunk không có ngày): thuộc quy tắc kế thừa mốc, model ít áp dụng.

Chỉnh sửa nên thử (chưa chạy, cần bạn duyệt): thay vì thêm quy tắc, **đổi cách làm**: bước hai giao cho mã gom dãy chunk cùng tiêu đề rồi hỏi LLM một lần cho cả dãy ("các chunk này là một giai đoạn hay nhiều giai đoạn? giai đoạn nào kết thúc ở đâu"), thay vì mã gộp mù (`heading_run`) hay hy vọng model tự dựng giai đoạn khi đọc từng chunk. Cách rẻ hơn: thêm vào prompt q8 ví dụ "cùng tiêu đề, `end` của chunk đầu = end của chunk cuối" (hiện chỉ có 1 ví dụ cho quy tắc này, và ví dụ Brandt "Personal life → null" ngược quy tắc).

## 24. q9 = q8 + quy tắc và hai ví dụ "cùng tiêu đề" (2026-12-02, GPT-4o-mini, một lần gọi LLM)

Thay đổi so với q8: thêm một gạch đầu dòng trong bước 2 (nhiều chunk cùng tiêu đề kể một giai đoạn thì mỗi chunk giữ `start` riêng nhưng `end` là `end` của cả giai đoạn; chấn thương hay một mùa giải không kết thúc giai đoạn) và hai ví dụ (Carter: 3 chunk cùng tiêu đề thì `end` = 2010 cho cả ba; Lowe: hai chức vụ riêng dưới cùng tiêu đề thì mỗi chức vụ có `end` riêng). Prompt `prompts/ingest_extra_m1_q9.md`; chạy `--year-hints --retry-missing`, thinking tắt, cache `gpt_q9` (A, T20) và `gpt_tq9b` (T20b), 60 giây mỗi tập 20 trang.

Chunk vàng đạt cả hai:

| | q8 | q9 | q8 + `end_from_dates` | q9 + `end_from_dates` |
|---|---|---|---|---|
| T20b (23) | 16 | 17 | 17 | 17 |
| T20 (24) | 14 | 17 | 20 | **23** |
| A20 (38) | 30 | 28 | 32 | 33 |
| cộng | 60 | 62 | 69 | **73** |

Nhiễu (A20, 60 câu): chunk vàng vào Case 1 là 43 trước và 48 sau `end_from_dates`; chunk khác vào Case 1 TB/câu 2,00 rồi 2,07 (q8: 2,02 rồi 2,13). Sau q9 + `end_from_dates` còn 12 câu sai như q8 (7 end trước mốc, 3 start sau mốc, 2 không start).

Đọc: q9 thô hơn q8 chút ít (62 so với 60; A20 giảm 30 xuống 28, T20 tăng 14 lên 17), cộng `end_from_dates` được 73 so với 69. Chênh nhỏ trên 85 chunk, một lần chạy mỗi cấu hình, chưa kiểm định: chưa kết luận ví dụ có tác dụng. Số câu sai ở A20 không đổi, tức ví dụ chưa sửa được ca Jonny Brain, Ola Kamara. Bước LLM gom dãy (chưa làm) vẫn là hướng còn lại nếu cần sửa nhóm này.

## 25. Bước LLM thứ hai cho dãy cùng tiêu đề (`scripts/pass2.py`, 2026-12-02, GPT-4o-mini)

Làm theo mục 23-24: sau q9, mã gom dãy chunk liền nhau cùng tiêu đề (T20b 60 dãy, T20 88, A20 69; mỗi dãy một lần gọi, 11 đến 16 giây mỗi tập, cache `data/llm_cache/pass2_gpt_q9` và `pass2_gpt_q9v2`). LLM nhận văn bản dãy cùng `start`/`end` của lần 1 và trả `episode_end` cho từng chunk hoặc null. Mã chỉ kéo dài `end` (không đổi `start`), chỉ nhận năm có trong văn bản dãy hoặc là `end` lần 1 của chunk sau.

- Bản 1 (chỉ được chép ngày từ văn bản): đổi `end` của 4, 19, 5 chunk (T20b, T20, A20). Jonny Brain, Ola Kamara: LLM trả null (không có câu "left in 2010" trong văn bản).
- Bản 2 (được dùng `end` lần 1 của chunk sau cùng giai đoạn): đổi 6, 20, 16 chunk.

Chunk vàng đạt cả hai, q9 một lần so với q9 + bước 2 (bản 2): T20b 17 so với 17; T20 17 so với 17; A20 28 so với 28; cộng `end_from_dates`: 17/23/33 cho cả hai. **Điểm không đổi.** Trên 60 câu A20, chunk vàng vào Case 1: 43 (q9) lên 44 (bước 2); chunk khác vào Case 1: 2,00 lên 2,15.

Đọc các chunk bị đổi: nhiều ca đúng (Meet the Press: Russert đến 2008, Gregory đến 2010; Simferopol: thị trưởng đến 2018; Warrior: đến 1971) nhưng chúng không nằm trong tập chunk vàng có nhãn đọc tay; một số ca sai hoặc chỉ làm số (Telekids #12: "episode ended on December 31, 1994", Andreolli #10: chuyển nhượng bị coi là kết thúc giai đoạn; Quelli che... #1: 1993 đến 2017). Kết luận: **bước LLM thứ hai không cải thiện chunk vàng, tốn thêm 60 đến 90 lần gọi mỗi 20 trang và thêm nhiễu nhẹ; không đưa vào pipeline.** Nhóm lỗi "giai đoạn kéo dài qua nhiều chunk" (Jonny Brain, Ola Kamara) vẫn chưa sửa được bằng mã, prompt hay LLM bước 2; nhiều khả năng cần câu trả lời nằm ở chỗ nhãn vàng (offset đoạn) chứ không ở ingest, cần kiểm từng câu.

## 26. q9 + `end_from_dates` so với nhãn M1 cũ (Gemini 3.5 flash-lite), từng chunk (2026-12-02)

Trên 47 chunk vàng của T20 và T20b (cùng nhãn đọc tay): cả hai đạt 31, chỉ M1 đạt 3, chỉ q9 đạt 9, cả hai sai 4. Tức q9 + `end_from_dates` 40/47, M1 34/47. Lưu ý: T20, T20b là tập đã dùng để tune q-prompt còn M1 thì không, nên q9 lạc quan; model khác nhau (GPT-4o-mini so với DeepSeek).

Bảy chunk q9 còn sai (12 trên cả 85 chunk của ba tập):
- `ongoing` bị mã hạ (Federal Office #12, Quelli che #1): model đúng, mã hạ vì thiếu cue. Tính cả A20, 4 chunk vàng sai là do hạ `ongoing`, bỏ hạ thì cả 4 đúng; trên A20 bỏ hạ không đổi chunk vàng vào Case 1 (43 trước, 48 sau) và nhiễu 2,07 lên 2,15. Hạ `ongoing` là chủ ý của decisions/02, chưa đổi.
- `end` lệch một năm (Fulk 1109 so với 1110, Sevilla 2008 so với 2009, Talk im Turm 1990 so với 1991): mốc kết thúc năm kế sau ngày cuối của chunk; ranh giới nhãn.
- `start` sai (Leuna #9: 1905 so với 1954) và `end` thiếu (Batty #5: 1979 so với 1990).

## 27. Đính chính: nhãn M1 cũ do Gemini 3.5 flash-lite sinh, không phải DeepSeek (2026-12-02)

Mục 18 và vài chỗ khác ghi ingest M1 gốc chạy bằng DeepSeek (theo trí nhớ của người dùng). Tra tài liệu thì không đúng cho kho vector: `configs/config.dev.yaml` dòng 149 `ingestion_time: google_35` (Gemini 3.5 flash-lite gọi thẳng API Google, `cache_model` giữ cache combo 9router); `decisions/08` (cập nhật 2026-10-23) ghi nạp kho `tune` (22/10), `valid`, `test_clean` bằng prompt v3 và `google_35`; `eval/05` ghi nạp bộ `real` bằng Gemini 3.5 flash-lite. Kho `tune` sau đó chỉ được nạp bù 97 chunk không mốc bằng mã (`vec_fill.py`, 2026-11-17), không gọi LLM. DeepSeek V4.1 Flash trong `eval/14` đến `16` là LLM sinh đáp án và agent; DeepSeek ở `eval/10`, `eval/12` là ingest của đồ thị (graph), một việc khác. Hệ quả: phép so cùng model công bằng với nhãn M1 cũ là chạy v3 và q9 bằng Gemini 3.5 flash-lite (profile `google_35`, cần khóa Google, hạn mức miễn phí), không phải DeepSeek. Các câu "M1 cũ (DeepSeek)" ở mục 18 bản gốc đọc là Gemini 3.5 flash-lite. Chưa kiểm xem lúc nạp thinking bật hay tắt (Gemini 3.5 flash-lite mặc định).

## 28. q9 trên 50 trang chưa dùng để tune (2026-12-02, GPT-4o-mini, một lần)

50 trang: A21 đến 40 và B1 đến 30 (`local/tune_ingest/pages_H50.txt`), chưa dùng để chọn hay sửa q1 đến q9. Prompt q9, `--year-hints --retry-missing`, cache `gpt_q9h`, 152 giây, 706k token vào, 0 `llm_error`. Chấm bằng nhãn đọc tay `reference_labels_A21_B30.json` (98 chunk chấm được thuộc 50 trang này; `scripts/score_h50.py`). Cùng 50 trang đó q2 lấy từ lần chạy mục 20.

| | q2 | q9 | q9 + `end_from_dates` |
|---|---|---|---|
| chunk vàng đạt cả hai (98) | 46 | 84 | **90** |
| `start` đúng | 88 | 95 | 95 |
| `end` đủ | 50 | 86 | 92 |
| chunk vàng không mốc | 5 | 0 | 0 |

q2 so với q9 + `end_from_dates` (ghép cặp): chỉ q2 đạt 4, chỉ q9 đạt 48, McNemar p < 0,001.

Hạn chế: một người đọc nhãn; phép chấm chỉ kiểm `end` không sớm hơn mốc tham chiếu, không phạt `end` quá dài, mà q9 và `end_from_dates` đều làm `end` dài hơn, nên phần tăng ở `end đủ` có thể kèm khoảng phủ rộng hơn thực tế (chưa đo nhiễu theo câu trên 50 trang này). `start` đúng tăng 88 lên 95 chỉ nhờ prompt (không do `end_from_dates`). Chưa chạy Qwen với q9.

## 29. q9 và q2 trên 80 trang mới, chấm theo câu bằng nhãn bộ dữ liệu (2026-12-02, GPT-4o-mini, mỗi cấu hình một lần)

80 trang lấy ngẫu nhiên (seed 20261202) từ 641 trang của `dev.hard` chưa dùng ở A, B, T20, T20b, H50 (`pages_C80.txt`). Không có nhãn đọc tay cho các trang này, nên chấm theo câu bằng nhãn thời gian của bộ dữ liệu (`scripts/score_c80.py`, 257 câu có mốc đọc được và chunk vàng định vị được). q2: 177 giây, 855k token vào; q9 (`--year-hints --retry-missing`): 248 giây, 1.355k token vào, 233k ra. Cache `gpt_q2c`, `gpt_q9c`; 2.367 chunk, 29,6 chunk mỗi trang.

| 257 câu | q2 | q9 | q9 + `end_from_dates` |
|---|---|---|---|
| lỗi lọc cứng (chunk vàng không `start` hoặc `start` sau mốc hỏi) | 19,1% | 14,4% | 14,4% |
| chunk vàng ngoài Case 1 | 58,0% | 46,7% | **35,0%** |
| chunk khác cùng trang vào Case 1 (TB/câu) | 2,57 | 4,08 | 4,46 |
| `start` khớp năm nhãn vàng | 39,6% | 32,5% | 32,5% |
| chunk không mốc (trên 2.367) | 950 (40%) | 730 (31%) | |

q2 so với q9 + `end_from_dates` (ghép cặp, chunk vàng ngoài Case 1): chỉ q2 sai 63 câu, chỉ q9 sai 4 câu, McNemar p < 0,001.

Đọc: q9 + `end_from_dates` phủ chunk vàng tốt hơn rõ (ngoài Case 1 58% xuống 35%; lỗi lọc cứng 19,1% xuống 14,4%) nhưng kèm cái giá: nhiễu tăng từ 2,57 lên 4,46 chunk mỗi câu (trên khoảng 28 chunk khác mỗi trang, tức 9% lên 16%), một phần vì nhiều chunk có mốc hơn (không mốc 40% xuống 31%) và `end` dài hơn. `start` khớp năm nhãn vàng giảm 7 điểm: chỉ số này đo `start` của chunk so với `time_start` của sự việc đáp án, không phải của chunk, nên chỉ để tham khảo (mục 6.14 của `eval/05`). Chưa đo bằng `hit@5`, `mrr` truy xuất thật nên chưa biết nhiễu thêm này có làm tụt hạng chunk đúng hay không.

## 30. Đọc ngoài chunk vàng: 34 chunk ngẫu nhiên của q9 trên C80 (2026-12-02, một người đọc, không nhãn chuẩn)

Lấy ngẫu nhiên (seed 7) 34 chunk dài trên 120 ký tự của `gpt_q9c` (80 trang), đọc văn bản và nhãn `start`/`end`/`end_status`, không có nhãn chuẩn nên chỉ là nhận định của người đọc.
- Hợp lý: 25 chunk, trong đó 8 chunk không mốc đều thật sự không có ngày (tiểu sử "Early life", danh sách, mô tả chung).
- Lệch nhẹ hoặc thiếu: 7 chunk. Ví dụ Besart Berisha #27 (mùa 2013–14, nhưng `end` unknown 2013), Bernat Solé #8 (có cả "March 2020" và "1987–2006" nhưng lấy 1987 làm `start`, `end` unknown), Arthur Kennedy #? (`end` 1880 là năm đặt tên sông, không phải hết hôn nhân), Joe Thompson #44 ("Since joining the club" chưa coi là còn hiệu lực).
- Sai rõ: 2 chunk, cùng một nguyên nhân là **ngày không thuộc về chủ thể hay sự việc của chunk**: Nancy Folbre #11 lấy `start` 1880 (thời kỳ bà nghiên cứu "1880–1910") thay vì 1989 (năm bà nhận học bổng); Katarina Barley #3 lấy 1935 (năm sinh của cha) làm `start` của bà.
Ba kiểu lỗi chung: ngày của người khác hoặc thời kỳ được nói đến bị lấy làm mốc của chủ thể; chunk nhiều sự việc chỉ cho một khoảng; `end` lấy ngày xa tít không liên quan sự việc chính (đặt tên sông, xuất bản). Không thấy lỗi dạng bịa ngày không có trong văn bản.

## 31. Đọc 100 chunk ngoài chunk vàng và q10 (2026-12-02, GPT-4o-mini, một lần mỗi cấu hình, chi phí giới hạn khoảng 70 trang)

**Đọc 100 chunk ngẫu nhiên ngoài chunk vàng** (C80, q9, seed 11, 191 chunk vàng loại trước): phần lớn hợp lý (chunk không mốc thật sự không có ngày; danh sách lấy mốc sớm nhất và muộn nhất; sự việc một lần lấy ngày đó). Lỗi tìm thấy, theo nhóm:
1. **Ngày của người khác hoặc sự việc cũ nhắc qua** làm mốc của chủ thể (khoảng 5 trên 100): Rockefeller `start` 1948 (năm sinh của anh em họ), Barley 1940 (năm sinh của mẹ), Megyn Kelly 2002 (vụ việc cũ được bàn trong bài phỏng vấn 2015), Burrow 2001 (kỷ lục cũ vừa bị phá).
2. **Chunk chỉ nói sự việc kết thúc** lấy ngày kết thúc làm `start` (Montella "last game 23 December 2006": giai đoạn 8 năm, `start` = 2006-12-23). Chưa sửa (cần kế thừa từ chunk khác).
3. **`ongoing` hạ vì khác khoảng trắng và dấu câu**: Ahrendts "As of July 1 , 2020" (văn bản có khoảng trắng trước dấu phẩy) LLM trích "July 1, 2020" nên không khớp nguyên văn và bị hạ; chung nguyên nhân với dấu gạch en ở mục trước. Sửa nằm ở mã `_norm` (bỏ khoảng trắng quanh dấu câu, chuẩn hóa dấu gạch), chưa sửa vì ở `src/`.
4. `end` unknown dù có hai mốc (Lövin "From 1994 to 1997"): `end_from_dates` sửa được. Câu `reason` đôi lúc chép từ ví dụ trong prompt (Varshney), vô hại.
Không thấy ngày bịa không có trong văn bản.

**q10 = q9 + một thay đổi nhỏ** (`src/tam/llm/prompts/archive/ingest_extra_m1_q10.md`, 15 dòng khác): bỏ qua ngày thuộc về người khác hoặc sự việc cũ nhắc qua (cả ở quy tắc "Ignore dates" lẫn mục kiểm năm), thêm hai ví dụ tự bịa (năm sinh của cha; kỷ lục cũ 1998).

Chunk vàng (nhãn đọc tay), q9 so với q10:

| | q9 thô | q10 thô | q9 + `end_from_dates` | q10 + `end_from_dates` |
|---|---|---|---|---|
| T20 (24) | 17 | 20 | 23 | 23 |
| A20 (38) | 28 | 31 | 33 | 33 |

Chunk vàng không tụt; cấu hình dùng thật (có `end_from_dates`) không đổi.

Ngoài chunk vàng: 30 trang đầu của C80 (690 chunk), `start` đổi năm ở 15 chunk, `end`/status đổi ở 89 chunk (không kiểm hết). Đọc 15 chunk `start` đổi: 9 tốt hơn (Montella #37 bỏ "since February 2014" lấy ngày sự việc 2017; Thompson #57 và vài chunk Brown từ không mốc thành ngày của sự việc, Brown #11 bỏ năm 1972 không thuộc chunk), 3 xấu hơn (FC Aarau #5 và #6 lấy 1902, năm trong tên "FC Aarau 1902", thay cho 2003 và 2020 đúng; Brown #12 thành 1918 sai), 3 trung tính. Mẫu nhỏ, một người đọc; q10 chỉ chạy 30 trang C80, T20b và H50 chưa chạy lại (hạn chế chi phí), nên chưa kết luận chắc q10 hơn q9.

## 32. Chấm 100 chunk ngoài chunk vàng bằng nhãn đọc tay: q9 so với q10 (2026-12-02; đính chính mục 31)

Mình gán nhãn tay (`ref_start`, `ref_end_min`, hoặc "không ngày") cho 100 chunk ngẫu nhiên ngoài chunk vàng của C80 (`ng100_ids.json`), từ văn bản, không nhìn đầu ra model. 91 chunk chấm được (63 chunk có ngày, 28 chunk không có ngày của chính nó); 9 chunk bỏ vì văn bản bị cắt nên không chắc. Chạy q10 nốt 50 trang còn lại của C80 (tổng 80 trang, một lần). Script `scripts/score_ng100.py`. Một người đọc nhãn.

| 91 chunk | q9 | q10 |
|---|---|---|
| tổng đúng, thô | 82 | 79 |
| tổng đúng, + `end_from_dates` | **83** | 82 |
| chunk có ngày (63), + `end_from_dates` | 57 | 56 |
| chunk không ngày (28) | 26 | 26 |

Chỉ q9 đúng: VFA-113 #22 (q10 đặt `start` 1991, nhãn 1994). Không chunk nào chỉ q10 đúng. Ba chunk q10 nhắm tới sửa (ngày của người khác hoặc sự việc cũ nhắc qua: Megyn Kelly 2002, Joe Burrow 2001, Katarina Barley 1940) q10 vẫn sai như q9. **Kết luận: q10 không sửa được nhóm lỗi nó nhắm tới và gây thêm một lỗi mới; giữ q9 (q9 + `end_from_dates`: 83/91 = 91,2%).** Mục 31 ghi q10 "hơi tốt hơn" dựa trên đọc 15 chunk có `start` đổi, kết luận đó rút lại: số đo đầy đủ trên nhãn tay không ủng hộ.

Chín chunk sai của q9 + `end_from_dates`: Guaita #3 (`2009–10` mà `end` 2009), Varshney #30 (`start` 2009 thay 2010), Ahrendts #10 ("As of July 1 , 2020" bị hạ `ongoing` do khoảng trắng), Kelly #15 (`start` 2002 là năm của vụ việc cũ), Folbre #12 ("since 1995" mà `ongoing` bị hạ), Burrow #20 và Barley #4 (ngày của kỷ lục cũ và của mẹ), Miller #18 (`start` 1999 là năm sách được review), VFA-113 #22 (đúng ở q9 nhưng sai ở q10). Hai chunk (Ahrendts, Folbre) là do mã hạ `ongoing` (khoảng trắng quanh dấu câu trong `_norm`).

## 33. Đưa q9 vào `src/` cho bộ extra (2026-12-02)

q9 chỉ dùng cho bộ extra (so với DyG-RAG, GPT-4o-mini); **không thay prompt M1**: `ingest_m1.md` vẫn là v3, `prompt_versions` v1 đến v3 và schema `BatchTimes` giữ nguyên, kho M1 không đổi.
- Prompt: `src/tam/llm/prompts/ingest_extra_m1.md` (= q9). `prompt_files.ALIASES`: thêm `ingestion_time_extra` → `ingest_extra_m1`.
- `time_extraction.py`, chỉ chạy khi `prompt_version == "extra"`: schema riêng `BatchTimesExtra` và `ChunkTimeExtra` (thêm `dates`), dòng năm quét bằng mã (`add_year_hints`), hỏi lại chunk bị bỏ sót (`_ask_missing`), `end_from_dates`, và `_norm_loose` (bỏ khoảng trắng quanh dấu câu, dấu gạch về `-`) cho kiểm tra bằng chứng `ongoing`. v1 đến v3 dùng `_norm` cũ, không bật tùy chọn nào.
- Test: `tests/test_ingestion.py` thêm 5 test (M1 giữ hành vi cũ, `_norm_loose`, year hints, `end_from_dates`, hỏi lại chunk thiếu); toàn bộ 312 test qua.
- Chưa chạy lại kiểm tương đương trên LLM thật cho đường `extra` trong `src/` (bản thử trước dùng chung mã với M1, đã hoàn nguyên).

## 34. Profiler cho bộ extra (66 câu, GPT-4o-mini)

Chỉ cho bộ extra; `profiler_m1.md` (v2) không đổi. Prompt mới: `src/tam/llm/prompts/profiler_extra_m1.md`. Script `scripts/run_profiler.py`, đầu ra `extractions/profiler_gpt_*.json`. Tham chiếu là mốc đọc từ chữ của câu hỏi (không phải `time_start`/`time_end` của bộ dữ liệu, vốn là mốc của đáp án). Thinking tắt, mỗi cấu hình chạy một lần, cache `data/llm_cache/profiler_extra_{v2,extra1}`.

Dạng mốc trong 66 câu: `between M Y and M Y` 28, `in/on M Y` 22, `before/after` 9, `early/mid/late NNNNs` 6, `in YYYY` 1.

| Prompt | Đúng | Lỗi |
|---|---|---|
| `profiler_m1` v2 | 59/66 | 2/9 câu "before X" đặt X vào `t_end` (t_start null) nên khoảng hỏi thành hôm nay; 5/6 câu early/late trả cả thập kỷ ("late 1970s" → 1970–1979) |
| `profiler_extra` | 64/66 | "late 1800s" vẫn trả 1800–1899; "late 1750s" trả 1755–1759 (đúng 1757–1759) |

`profiler_extra` = v2 + quy tắc early (4 năm đầu)/mid/late (3 năm cuối) + "before: X vào `t_start`, không bao giờ `t_end`" + hai ví dụ. Sửa hai lỗi nhắm tới (before; early/late thập kỷ); còn 2 câu sai ở dạng ít gặp. Không tune thêm. Hạn chế: 66 câu, nhãn là quy ước early/mid/late của mình (TimeQA không nêu), script chấm không phạt tháng thừa ở `exact` một mốc.

**34.1. Kiểm trên 50 câu ngẫu nhiên của `test.hard`** (`questions_test50.jsonl`, seed 42, bỏ 66 câu đã dùng, có 4 câu "between Mon YYYY and YYYY"; `profiler_extra`, chạy một lần): **47/50 đúng**. Ba câu sai: một câu "before Oct 2015" vẫn đặt mốc vào `t_end` (t_start null, khoảng hỏi thành hôm nay); hai câu "late 2000s" trả 2000–2009 (đúng 2007–2009). Cả ba là lỗi đã biết ở mục 34, chưa sửa hết bằng quy tắc và ví dụ. Dạng "between Dec 1998 and 1999" đúng cả 4 câu. Gộp 116 câu: 111 đúng. Hạn chế: chỉ chạy `profiler_extra`, không chạy v2 trên mẫu này nên không so cặp được.

**34.2. Sửa bằng mã `repair_before`** (`RangeProfiler(..., repair_before=True)`, mặc định tắt nên M1 giữ hành vi cũ): "before X" mà LLM đặt X ở `t_end` và để `t_start` rỗng thì chuyển X sang `t_start`. Chấm lại offline từ đầu ra đã lưu (không gọi LLM): câu "before Oct 2015" ra `[2015-10-01, 2015-10-01]` (đúng); trên 116 câu thì còn 112 đúng (chỉ còn lỗi "late NNNNs"). Khoảng hỏi của "before X" giữ quy ước `before_lower="point"` (`[X, X]`, decisions/07; `hit@5` nhóm "before" của M1 là 0,806 trên 31 câu; chưa đo `min`). Test mới trong `tests/test_time_range.py` (313 test qua).

**34.3. "before X": `point` so với `min`, đo offline** (`scripts/score_before_mode.py`; không gọi LLM; nhãn q9 + `end_from_dates`, 80 trang C80, 21 câu "before Mon YYYY" của `dev.hard`, mốc hỏi đọc từ chữ câu hỏi): `point [X,X]`: chunk vàng vào Case 1 71,4% (15/21), nhiễu 3,38 chunk/câu; `min [-inf,X]`: 85,7% (18/21), nhiễu 9,48 chunk/câu (trên 31 chunk khác cùng trang). `min` thêm 3 chunk vàng nhưng gấp 2,8 lần nhiễu, vì mọi chunk có `start ≤ X` đều vào Case 1 và nhận cùng Temporal_Score 1,0. Hạn chế: 21 câu; đo Case 1, chưa đo `hit@5`/`mrr`, nên chưa kết luận chọn chế độ nào.

**34.4. Chốt cho extra:** Profiler = `profiler_extra_m1.md` + `repair_before=True`; theo range như M1 (khoảng, tháng, năm, early/late). "before X" giữ `before_lower="point"` (`[X, X]`) vì chỉ có một đầu; `min` thêm 3/21 chunk vàng vào Case 1 nhưng nhiễu gấp 2,8 lần và chưa đo `hit@5` (mục 34.3). Hạn chế để ghi vào báo cáo: chunk bắt đầu đúng ngày X vẫn lọt bộ lọc; câu cần trạng thái ngay trước X có thể xếp sau chunk đang phủ X; còn lỗi "late NNNNs" (3 trong 116 câu); mẫu nhỏ, mốc tham chiếu đọc từ chữ câu hỏi.

## 35. Cách DyG-RAG chấm và hỏi đáp (đọc mã, 2026-12-02)

Nguồn: `RingBDStack/DyG-RAG` nhánh `main` (`graphrag/evaluate.py`, `graphrag/prompt.py`, `reproduce/timeqa.py`); bản sao ở `docs/eval/17_ingest_prompt_tune/dyg_code/` (chỉ để đọc, không chạy).

- **Accuracy = bao hàm**: sau khi chuẩn hóa (chữ thường, bỏ dấu câu, bỏ a/an/the, gộp khoảng trắng), đáp án chuẩn nằm **trong** câu trả lời thì đúng. Không phạt câu trả lời dài. Đáp án chuẩn nhiều ý (tách bằng `|` hoặc dấu phẩy) thì phải chứa **tất cả**.
- **Recall**: một đáp án thì lấy recall của F1 theo token (số token trùng / số token đáp án chuẩn); nhiều đáp án thì số ý được phủ / tổng số ý. Cũng có `f1`, `em` trong cùng hàm (bài chỉ báo Accuracy, Recall).
- **Truy vấn**: `mode = "dynamic"`, `top_k = 20`, `response_type = "Short Answer or Direct Response"` (tham số của `QueryParam`; chưa kiểm xem prompt `dynamic_QA` có dùng tham số này không: trong template không có chỗ điền), nhiệt độ và `max_tokens` không đặt.
- **Prompt trả lời `dynamic_QA`**: dài, có phân tích ngữ nghĩa câu hỏi, lọc bằng chứng theo thời gian, quy tắc "người giữ chức vụ là người được bổ nhiệm gần nhất trước mốc hỏi nếu chưa có sự kiện kết thúc", cho phép **suy luận** khi thiếu bằng chứng ("Based on inference from surrounding evidence: ..."), yêu cầu trả lời thẳng rồi giải thích. Không có đường từ chối.
- **Câu có nhiều đáp án**: 192/2.613 (7,3%) của `C/test.hard` có 2–4 đáp án chuẩn (158, 33, 1), nên cần phủ đủ để Accuracy = 1.

Hệ quả cho prompt answer của mình: (1) metric bao hàm không thưởng câu ngắn nên quy tắc "cụm ngắn nhất" của `answer_m1` không giúp Accuracy; (2) "đưa đúng một đáp án" làm hỏng 7,3% câu nhiều đáp án; (3) trả `null` khi không chắc luôn bị 0, trong khi DyG-RAG suy luận và vẫn có cơ hội đúng; (4) vì metric là bao hàm, không được liệt kê bừa nhiều ứng viên để "trúng"; cần giới hạn số đáp án và báo thêm EM/F1.

## 36. Truy vấn và trả lời cho bộ extra (50 câu, top-5, GPT-4o-mini)

Chỉ cho bộ extra; M1 không đổi. Mã: `scripts/ingest_extra.py` (nạp), `scripts/answer_run.py` (profile → truy vấn → trả lời → chấm), `src/tam/llm/prompts/answer_extra_m1.md` (bản a1 ở `archive/answer_extra_m1_a1.md`), khối `retrieval_extra` trong `configs/config.dev.yaml`.

**Thiết lập (cố định để tune).** Kho: 80 trang C80 (`dataset/eval/extra_c80_subset.json`), nạp bằng prompt `extra` + GPT-4o-mini: 2.367 chunk, 1.750 vào Qdrant (113 không mốc, 616 `no_time` bị bỏ, 0 lỗi LLM), collection `tam_chunks_extra_c80_m3`; cache LLM ingest `data/llm_cache/ingest_extra_c80/`. Embedding **BAAI/bge-m3** (sentence-transformers) và rerank **cross-encoder/ms-marco-TinyBERT-L-2-v2** như DyG-RAG (họ rerank sự kiện, mình rerank chunk). Truy vấn: tham số cấu hình X của M1 (`t_unknown` 0,2; P6/P9 dùng 0,1/0,1, P7/P8 0,05; X và A4/A5 0,2), range, `rerank_top` 20, `sparse_weight` 0, **top-5**. Profile `profiler_extra` + `repair_before`. 50 câu = mẫu ngẫu nhiên (seed 42) của `dev.hard` trên 80 trang. Chấm bằng `Evaluator` của DyG-RAG (`dyg_code/evaluate_dygrag.py`): Accuracy bao hàm, Recall token; `|` ngăn nhiều đáp án. Thinking tắt, mỗi cấu hình chạy một lần.

| Cấu hình | Accuracy | Recall | Precision | F1 | EM | `null` | Ngữ cảnh có đáp án | `ctx_mrr` |
|---|---|---|---|---|---|---|---|---|
| a1 (`null` được phép) | 46,0 | 50,7 | 46,6 | 47,7 | 36,0 | 9 | 88,0 | 0,647 |
| a2 (prompt bỏ `null`, chép nguyên cụm) | 46,0 | 50,3 | 45,0 | 46,3 | 32,0 | 8 | 88,0 | 0,647 |
| a3 (a2 + schema `answer` bắt buộc, lô hỏng thì hỏi lại từng câu) | **50,0** | 55,3 | 51,3 | 52,3 | 36,0 | 0 | 88,0 | 0,647 |

Ghép cặp (McNemar): a1–a3 chỉ a1 đúng 2, chỉ a3 đúng 4, p = 0,69; a2–a3 p = 0,50: chưa phát hiện khác biệt có ý nghĩa (50 câu, sai số chuẩn khoảng 7 điểm). Khoảng cách Accuracy 50% với "ngữ cảnh có đáp án" 88% cho thấy nút thắt nằm ở khâu trả lời, không ở truy xuất top-5.

**Bỏ đường `null` để khớp DyG-RAG.** Prompt `dynamic_QA` của họ không có đường từ chối, cho phép suy luận khi thiếu bằng chứng; `fail_response` có trong `prompt.py` nhưng không được gọi. Chỉ sửa prompt chưa đủ (a2 vẫn 8 câu `null`); phải bắt buộc ở schema (a3). Dù vậy 3 câu vẫn trả chuỗi "unknown". Một lô 5 câu hỏng JSON cả 3 lần ở a3 nên script hỏi lại từng câu (chỉ ảnh hưởng 5 câu cuối).

**Lỗi còn lại của a3 (19 câu sai dù ngữ cảnh có đáp án):** chọn sai trạng thái theo thời gian (Blondell 1949, McCarthy 1925, Ackerman 1980, Berisha 2004, Malvik, Burrow, Cohen 1883, Botelho: đa số do mốc ingest hoặc nhãn bộ dữ liệu); đáp án ngắn hơn gold (Sevilla/Sevilla FC, VP-8S/Patrol Squadron 8-S); 3 câu "unknown"; chọn nhầm một trong nhiều đáp án (Frémaux). Hạn chế: 50 câu này đã được đọc lỗi nên a2, a3 hơi lạc quan; kho chỉ 80 trang (DyG-RAG dùng 3.159 tài liệu) nên số tuyệt đối **không** đặt cạnh 58,78 / 67,02 của họ; ngữ cảnh 5 chunk so với tối đa 20 chunk cộng sự kiện của họ.

**36.1. Ví dụ "sai trạng thái" và việc còn lại.** Câu "spouse of Joan Blondell in Jan 1949" (gold Mike Todd, a3 trả Dick Powell): nhãn chunk Powell là `1936 – 1956 (known)` (thật ra ly dị khoảng 1944) và chunk Todd là `1947 – 1950`, nên cả hai cùng phủ 1949 và LLM chọn nhầm. Nghĩa là `end` gán quá dài (lỗi ingest) hiện ra ở bước trả lời, trong khi metric chunk vàng ở mục 1–33 không phạt `end` quá dài. LLM nhận từng chunk dưới dạng `[i] (năm start – năm end | present | ?) văn bản` (chỉ năm; `answer_run.py: passage()`), cộng dòng `Asked time:` của profiler. Việc chưa làm (người dùng muốn đọc kỹ rồi tune lại prompt answer): với 19 câu sai dù ngữ cảnh có đáp án của a3, in từng chunk top-5 cùng `start`/`end` và nhãn đúng để tách (1) `end` quá dài hoặc `start` sai ở ingest, (2) LLM chọn sai dù nhãn đúng, (3) nhãn bộ dữ liệu lệch; chỉ sửa prompt answer cho nhóm (2). Lưu ý khi tune: 50 câu này đã bị đọc lỗi nên điểm sau tune lạc quan; cần mẫu 50 câu mới để báo số.

**36.2. Đọc kỹ 25 câu a3 sai và thử a4 (2026-12-02, cùng 50 câu, top-5, lô 5 câu, GPT-4o-mini, một lần).** Ngữ cảnh top-5 lưu bằng `scripts/answer_context_dump.py` (không gọi LLM) vào `extractions/context_a3.json`.

| Nhóm lỗi | Số câu | Ví dụ |
|---|---|---|
| (a) ingest: `end` quá dài hoặc `start` sai | 4 | Blondell (Powell 1936–1956), Ackerman (cấp 3 `end` 1997), Burrow (chunk tiểu sử chung start 1996 end 2019), Solé 2007 (mayor ghi start 2007, thật 2011) |
| (b) profiler | 0 | |
| (c) truy xuất: chunk đúng không lên top-5 hoặc không có chunk | 7 | 4 câu không có chunk nào (Lib Dem chair ×2, Speaker ×2; **đính chính ở mục 36.5**: do bộ lọc `domain`/`country` của profile, không phải ingest bỏ chunk), Harris, Anson Chan, Frémaux |
| (d) LLM chọn sai dù chunk có | khoảng 10 | Blondell, Ackerman, Burrow, Solé, VP-20 1946, Cohen 1883, Malvik, 3 câu "unknown" |
| (e) cùng nghĩa, khác cách viết | 3 | Sevilla/Sevilla FC, VP-8S/Patrol Squadron 8-S, Solé 2020 (đảo từ) |
| (f) nhãn bộ dữ liệu lệch | 5 | McCarthy ×2, Kennedy, Berisha, Botelho |

Một câu có thể thuộc hai nhóm. Khoảng 14 trên 25 câu (nhóm c, a, f) nằm ngoài tầm prompt answer.

**a4** (`prompt answer_extra_m1.md`, giữ a3): thêm (1) ngày trong văn bản thắng nhãn thời gian, thay đổi sau thời điểm hỏi chưa tính; (2) khi hai chunk cùng phủ, chọn chunk nói trực tiếp nhất và trạng thái bắt đầu muộn hơn; (3) có tên đầy đủ kèm viết tắt thì trả tên đầy đủ; (4) không được trả "unknown", đoạn văn không nêu thẳng thì trả thực thể nối với thời điểm đó, kèm Ví dụ 5 (biệt thự, không lấy từ 50 câu).

| | Accuracy | Recall | Precision | F1 | EM | `unknown`/`null` |
|---|---|---|---|---|---|---|
| a3 | 50,0 | 55,3 | 51,3 | 52,3 | 36,0 | 0 / 3 |
| a4 | 52,0 | 57,6 | 52,6 | 53,9 | 36,0 | 0 / 0 |

Ghép cặp: a4 đúng thêm 1 câu (Bruegel 1950s, "unknown" thành "Count Antoine Seilern"), mất 0 câu; McNemar p = 1,0: không phân biệt được. Hết chuỗi "unknown" nhưng các câu đó vẫn sai (Komorowski "Barloschno" so với gold "Barłożno"; Bruegel 1794–1883 trả Seilern thay vì Jan Brueghel; câu không có chunk trả "no answer" hoặc tên đề mục). Các lỗi chọn trạng thái (Blondell, VP-20, Burrow, Ackerman) không đổi.

**Hạn chế:** (1) 50 câu đã bị đọc lỗi nên a4 lạc quan, ý (4) lấy cảm hứng từ câu Bruegel trong chính 50 câu; (2) gộp 5 câu một lệnh (như M1 và a1–a3), còn DyG-RAG hỏi từng câu: chưa đo tác động của gộp so với tách; (3) chưa kiểm hết `docs/decisions` xem M1 có so gộp với tách. **Quyết định:** giữ a3 làm mặc định cho extra, a4 là biến thể (+2 điểm, p = 1,0), không tune thêm; việc đáng làm hơn là xem vì sao 4 câu không có chunk (nhóm c).

**a5 và top-20 (2026-12-02, cùng 50 câu).** **a5** = a4 + trường `reasoning` đặt trước `answer` (một lần gọi, `answer_extra_m1_a5.md`, `scripts/answer_run_reason.py`, cache `answer_extra_m1_a5`): Accuracy 50,0, Recall 53,2, Precision 48,1, F1 49,7, EM 34,0. So với a3 và a4: thêm 5 và 4 câu (Blondell, Ackerman, Montella, Cohen, Bruegel), mất 5 câu (Henri Bendel, Olympiacos, Shadow Secretary of State, Gorham Silver, Ron Jans: LLM áp quy tắc "trạng thái muộn nhất" và đổi sang thực thể khác); p = 1,0 cả hai. Không dùng.

**a4 với top-20, `--batch 1`** (cache `answer_extra_a4k20b1`, 51 lệnh gọi gồm 1 lần hỏi lại): Accuracy **56,0**, Recall 61,6, Precision 55,7, F1 57,1, EM 40,0, ngữ cảnh chứa đáp án 90,0%, MRR 0,649. So với a4 top-5: thêm 4, mất 2 (Henri Bendel, Gorham Silver), p = 0,69. Còn 22 câu sai, trong đó 18 câu ngữ cảnh có đáp án. Lần này đổi cùng lúc top-5 sang top-20 và lô 5 câu sang từng câu, chưa tách được tác dụng của từng thay đổi. Top-20 và hỏi từng câu giống DyG-RAG (`top_k` 20, một câu mỗi lệnh). Không đặt cạnh 58,78 / 67,02 của họ vì kho 80 trang, 50 câu đã bị đọc lỗi, LLM khác.

| 50 câu cũ | a3 top-5 | a4 top-5 | a5 top-5 | a4 top-20, batch 1 |
|---|---|---|---|---|
| Accuracy | 50,0 | 52,0 | 50,0 | **56,0** |
| Recall | 55,3 | 57,6 | 53,2 | 61,6 |
| F1 | 52,3 | 53,9 | 49,7 | 57,1 |
| EM | 36,0 | 36,0 | 34,0 | 40,0 |

Từ nay chạy LLM song song 20 luồng (`scripts/answer_run_par.py`, bản song song của `answer_run.py`, không sửa script cũ).

**a4 top-20, `--batch 1` trên 40 câu MỚI (2026-12-02; `answer_run_par.py --exclude-first 50 --seed 7 --n 40`, 20 luồng, cache `answer_extra_a4k20b1_new40`, profiler cache `profiler_extra_new40`).** 40 câu `dev.hard` của 80 trang C80, không trùng 50 câu cũ (đã kiểm: 0 câu trùng). Prompt a4 không sửa theo các câu này, nên số này ít lạc quan hơn số trên 50 câu cũ. Accuracy **62,5**, Recall 66,0, Precision 64,6, F1 63,0, EM 50,0, ngữ cảnh chứa đáp án 95,0%, MRR 0,690, 0 `null`. Gộp 90 câu: xem bảng dưới. Chưa chấm lỗi profiler của 40 câu này bằng tay. Không đặt cạnh 58,78 / 67,02 của DyG-RAG (kho 80 trang, LLM khác).

**36.3. Tổng hợp kết quả answer cho extra (GPT-4o-mini, kho 80 trang C80, một lần mỗi cấu hình).**

| Cấu hình | Câu | Top-k | Lô | Accuracy | Recall | F1 | EM |
|---|---|---|---|---|---|---|---|
| a1 (cho `null`) | 50 cũ | 5 | 5 | 46,0 | 50,7 | 47,7 | 36,0 |
| a2 | 50 cũ | 5 | 5 | 46,0 | 50,3 | 46,3 | 32,0 |
| a3 (bỏ `null`, mặc định) | 50 cũ | 5 | 5 | 50,0 | 55,3 | 52,3 | 36,0 |
| a4 | 50 cũ | 5 | 5 | 52,0 | 57,6 | 53,9 | 36,0 |
| a5 (a4 + `reasoning`) | 50 cũ | 5 | 5 | 50,0 | 53,2 | 49,7 | 34,0 |
| **a4** | 50 cũ | 20 | 1 | 56,0 | 61,6 | 57,1 | 40,0 |
| **a4** | **40 mới** | 20 | 1 | **62,5** | 66,0 | 63,0 | 50,0 |
| **a4** | gộp 90 | 20 | 1 | **58,9** | | | |

DyG-RAG (Qwen2.5-14B, TimeQA hard, 3.159 tài liệu): Accuracy 58,78, Recall 67,02; baseline 34,94 đến 40,48 (trừ các chế độ global 6,66 đến 10,10). Số của mình không so trực tiếp: kho nhỏ hơn, LLM khác, sai số chuẩn khoảng 5 điểm trên 90 câu. Không có khác biệt có ý nghĩa giữa a3, a4, a5 (McNemar p từ 0,69 đến 1,0). Chọn cho extra: ingest q9 + `end_from_dates`, `profiler_extra` + `repair_before`, `answer_extra_m1_a4`, top-20, một câu mỗi lệnh. Nút thắt còn lại: 13 trong 15 câu sai của 40 câu mới có đáp án trong ngữ cảnh (chọn trạng thái, `end` quá dài, nhãn lệch).

**Top-5 cộng chunk liền kề (cửa sổ 1) trên 40 câu mới (2026-12-02; `answer_run_par.py --neighbor 1`, a4, `--batch 1`, cache `answer_extra_a4n1_new40`).** Accuracy 60,0, Recall 63,2, Precision 60,6, F1 59,8, EM 47,5, ngữ cảnh chứa đáp án 92,5%, MRR 0,687; so với top-20 cùng 40 câu (62,5 / 66,0 / 64,6 / 63,0 / 50,0 / 95,0 / 0,690): thêm 1 câu, mất 2, p = 1,0. **Chốt: dùng top-20, không dùng chunk liền kề.** Ingest không tune thêm: các hướng đã thử (q1 đến q10, `end_from_dates`, bước LLM thứ hai `pass2`, `heading_run`, hạ `ongoing`) đều nằm ở mục 1 đến 33; sửa `end` ngắn lại đi ngược hướng đã chọn (kéo `end` dài ra để giảm lỗi lọc cứng 19,1% xuống 14,4%).

**Prompt chốt cho extra (2026-12-02):** `ingest_extra_m1.md` (q9), `profiler_extra_m1.md`, `answer_extra_m1.md` (= a4; a1, a3, a5 cất ở `src/tam/llm/prompts/archive/`; số a4 ở các mục trên đo bằng file `answer_extra_m1.md` cùng nội dung, nay đổi tên thành `answer_extra_m1.md`). Chạy với top-20, một câu một lệnh gọi, `--no-null`.

**36.4. Mẫu 100 câu mới, thêm 94 trang vào cùng kho (2026-12-02; prompt chốt, top-20, `--batch 1`, 20 luồng).** 100 câu `dev.hard` ngẫu nhiên (seed 11) từ các trang chưa dùng ở bất kỳ tập tune nào (A, B, T20, H50, C80); bộ DyG-RAG (`test.hard`) chưa đụng. 94 trang ingest bằng `scripts/ingest_extra.py` (`extra`, 20 tiến trình song song, cache `data/llm_cache/ingest_extra_n100`, 137 mục), 2.765 chunk, 2.111 vào Qdrant (174 không mốc giữ lại, 652 `no_time` bỏ, 0 lỗi LLM), cùng collection `tam_chunks_extra_c80_m3` (nay 3.861 điểm, 174 trang). Kết quả (cache `profiler_extra_n100`, `answer_extra_n100_a4k20b1`): Accuracy **50,0**, Recall 58,7, Precision 54,2, F1 55,0, EM 35,0, ngữ cảnh chứa đáp án 91,0%, MRR 0,644, 0 `null`. Thấp hơn 58,9 trên 90 câu đầu (sai số chuẩn khoảng 5 điểm mỗi bên); hai lần đo ở hai kho khác nhau (80 trang so với 174 trang), nên một phần chênh có thể do kho lớn hơn, nhiều chunk gây nhiễu hơn. Chưa chạy lại 90 câu đầu trên kho 174 trang.

**36.5. Bỏ `domain` và `country` của profile cho extra (2026-12-02).** Đọc 50 câu sai của 100 câu mới: 3 câu (Late Late Show, Gary Locke, Manchester) không có chunk nào dù chunk đúng nằm trong kho, vì profile sinh `domain`/`country` (ví dụ `country=GB`, `domain="null"`, `"education"`) và retriever dùng chúng làm bộ lọc cứng trên payload; kho extra chỉ có `domain_features.domain` (sports, politics, career, ...) và không có `country`. Cùng nguyên nhân với 4 câu không chunk ở 50 câu cũ (Lib Dem ×2, Speaker ×2; mục 36.2 nghi nhầm do ingest bỏ chunk bảng). 100 câu mới có 18 câu mang `domain` và 3 câu `country`; 50 câu cũ 6 và 4. DyG-RAG không có bộ lọc này. Sửa: `RangeProfiler(use_facets=False)` (`src/tam/query/range_profiler.py`, mặc định True nên M1 không đổi; test mới `test_use_facets_false_drops_domain_and_country`), prompt `profiler_extra_m1.md` giữ nguyên để cache profile còn dùng được. Đo lại với cache answer sao chép từ lần trước (chỉ câu có ngữ cảnh đổi mới gọi LLM), a4, top-20, `--batch 1`:

| Tập | Accuracy trước | Accuracy sau | Recall trước | Recall sau | Ngữ cảnh chứa đáp án trước | sau | Thêm / mất |
|---|---|---|---|---|---|---|---|
| 50 cũ (kho 80 trang) | 56,0 | **58,0** | 61,6 | 63,6 | 90,0 | 94,0 | 1 / 0 |
| 40 mới (kho 80 trang) | 62,5 | 62,5 | 66,0 | 66,0 | 95,0 | 97,5 | 0 / 0 |
| 100 mới (kho 174 trang) | 50,0 | **53,0** | 58,7 | 61,7 | 91,0 | 94,0 | 3 / 0 |
| gộp 90 câu (kho 80 trang) | 58,9 | **60,0** | 63,6 | 64,7 | | | |
| gộp 190 câu | | 56,3 | | 63,1 | | 94,7 | |

Không câu nào bị sai thêm. Lỗi còn lại của 100 câu mới (đọc tay, gần đúng): chunk đúng không được ingest (`no_time`) khoảng 6 câu; LLM không so ngày ghi trong văn bản (VP-21, Cohen, Ó Ríordáin, Ogunsoto, Heritage Bank) khoảng 12 câu; gold nhiều đáp án mà LLM chỉ trả một khoảng 10 câu; khác cách viết khoảng 7 câu; nhãn bộ dữ liệu lạ khoảng 10 câu.


**36.6. Quyết định: extra không dùng `domain` và `country` của profile (2026-12-02).**
- **Cơ chế**: `RangeProfiler.build` đưa `out.domain` và `out.country` vào `ProfiledQuery.filters`; `to_vector_filter` chuyển thành `VectorFilter.facets`; `qdrant_store.py` (dòng 38 đến 46) dịch từng facet thành điều kiện lọc cứng trên payload `domain_features.<key>`. Ứng viên rỗng thì không còn gì để rerank hay trả lời.
- **Kiểm trực tiếp** (cùng truy vấn "manager or director of Department of Computer Science University of Manchester", cùng hard filter thời gian, top_n 50): không facet 50 ứng viên; `domain=sports` 50; `domain=education` 0; `domain=null` 0; `country=GB` 0. Payload của kho extra chỉ có `domain_features.domain` với tám giá trị (sports 1.082, politics 938, career 554, person 541, place 339, media_arts 252, other 243, military 178; số điểm lúc kiểm, chưa gồm 94 trang mới) và **không có `country`**. Vậy `domain` là lọc cứng, nhưng chỉ làm rỗng khi giá trị profile sinh ra không có trong payload; `country` luôn làm rỗng.
- **Tần suất**: 100 câu mới có 18 câu mang `domain` (14 sports, 2 politics, 1 education, 1 chuỗi "null") và 3 câu mang `country` (2 GB, 1 "null"); 50 câu cũ có 6 `domain` (4 politics, 2 sports) và 4 `country` (GB). Một `domain` sai (profile nói sports, chunk gắn career) vẫn loại nhầm chunk đúng.
- **Quyết định**: extra bỏ cả hai (`use_facets=False`); lý do thêm: DyG-RAG không có bộ lọc này. M1 không đổi (mặc định `use_facets=True`, kho M1 có payload `country`). `profiler_extra_m1.md` giữ nguyên (đổi prompt sẽ mất cache profile); hai trường vẫn được LLM sinh nhưng bị bỏ khi dựng truy vấn. Nếu muốn giữ `domain` cho extra thì phải sửa prompt để chỉ ra một trong tám nhãn của kho.
- **Ảnh hưởng đo được** (mục 36.5): ngữ cảnh chứa đáp án 90,0 lên 94,0 (50 cũ), 91,0 lên 94,0 (100 mới); Accuracy 56,0 lên 58,0 và 50,0 lên 53,0; không câu nào sai thêm. Các số trước 36.5 (mục 36 đến 36.4) đo khi bộ lọc còn bật, nên thấp hơn; dùng số trong 36.5 làm số chính thức.
- **Cấu hình chốt cho extra**: ingest q9 + `end_from_dates`; `profiler_extra` + `repair_before` + `use_facets=False`; `answer_extra_m1.md` (a4); `retrieval_extra`; top-20; một câu mỗi lệnh gọi. Điểm gộp 190 câu (hai kho khác nhau, chỉ để tham khảo): Accuracy 56,3, Recall 63,1, ngữ cảnh chứa đáp án 94,7; gộp 90 câu trên kho 80 trang: 60,0 / 64,7.

**36.7. a6: liệt kê mọi trạng thái trong khoảng thời gian (2026-12-02; `archive/answer_extra_m1_a6.md`, top-20, `--batch 1`, bỏ facet, 190 câu, mỗi tập một lần).** Thay đổi so với a4: câu "from A to B" thì trả cả trạng thái trước và sau thay đổi trong khoảng (tối đa 4, " | "), ngày/tháng/"before"/"after" vẫn một đáp án; thêm Ví dụ 6. Chấm bằng chính `Evaluator.short_eval` của DyG-RAG (Accuracy bao hàm, Recall), cùng hàm cho mọi cấu hình.

| Tập | a4 Accuracy / Recall | a6 Accuracy / Recall | Thêm / mất |
|---|---|---|---|
| 50 cũ (kho 80 trang) | 58,0 / 63,6 | 62,0 / 68,6 | 2 / 0 |
| 40 mới (kho 80 trang) | 62,5 / 66,0 | 62,5 / 65,7 | 2 / 2 |
| 100 mới (kho 174 trang) | 53,0 / 61,7 | 53,0 / 63,5 | 4 / 4 |
| gộp 190 câu | 56,3 / 63,1 | **57,4 / 65,3** | 8 / 6, p = 0,79 |

Câu gold nhiều đáp án (16): a4 đúng 2, a6 đúng 3, tức thay đổi chỉ sửa thêm 1 câu trong nhóm mục tiêu; số câu gold một đáp án bị trả nhiều đáp án tăng 11 lên 18 (đúng 105 lên 106). Sáu câu đúng ở a4 mất ở a6 (Guaita, Gordon Brown 2007, Payton, Rosa, Volterra, Fort Astoria) đều là đổi sang trạng thái khác, không liên quan đến liệt kê. **Kết luận: chênh +1,1 Accuracy và +2,2 Recall nằm trong nhiễu (p = 0,79), không dùng a6; giữ a4.** Dừng tune answer: a3, a4, a5, a6 không khác nhau có ý nghĩa.

## 37. Chạy extra trên TimeQA hard của DyG-RAG (thiết lập, 2026-12-02)

**Nguồn dữ liệu của họ** (`dataset/external/dyg_rag/TimeQA/`, tải từ Google Drive của họ): `Corpus.json` 3.159 tài liệu (`doc_id`, `title`, `context`), `Question.json` 2.613 câu (`id`, `question`, `answer`), `statistics.json` (3.159 tài liệu, 1.819.999 token, 3.078 câu gốc, lọc 465 câu đáp án rỗng còn 2.613).

**Quyết định (người dùng chốt):** câu hỏi, đáp án và cách chấm đều lấy từ `Question.json` và `evaluate.py` của chính họ, kể cả bước profile (profile chạy trên `question` của `Question.json`). Kho thì nạp 738 trang `test.hard` của mình (không dùng `Corpus.json` của họ).

**Đối chiếu kho của họ với dữ liệu của mình (kiểm bằng mã, không gọi LLM):**
- 2.611 trên 2.611 câu duy nhất của `Question.json` trùng đúng câu của `C/test.hard.jsonl`; 0 câu trùng với `train`/`dev` (2.613 dòng, 2 câu lặp). Vậy bộ câu hỏi của họ chính là `test.hard`.
- Kho của họ lấy từ ngữ cảnh của chính các câu `test.hard`: 93,2% câu trong `Corpus.json` có trong 738 trang `test.hard` của mình và 90,4% câu của 738 trang có trong `Corpus.json`; không trang `test.hard` nào bị phủ 0%, nhưng chỉ 485 trên 738 trang được phủ từ 90% câu trở lên (họ bỏ khoảng 10% câu, chắc là loại trùng lặp).
- Họ gộp các mục cùng tiêu đề của nhiều trang thành một tài liệu: chỉ 618 tiêu đề trùng tên trang `test.hard` (30 trùng `train`, 8 `dev`), 2.535 tiêu đề còn lại là tên mục ("Career" 43.080 từ, "History" 61.266 từ, "Early life" 29.665 từ; phần đầu trộn đoạn của nhiều người khác nhau). README của họ chỉ nói "aggregating context from original question" và loại trùng; repo không có script dựng kho.
- Vậy hai kho cùng nội dung, nhưng kho của họ mất tên thực thể ở nhiều đoạn, còn 738 trang của mình mỗi chunk có tiêu đề trang. Hệ extra dựa vào tiêu đề này để truy xuất, nên đây là điều kiện **thuận hơn cho mình**; phải ghi rõ khi báo điểm. Muốn cùng điều kiện tuyệt đối thì nạp thêm `Corpus.json` (chưa làm).

**Chấm điểm (cùng công thức với họ):** `Evaluator.short_eval` của họ (`evaluate_dygrag.py`, bản sao): Accuracy = đáp án chuẩn hóa nằm trong câu trả lời chuẩn hóa; Recall token; kèm Precision, F1, EM. Gold là trường `answer` của `Question.json`. Điểm cần nhớ: `answer` của họ chỉ giữ **một đáp án** cho mỗi câu (192 câu mà `test.hard` gốc có 2 đến 4 đáp án chỉ còn `targets[0]`; 192/192 trùng `targets[0]`), nên họ chấm dễ hơn cách mình chấm trên `dev.hard` (nối mọi đáp án bằng " | " và đòi chứa đủ). Chấm lại 190 câu `dev.hard` cũ theo kiểu "chỉ đáp án đầu": a4 56,8 / 63,2 (trước 56,3 / 63,1), a6 58,4 / 65,3 (trước 57,4 / 65,3). Còn 36 đáp án có dấu phẩy: `Evaluator` của họ tách theo dấu phẩy và đòi chứa đủ các phần (hành vi của họ, giữ nguyên).

**Cấu hình chạy (đóng băng, không tune trên `test.hard`):** ingest `ingest_extra_m1.md` (q9) + `end_from_dates`; `profiler_extra_m1.md` + `repair_before` + `use_facets=False`; `retrieval_extra` (BGE-M3, TinyBERT replace top 20); `answer_extra_m1.md` (a4), top-20, một câu mỗi lệnh, bỏ `null`; GPT-4o-mini qua Surplus (ghim openai), thinking mặc định của model. Kho: collection riêng `tam_chunks_extra_dygtest` (738 trang, không lẫn kho dev); cache ingest `data/llm_cache/ingest_extra_dygtest`. Script: `scripts/dyg_run.py` (20 luồng).

**Đo đạc (mọi lệnh gọi LLM):** `llm_calls.jsonl` (E2E, token vào/ra, thử lại, lỗi), `llm_raw.jsonl` (messages gửi và phản hồi thô; mã mới `src/tam/llm/rawlog.py`, gắn trong `get_llm`), cache (`data/llm_cache/<việc>/cache.sqlite`, chỉ có kết quả đã parse); `query_id` = `p<id>` (profile), `a<id>` (trả lời); thời gian truy xuất (embed, search, rerank) theo từng câu trong `dyg_<tag>.json`. **Ngoại lệ:** lần ingest 738 trang khởi động trước khi có `rawlog` nên chỉ có cache và `llm_calls.jsonl`, không có phản hồi thô. Các lần chạy a1 đến a6 trước đó cũng không có thô.

### 37.1 Kết quả chạy đủ 2.613 câu (2026-12-02, một lần, tag `full`)

Chạy `docs/eval/17_ingest_prompt_tune/scripts/dyg_run.py --tag full --n 0 --workers 50` với cấu hình đóng băng ở trên (chưa tune gì trên `test.hard`). Pilot 20 câu trước đó: Accuracy 60,0, Recall 64,2, 0 lỗi. Kết quả chi tiết từng câu: `local/tune_ingest/out/dyg_full.json` (scratch, git-ignored); log: `local/tune_ingest/dyg_full.log`; số liệu LLM: `output/20261202_165904/{llm_calls,llm_raw}.jsonl`; cache: `data/llm_cache/{profiler,answer}_extra_dyg_full/`.

**Chất lượng (chấm bằng `Evaluator` của DyG-RAG, gold của `Question.json`):** Accuracy **56,91**, Recall **63,48**, Precision 57,55, F1 58,43, EM 43,59. Top-20 chứa đáp án 92,7% số câu, ngữ cảnh MRR 0,640. Một lỗi profile, 0 câu trả lời rỗng.

**Đo đạc (50 luồng):**

| Mục | Giá trị |
|---|---|
| Lệnh gọi LLM | 5.227 (2.613 profile, 2.613 answer, 1 thử lại), 0 lỗi, 0 cache hit (cache mới) |
| Token | 15.497.614 vào (5.508.864 từ cache của nhà cung cấp), 176.629 ra |
| Token mỗi câu | profile 2.171 vào / 45 ra; answer 3.760 vào / 23 ra |
| E2E mỗi lệnh gọi | trung vị 1,60 s, p90 2,47 s, p99 17,5 s |
| Tốc độ sinh | trung vị 18,4 token/s |
| Thời gian từng giai đoạn | profile 124,8 s, truy xuất (tuần tự, GPU) 140,0 s (trung vị 52 ms mỗi câu), answer 110,2 s |
| Tổng thời gian LLM | 381,9 s; đỉnh 1.841 RPM, 6,96 triệu TPM |

**So với DyG-RAG (Accuracy / Recall, TimeQA hard, cùng 2.613 câu, cùng `Evaluator`):**

| Phương pháp | LLM | Accuracy / Recall |
|---|---|---|
| Vanilla RAG | Qwen2.5-14B | 37,58 / 44,14 |
| GraphRAG-L | Qwen2.5-14B | 40,26 / 46,28 |
| GraphRAG-G | Qwen2.5-14B | 10,10 / 13,83 |
| LightRAG-L | Qwen2.5-14B | 34,94 / 39,89 |
| LightRAG-G | Qwen2.5-14B | 6,66 / 8,12 |
| LightRAG-H | Qwen2.5-14B | 36,36 / 43,06 |
| HippoRAG | Qwen2.5-14B | 39,99 / 45,39 |
| E2GraphRAG | Qwen2.5-14B | 40,48 / 50,19 |
| DyG-RAG | Qwen2.5-14B | 58,78 / 67,02 |
| **extra (mình)** | GPT-4o-mini | **56,91 / 63,48** |

Số của họ lấy từ bài (Table 3, tự báo cáo; xem `docs/research/benchmarks_for_comparison/temporal_retrieval/01_DyG_RAG_TimeQA.md`); mình không chạy lại hệ của họ.

**Khác biệt phải nói khi đọc bảng:**
- **Kho:** mình nạp 738 trang `test.hard` có tiêu đề trang (mỗi chunk mang tên thực thể); họ dùng `Corpus.json` gộp theo tiêu đề mục nên mất tên thực thể ở nhiều đoạn. Điều kiện này thuận hơn cho mình (xem phần trên); chưa nạp `Corpus.json` để cùng điều kiện tuyệt đối.
- **LLM:** mình GPT-4o-mini (qua Surplus), họ Qwen2.5-14B tự phục vụ; baseline của họ chưa rõ có cùng LLM với DyG-RAG hay không.
- **Đơn vị truy xuất:** mình chunk có mốc thời gian (BGE-M3 + TinyBERT replace top 20), họ sự kiện + đồ thị, `top_k` 20.
- **Gold:** cả hai dùng một đáp án mỗi câu của `Question.json` (192 câu gốc nhiều đáp án chỉ còn đáp án đầu); 36 đáp án có dấu phẩy bị `Evaluator` tách.
- **Không có ý nghĩa thống kê** được tính cho chênh lệch với DyG-RAG (không có kết quả từng câu của họ). Với n = 2.613, sai số chuẩn của một Accuracy khoảng 1 điểm.

**Đọc kết quả:** extra cao hơn mọi baseline của họ (cao nhất 40,48 là E2GraphRAG) từ 16 điểm Accuracy trở lên và thấp hơn DyG-RAG 1,87 điểm Accuracy, 3,54 điểm Recall. Chênh với baseline lớn hơn nhiều sai số, nhưng khác kho và LLM (xem trên) nên không quy hết cho phương pháp. Số 56,91 gần với số trên `dev.hard` (56,3 / 63,1 trên 190 câu), nên cấu hình không bị tune quá mức vào dev.

**Ghi nhận thẳng:** trên TimeQA hard, extra thấp hơn DyG-RAG (56,91 so với 58,78 Accuracy; 63,48 so với 67,02 Recall) và không cần ghi là "tương đương". Đây không làm yếu kết luận của đồ án: extra chỉ dùng truy xuất vector có mốc thời gian, không dựng đồ thị, và vẫn vượt mọi baseline còn lại của họ; chênh với DyG-RAG nhỏ so với khác biệt về kho và LLM đã nêu (không tách được phần nào do phương pháp).

## 38. Agent A2 và A4 trên bộ extra (2026-12-02, GPT-4o-mini, đã so với DyG-RAG ở mục 38.4)

**Cấu hình** (script `docs/eval/17_ingest_prompt_tune/scripts/agent_run.py`, báo cáo `agent_report.py`, `agent_timing.py`; dùng lại `AgentLoop` và `VectorTools` của M1, không sửa `loop.py`, `vector_tools.py`, `agent_m1.md`): giữ như M1 kiểu B (`vector_search` hybrid dense + BM25 `k_cap` 50, `read_chunk` `neighbors` ≤ 5; A4 thêm `temporal_search` chế độ `range`, agent tự nêu `t_start`, `t_end`; **không có profiler**, agent chỉ nhận câu hỏi thô), `max_steps` 5, budget notice, `max_total_tokens` 200000, một người đọc. Khác M1, bắt buộc hoặc có chủ đích: collection BGE-M3 (`tam_chunks_extra_c80_m3`, 174 trang; `tam_chunks_extra_dygtest`, 738 trang cho `test.hard`); `temporal_search` dùng `retrieval_extra` (TinyBERT replace top 20, tham số X của M1); GPT-4o-mini qua Surplus (ghim openai, không Qwen); prompt `agent_extra_m1_v2.md` (= `archive/agent_extra_m1_v0.md`: bỏ đường "cannot be determined", cho nhiều đáp án khi thật sự nhiều); `--no-refuse` (ghi đè `BUDGET_LAST` chỉ trong script, vì dòng báo lượt cuối của vòng lặp M1 bảo nói "cannot be determined"); `--fix-read-chunk` (agent hay lấy số thứ hạng "1." làm `chunk_id`: 115/155 lệnh `read_chunk` của A4 sai id; mô tả công cụ được bọc lại trong script). `--preset v2` bật cả ba. Chấm bằng `Evaluator` của DyG-RAG (gold = các `targets` nối " | " trên dev; `answer` của `Question.json` trên `test.hard`). Giá USD là **giá niêm yết** GPT-4o-mini (0,15 vào, 0,075 trúng cache, 0,60 ra, USD/1M token), giá thật qua Surplus không có trong phản hồi.

**38.1 Tune trên 90 câu (50 cũ seed 42 + 40 mới seed 7), mỗi cấu hình chạy một lần, 20 luồng:**

| Cấu hình | A2 Acc / Rec | A4 Acc / Rec |
|---|---|---|
| v0 (pipeline a4 cùng 90 câu: 60,0 / 64,7) | 64,4 / 69,4 | 70,0 / 75,6 |
| v0 + `--no-refuse` | 68,9 / 72,4 | 70,0 / 75,9 |
| v1 (complete phrase + giới hạn liệt kê + tên chủ thể trong truy vấn) | 67,8 / 72,5 | 66,7 / 73,2 |
| v0 + `--no-refuse` + `--fix-read-chunk` (chốt, "v2") | 71,1 / 75,0 | 67,8 / 74,4 |

- Dao động giữa các lần chạy: chỉ đổi dòng báo lượt cuối đã đổi 8 trên 90 câu, nên sai số khoảng ±4 câu; mọi chênh dưới đó không đo được. **Dừng tune** sau hai vòng (đúng quy ước "đừng tune nhiều").
- v1 không tốt hơn: "complete phrase" làm câu trả lời phình thành cả câu (độ dài trung bình 40 lên 94 đến 108 ký tự; câu dài hơn 80 ký tự: A2 11 lên 54, A4 16 lên 46); `Evaluator` chỉ cần gold nằm trong chuỗi nên cho điểm ảo, và có câu lạc đề; giới hạn liệt kê làm mất các câu đúng nhờ liệt kê nhiều đáp án (trong v0, 39 trên 63 câu đúng của A4 có ít nhất 2 đáp án). Quy tắc có tác dụng rõ chỉ là bỏ từ chối. Bản v1 giữ ở `archive/agent_extra_m1_v1.md`. Không tách được từng quy tắc (v1 đổi cùng lúc), không chạy ablation vì nằm dưới dao động.
- Sau `--fix-read-chunk`: lệnh gọi mỗi câu A2 4,91 xuống 4,18, A4 3,83 xuống 3,37; token vào giảm 11 đến 17%; điểm đổi ±2 (trong dao động).

**38.2 A5 (A3 + `temporal_search`, kho văn bản `data/text_corpus_extra` 174 trang dựng bằng `build_corpus`) và 100 câu dev mới** (`questions_n100.jsonl`, chưa dùng để tune agent, kho 174 trang, cấu hình chốt):

| | A2 | A4 | A5 | pipeline a4 |
|---|---|---|---|---|
| 90 câu tune, Acc / Rec | 71,1 / 75,0 | 67,8 / 74,4 | 70,0 / 75,4 | 60,0 / 64,7 |
| 100 câu mới, Acc / Rec | 67,0 / 76,2 | 63,0 / 73,1 | 64,0 / 75,8 | 53,0 / 61,7 |
| Gộp 190 câu, Acc | 68,9 | 65,3 | 66,8 | 56,3 |

A5 chỉ gọi `temporal_search` (111) và `read_chunk` (135); không gọi `grep`, `read_page`, `list_pages`, `vector_search` lần nào, nên thực chất bằng A4. Ba hệ không phân biệt được trong sai số; cả ba cao hơn pipeline 10 đến 14 điểm trên 100 câu mới. A5 không chạy trên `test.hard`.

**38.3 Chạy `test.hard` của DyG-RAG** (2.613 câu của `Question.json`, kho 738 trang, 50 luồng, `--preset v2`, tag `full`, một lần mỗi agent; kết quả `local/tune_ingest/out/agent_{A2,A4}_full{,_report,_timing}.json`):

| | A2 | A4 | pipeline (mục 37.1) |
|---|---|---|---|
| Accuracy / Recall | 66,44 / 73,31 | **71,07 / 77,35** | 56,91 / 63,48 |
| Precision / F1 / EM | 40,94 / 48,86 / 15,92 | 44,49 / 52,51 / 19,10 | 57,55 / 58,43 / 43,59 |
| Chuỗi đáp án hiện trong văn bản công cụ | 84,7% | 89,3% | ngữ cảnh top-20 chứa đáp án 92,7% |
| Lệnh gọi LLM thật (tổng) | 11.025 (4,22 mỗi câu) | 9.720 (3,72 mỗi câu) | 5.227 (2,0 mỗi câu) |
| Lệnh công cụ | `vector_search` 4.880, `read_chunk` 3.910 (34 lỗi id) | `temporal_search` 3.583, `read_chunk` 4.176 (35 lỗi), `vector_search` 99 | |
| Token vào / ra mỗi câu | 6.811 / 168 | 6.319 / 178 | 5.930 / 68 |
| Token vào / cache (tổng) | 17,80 triệu / 0,70 triệu (3,9%) | 16,51 triệu / 0,67 triệu (4,0%) | 15,50 triệu / 5,51 triệu (35,5%) |
| USD niêm yết (tổng / mỗi câu) | 2,88 / 0,0011 | 2,71 / 0,0010 | 2,02 (tính từ 15,50 triệu vào, 5,51 triệu cache, 0,18 triệu ra) |
| E2E mỗi lệnh gọi LLM (p50 / p90 / p99) | 1,67 / 2,79 / 15,9 giây | 1,80 / 2,88 / 8,1 giây | 1,60 / 2,47 / 17,5 giây |
| Thời gian mỗi câu (p50 / p90) | cả câu 8,9 / 20,3 giây (LLM 8,4 / 19,9) | LLM 7,4 / 11,4 giây (thời gian cả câu của đợt phát lại không dùng được) | |
| Thử lại (429) | 445 | 294 | 1 |
| Thời gian chạy thực | 595 giây | khoảng 9 phút (hai đợt, do treo) | 382 giây tổng LLM |

Phân bổ thời gian: công cụ chỉ chiếm khoảng 3% thời gian mỗi câu ở A2 (`vector_search` p50 0,11 giây, `read_chunk` 6 ms). Ở A4, `temporal_search` đo ở lớp công cụ p50 2,49 giây nhưng truy xuất thật trong retriever chỉ p50 **49 ms** (embed 22, search 39, rerank 7,7, neighbors 1,3 ms); phần còn lại là chờ khóa GPU (ước p50 2,5 giây mỗi câu, p90 5,0 giây) vì phải tuần tự hóa 50 luồng trên một GPU 6 GB. Mọi câu của A2 dùng hết 5 lượt (A2 không tự dừng, bị budget notice ép trả lời); A4 trung vị 4 lượt.

**Sự cố khi chạy A4 (ghi để tái lập):** lần chạy đầu treo sau khoảng 150 câu (hai kết nối TCP tới Surplus không hoàn thành); lần chạy lại cùng tag bị kẹt một luồng ở `ssl.recv` (một phản hồi không về, `timeout` 120 giây của profile không cắt được); dừng theo PID và chạy lại, mọi lệnh đã xong trúng cache nên chỉ câu kẹt gọi lại. Số đo LLM của A4 trong bảng gộp từ ba thư mục `output/20261202_184206`, `_185604`, `_190854` (487 + 9.230 + 3 lệnh gọi thật, tổng 9.720, không trùng); `agent_A4_full_report.json` chỉ phản ánh đợt phát lại nên các cột LLM (E2E, thử lại, thời gian) của báo cáo đó lệch, bảng trên đã lấy số gộp. Từ lần này `agent_run.py` ghi `stacks.log` (ngăn xếp mọi luồng mỗi 10 phút) để chẩn đoán treo.

**Cache của nhà cung cấp** thấp (khoảng 4% ở 50 luồng; dev 20 luồng 18 đến 31%; pipeline DyG 35,5%): OpenAI chỉ cache khi tiền tố dài từ 1.024 token (bội của 128), lượt 1 của agent chỉ 766 token nên không bao giờ trúng; tải trải trên ít nhất 24 `system_fingerprint` nên cache theo máy bị loãng (suy đoán chưa kiểm chứng). Agent M1 trên DeepSeek cache 54 đến 67%, M2 67,0%, M3 64,3% (DeepSeek cache bội của 64 token, kể cả prompt dưới 1.024 token, dùng chung giữa các luồng): không so trực tiếp phần trăm cache hay USD giữa M1 và extra.

**38.4 So với DyG-RAG (Qwen2.5-14B, cùng 2.613 câu, cùng `Evaluator`):** A4 71,07 / 77,35 và A2 66,44 / 73,31, so với DyG-RAG 58,78 / 67,02 và pipeline extra 56,91 / 63,48. Đọc kết quả phải kèm các điều sau: (1) khác kho (738 trang có tiêu đề trang của mình so với `Corpus.json` gộp theo tiêu đề mục của họ) và khác LLM (GPT-4o-mini so với Qwen2.5-14B); (2) agent được lợi từ cách chấm "gold nằm trong câu trả lời": Precision chỉ 41 đến 44 và EM 16 đến 19 (pipeline 57,6 và 43,6), tức câu trả lời dài hơn và hay liệt kê nhiều đáp án; trong v0, 39 trên 63 câu đúng của A4 trên 90 câu dev (62%) có từ 2 đáp án liệt kê trở lên; (3) agent có tối đa 5 lượt LLM và nhiều lệnh gọi hơn pipeline (3,7 đến 4,2 so với 2,0 lệnh mỗi câu; chi phí niêm yết khoảng 1,3 đến 1,4 lần pipeline) trong khi DyG-RAG xây đồ thị riêng. Chưa kiểm định thống kê vì không có kết quả từng câu của họ; với n = 2.613 sai số chuẩn khoảng 1 điểm nên chênh A4 so với DyG-RAG (12 điểm) và A4 so với A2 (4,6 điểm) lớn hơn sai số, nhưng không quy hết cho phương pháp vì khác kho và LLM.

**Phạm vi so sánh (người dùng chốt 2026-12-02):** DyG-RAG báo cáo ba bộ (TimeQA hard 2.613 câu, TempReason 5.397, ComplexTR 312); đồ án chỉ so trên **TimeQA hard**, vì bộ này khớp Cơ chế 1 (truy xuất theo mốc thời gian; xem `docs/research/benchmarks_for_comparison/temporal_retrieval/01_DyG_RAG_TimeQA.md` dòng 81). TempReason và ComplexTR nghiêng về Cơ chế 2 (dòng thời gian, nhiều bước), chưa tải, chưa đo; không viết kết luận chung về DyG-RAG ngoài TimeQA hard.

**Việc đọc tay (một người đọc, không có judge):** trên 90 câu pipeline, 5 câu sai theo `Evaluator` đúng nghĩa (VP-8S so với Patrol Squadron 8-S, thứ tự từ của Catalonia, Sevilla so với Sevilla FC, VA-113, Talladega College so với "in Alabama") và khoảng 8 câu có thể đúng (gold chỉ nêu một trong nhiều trạng thái cùng lúc); A4 v0 khoảng 6 và 6; A2 v0 khoảng 4 và 5. Tức điểm "đúng nghĩa" cao hơn điểm `Evaluator` khoảng 5 đến 8 điểm ở cả pipeline lẫn agent, không làm đổi thứ tự.

### 38.5 Chỗ lưu mọi thứ (để truy lại sau)

Mọi mốc ngày 2026-12-02. Mã chưa commit (HEAD `731d16d`). `output/`, `data/`, `local/`, `dataset/` đều bị git bỏ qua: chỉ nằm trên máy này (dữ liệu gốc ở Hugging Face theo `docs/process/12_DATA_LAYOUT.md`).

**Quy ước log:** mỗi thư mục `output/<ngày_giờ>/` có `llm_calls.jsonl` (mỗi lệnh gọi LLM: `ts`, `query_id`, `kind`, `profile`, `ok`, `e2e_s`, `attempts`, `retry_wait_s`, `e2e_net_s`, `input_tokens`, `output_tokens`, `cached_input_tokens`, `tokens_per_s`), `llm_raw.jsonl` (messages gửi và phản hồi thô: `outputs[].text`, `tool_calls`, `usage`, `response_metadata` gồm `system_fingerprint`), `run.log` (log đầy đủ, mức DEBUG, có dòng `temporal_search timings_ms=...` kèm `query_id`), `config.resolved.yaml` (cấu hình đã giải quyết), và với agent thêm `agent_trace.jsonl` (sự kiện `llm`, `tool` kèm `e2e_s` mỗi lệnh công cụ, `end`), `tool_texts.jsonl` (văn bản công cụ đưa cho agent; mọi lần chạy có, trừ A2 tag `v0`), `run_meta.json` (agent, tag, prompt, tools, model, collection, `max_steps`, `n`, `workers`), `stacks.log` (chỉ có từ lần chạy lại A4; ngăn xếp luồng mỗi 10 phút khi treo). `query_id`: pipeline `p<id>` (profile) và `a<id>` (trả lời), `id` là của `Question.json`; agent `q<chỉ số 3 chữ số>` theo thứ tự câu trong lần chạy. Cache LLM (chỉ giá trị đã parse và đoạn xem trước) ở `data/llm_cache/<việc>/cache.sqlite`; khóa = schema + model + messages, không gồm `extra_body`.

**Cấu hình LLM:** profile `surplus_gpt_4o_mini` trong `configs/config.dev.yaml`: `gpt-4o-mini`, `base_url https://api.surplusintelligence.ai/v1`, `temperature 0`, `timeout 120`, `extra_body {provider: openai}` (ghim OpenAI, không OpenRouter), thinking mặc định của model (không có), `structured_output false` (gọi thường kèm schema JSON), `stream_usage true`, khóa `SURPLUS_API_KEY` nạp từ `local/tune_ingest/.env.sh` (không in). Embedding BGE-M3 (1024 chiều, `data/model/embedding/sentence_transformers/`), rerank `cross-encoder/ms-marco-TinyBERT-L-2-v2` (`data/model/reranker/`), Qdrant `localhost:6333`. `retrieval_extra`: `w1 0,7`, `w2 0,3`, `decay_lambda 0,25`, `open_decay 0,05`, `end_mode unknown_decay`, `decay_from end`, `time_mode range`, `overlap binary`, `t_unknown 0,2`, `sparse_weight 0` (pipeline) hoặc hybrid dense + BM25 (công cụ `vector_search` của agent), `top_n 50`, `top_k 20` (pipeline `test.hard`), `rerank_top 20`, `rerank_mode replace`, `rerank_pool final`, `rerank_norm minmax`, `rerank_time true`, `rerank_temporal true`. T_now: `2026-12-02`.

**Dữ liệu và kho:**

| Thứ | Vị trí |
|---|---|
| DyG-RAG TimeQA | `dataset/external/dyg_rag/TimeQA/{Corpus,Question,statistics}.json` (Question.json 2.613 câu, gold = `answer`) |
| Bản sao mã chấm DyG-RAG | `docs/eval/17_ingest_prompt_tune/dyg_code/evaluate_dygrag.py`, `prompt.py` |
| 738 trang `test.hard` | `dataset/eval/extra_dygtest_subset.json`; collection `tam_chunks_extra_dygtest` (15.274 điểm) |
| 80 trang C80 + 94 trang mới | `local/tune_ingest/pages_C80.txt`, `pages_N100.txt`; collection `tam_chunks_extra_c80_m3` (3.861 điểm: 1.750 + 2.111) |
| 100 câu dev mới | `local/tune_ingest/questions_n100.jsonl` (seed 11); 94 trang: `dataset/eval/extra_n100_subset.json` |
| 90 câu tune agent | dựng trong `agent_run.py` từ `dataset/full_dataset/C/dev.hard.jsonl`: 50 cũ `Random(42).sample`, 40 mới `Random(7).sample` loại 50 cũ |
| Kho văn bản cho A5 | `data/text_corpus_extra/` (174 file `.txt`, đoạn `[#i]` khớp chunk id) |
| Cache ingest 738 trang | `data/llm_cache/ingest_extra_dygtest/` (1.053 mục, gộp từ 20 shard `_s0.._s19`); log LLM ingest: `output/20261202_1538*`; lần embed: `output/20261202_162338` |
| Cache pipeline `test.hard` | `data/llm_cache/profiler_extra_dyg_{pilot,full}/`, `data/llm_cache/answer_extra_dyg_{pilot,full}/` |

**Mã và prompt (chưa commit):** `scripts/ingest_extra.py`, `src/tam/llm/rawlog.py` (log thô), `src/tam/embedding/providers/sentence_transformers.py`, `src/tam/retrieval/temporal/rerank_st.py`, `src/tam/query/range_profiler.py` (`repair_before`, `use_facets`), `src/tam/llm/prompts/{ingest_extra,profiler_extra,answer_extra,agent_extra_m1_v2}.md`, `archive/{agent_extra_m1_v0,agent_extra_m1_v1,answer_extra_m1_a1,a3,a5,a6}.md`; scripts đánh giá trong `docs/eval/17_ingest_prompt_tune/scripts/`: `dyg_run.py` (pipeline), `agent_run.py`, `agent_report.py`, `agent_timing.py`, `answer_run*.py`. Handoff: `local/handoff/HANDOFF_2026-12-02_1611.md`.

**Pipeline trên `test.hard`:** pilot 20 câu `output/20261202_165203` (Acc 60,0 / Rec 64,2), đủ 2.613 câu `output/20261202_165904` (56,91 / 63,48); kết quả từng câu `local/tune_ingest/out/dyg_{pilot,full}.json` (có số liệu thời gian, token từng câu), log `local/tune_ingest/dyg_{pilot,full}.log`. Lệnh: `python docs/eval/17_ingest_prompt_tune/scripts/dyg_run.py --tag full --n 0 --workers 50`.

**Mọi lần chạy agent** (kết quả từng câu và tóm tắt: `local/tune_ingest/out/agent_<A>_<tag>.json`, báo cáo đủ chỉ số `..._report.json`, thời gian công cụ `..._timing.json`; log màn hình `local/tune_ingest/agent_<A>_<tag>.log` (riêng `full`: `agent_<A>_th_full.log`, A4 còn `agent_A4_th_full2.log` và `agent_A4_th_full3.log` cho hai lần chạy lại; pilot `test.hard`: `agent_<A>_th_pilot.log`); cache `data/llm_cache/agent_extra_<A>_<tag>/`). Lệnh chung: `python docs/eval/17_ingest_prompt_tune/scripts/agent_run.py --agent <A2|A4|A5> --tag <tag> [--set dev90|new100|testhard] [--n N] [--prompt extra_v0|extra] [--no-refuse] [--fix-read-chunk] [--preset v2] --workers <20|50>`; `agent_report.py <A> <tag>`; `agent_timing.py <A> <tag>`.

| Tag | Mục đích | Tập, luồng | Thư mục `output/` (A2 / A4) | Acc / Rec (A2 / A4) |
|---|---|---|---|---|
| `smoke2` | thử 3 câu | dev, 3 | – / `20261202_173258` | – / 100,0 / 100,0 (3 câu) |
| `v0` | prompt v0, chưa chỉnh | 90 câu dev, 20 | `173328` / `173423` | 64,4 / 69,4; 70,0 / 75,6 |
| `v1` | prompt v1 (`archive/agent_extra_m1_v1.md`) + `--no-refuse` | 90, 20 | `174225` / `174318` | 67,8 / 72,5; 66,7 / 73,2 |
| `v0nr` | v0 + `--no-refuse` (`--prompt extra_v0`) | 90, 20 | `175103` / `175158` | 68,9 / 72,4; 70,0 / 75,9 |
| `v0nrfix` | v0 + `--no-refuse` + `--fix-read-chunk`; A5 cùng cấu hình | 90, 20 | `180155` / `180249`; A5 `180659` | 71,1 / 75,0; 67,8 / 74,4; A5 70,0 / 75,4 |
| `new100` | cấu hình chốt trên 100 câu mới | 100 câu, 20 | `181110` / `181705`; A5 `181830` | 67,0 / 76,2; 63,0 / 73,1; A5 64,0 / 75,8 |
| `th_pilot` | pilot `test.hard`, `--n 20` | `testhard`, 50 | `182152` / `182215` | 70,0 / 73,3; 75,0 / 79,2 |
| `full` | **`test.hard` đủ 2.613 câu, `--preset v2`** | `testhard`, 50 | A2 `20261202_183158`; A4 **ba thư mục** `184206` (lần đầu, treo), `185604` (lần chạy lại, 9.230 lệnh gọi thật, dừng ở câu kẹt), `190854` (phát lại, 3 lệnh gọi thật) | 66,44 / 73,31; 71,07 / 77,35 |

Chú ý khi truy: (1) với A4 `full`, `agent_A4_full.json`/`_report.json` ghi `run_dir` là `190854` (đợt phát lại, gần như toàn cache hit nên cột LLM của báo cáo không đại diện); số đo LLM thật (9.720 lệnh gọi) cộng từ ba thư mục `agent_trace.jsonl` lọc `event = llm` và `cache_hit = false`. (2) Các lần `v0nr`, `v0nrfix`, `v1`, `new100` dùng `--prompt extra_v0` hoặc `extra` ở các phiên bản prompt khác nhau; prompt `agent_extra.md` trước đây là v1 và đã đổi tên (xem `src/tam/llm/prompts/archive/`), nên `v1` tái lập bằng `--prompt extra_v1`. (3) A2 tag `v0` chạy trước khi `agent_run.py` ghi `tool_texts.jsonl`, `gold_text_step`, `cache_hits` nên thiếu các cột này (A4 `v0` đã có). (4) Trần: `--max-steps 5` (mặc định), `max_total_tokens` 200.000, budget notice bật. (5) Trong `agent_report.py`, USD theo giá niêm yết; số cache là của nhà cung cấp, không phải cache sqlite của mình.

**Chưa làm / chưa quyết:** commit hai lô (`git add src scripts tests configs`; `git add docs`); (đã xóa 2026-12-02: `tam_chunks_extra_c80` (bge_small, bỏ dở), `tam_chunks_dev_tune_t40_q8`, `_q8e`, `dataset/eval/t40_subset.json`; `tam_test_200a1918` rỗng cũng đã xóa); nạp thêm `Corpus.json` của DyG-RAG để cùng điều kiện kho (chưa làm); kiểm định thống kê với DyG-RAG (không có kết quả từng câu của họ); đo ablation từng quy tắc của v1 (không làm: dưới dao động).

### 38.6 Cache của pipeline và agent (2026-12-02)

**Pipeline extra** (`output/20261202_165904`, 5.227 lệnh gọi, 15,50 M token vào): cache thật của OpenAI **35,55%**.

**M1 tách pipeline và agent** (test_clean, 399 câu × 4 phần, DeepSeek/GLM; `docs/eval/17_ingest_prompt_tune/scripts/m1_cache_split.py`, kết quả `local/tune_ingest/out/m1_test_clean_cache_split.json`): pipeline P1–P10 **44,2%** (4.000 lệnh gọi, 7,00 M token vào; mỗi hệ 42,7–46,3%); agent A1–A5 **63,0%** (5.990 lệnh gọi, 15,93 M token vào; A1 64,9, A2 53,6, A3 67,2, A4 58,1, A5 67,3). Agent cache cao hơn pipeline vì mỗi lượt gửi lại toàn bộ hội thoại trước.

**Cache OpenAI của agent extra (khi tiền tố đủ ngưỡng 1.024 token):** A2 **59,2%**, A4 **61,3%**.

### 38.7 Lựa chọn model ở M1 và extra (để giải thích khi được hỏi)

**M1 (`test_clean`):** ingest vector bằng Gemini 3.5 flash-lite (`google_35`, 21/10/2026, `output/20261021_230913`); profile câu hỏi bằng Gemini 3.1 flash-lite (`google_31`, 24/10/2026, `output/20261024_143251`, 400 câu); trả lời và agent bằng DeepSeek V4.1 Flash qua OpenCode (28/11/2026); judge GLM-5.3 qua Surplus. Chỉ pipeline P1–P10 dùng profile (dùng chung một file); agent A1–A5 không có profile (`run_agent_search.py` không có `--profiler`). Các lệnh gọi LLM của ingest và profile không nằm trong chi phí M1 ở mục 38.6.

**Lý do chọn:** model có sẵn lúc đó và chi phí (rẻ, đủ nhanh). Ingest và profile là bước gán nhãn thời gian cho chunk hoặc câu hỏi, không phải suy luận nhiều bước, nên dùng model nhỏ. Kết quả hai bước này lưu thành dữ liệu cố định, dùng chung cho mọi hệ so sánh. Judge khác model trả lời để tránh model tự chấm câu trả lời của chính nó. Gemini 3.1 và 3.5 khác nhau do thời điểm chạy và model sẵn có, không phải chủ ý thiết kế.

**Extra:** GPT-4o-mini cho mọi bước (ingest, profile, trả lời, agent), qua Surplus ghim openai. Lý do: có sẵn qua API, rẻ, chạy ổn 50 luồng; mục 17 so Qwen2.5-14B (model của DyG-RAG) với GPT-4o-mini trên 20 trang thì không có khác biệt có ý nghĩa (p = 0,454, mẫu nhỏ); dùng một model cho mọi bước thì không có biến model trộn lẫn. Khác DyG-RAG (Qwen2.5-14B) về LLM, đã ghi ở mục 38.4.

**Hạn chế:** chưa thử model mạnh hơn cho ingest/profile nên không biết ngưỡng độ mạnh cần thiết; chưa thử đổi model ingest hoặc profile của M1 để xem kết quả có đổi không.
