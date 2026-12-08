# Tiêu chí chọn bài báo/bộ dữ liệu để so sánh (M1, M2, M3) và đợt tìm cho M2

Ghi 2026-12-02. Gom tiêu chí rải rác ở `00_README.md` (2026-10-30), `conflict_resolution/06_NEW_TEMPORAL_CONFLICT_CANDIDATES.md` (2026-11-30), `temporal_retrieval/05_NEW_TEMPORAL_RETRIEVAL_CANDIDATES.md` mục 0 (2026-12-01), cập nhật theo yêu cầu của người dùng 2026-12-02. Mục 3 trở đi là kết quả đợt tìm M2: **mỗi bài đã mở nguồn gốc (arXiv HTML, GitHub, Hugging Face, Google Drive) và đối chiếu từng tiêu chí bắt buộc**; ô nào không đọc được ghi rõ lý do (HTTP 503, vượt giới hạn dung lượng...), không đoán.

> **Độ tin cậy.** Trang arXiv HTML được đọc qua công cụ tóm tắt: khoảng 40.000 ký tự đầu là nguyên văn, phần sau là bản tóm tắt do model viết. Số liệu nào chỉ lấy từ phần tóm tắt được đánh dấu `[T]`. Phải đối chiếu PDF trước khi đưa `[T]` vào luận văn. Số không đánh dấu là nguyên văn hoặc đọc trực tiếp từ file/trang.

## 1. Tiêu chí chung (đã chốt, cập nhật 2026-12-02)

**Bắt buộc** (thiếu một mục là loại, trừ khi ghi chú khác):

1. Tiếng Anh.
2. Quy mô vừa (kho dưới khoảng 5M token; bộ cỡ 100 triệu câu bị loại).
3. Có số baseline đã công bố.
4. Phương pháp mô tả đủ rõ.
5. Model nêu tên (và bản nếu có).
6. Metric/cách chấm rõ: bài phải nêu cách tính metric. **Mã chấm và giấy phép chỉ là điểm cộng** (người dùng chốt lại 2026-12-02, áp cho M2; thiếu hai thứ này không bị loại và không bị hạ bậc "đạt có điều kiện").
7. Dữ liệu công khai, đầy đủ, tải được.
8. Đúng cơ chế đang so (M1: câu hỏi có mốc T rõ; M3: có cấu trúc cũ/mới; M2: mục 2).

**Chỉ là điểm cộng, không loại vì thiếu:** có mã công khai; có prompt (cơ chế mình khác nên prompt khác là bình thường, mình tự tune); judge LLM (có hoặc không đều được; nếu có thì nêu model); giấy phép sạch; split cố định; kho đi kèm; kết quả từng câu của baseline; ước chi phí.

**Loại sớm:** dữ liệu không public hoặc không đầy đủ; không nêu model; chấm nhập nhằng; không phải tiếng Anh; không có mốc T (M1).

**Đã loại theo quyết định của người dùng:** ChronoQA (tiếng Trung), FRESCO, HoH (M1: không có mốc T), TG-RAG/ECT-QA cho M1.

## 2. Tiêu chí riêng cho M2 (nhẹ hơn, 2026-12-02)

Bộ phải hướng tới trả lời đúng các loại câu mà M2 của đồ án đang hỏi (xem `docs/eval/10_TIMELINE_DATASET_DESIGN.md` mục 6 và 10): **`list`** (liệt kê các mốc/mục thỏa điều kiện trong một giai đoạn), **`summary`** (tổng hợp một giai đoạn), **`first_last_next`** (mốc đầu, cuối, kế tiếp), **`order_gap`** (thứ tự và khoảng cách giữa hai mốc). Đáp án phải dùng từ hai sự kiện trở lên (một mốc là M1).

- **Bắt buộc thêm:** có ít nhất một trong các loại câu trên (list / summary / đầu-cuối-kế tiếp / thứ tự-khoảng cách).
- **Xếp hạng (không bắt buộc):** có nhiều loại trong bốn loại hơn; kho văn bản đi kèm hoặc lấy lại được; gold evidence; metric có Precision đi kèm Recall (tránh thưởng liệt kê dư); baseline có retrieval/RAG; baseline dùng cùng LLM với mình (extra dùng GPT-4o-mini); kho thật (không tổng hợp); có split.

## 3. Kết quả: bảng xếp hạng M2

Đạt bắt buộc (mục 1 và 2) xếp trước, hạng theo mức hợp loại câu của M2 và tính tái hiện được. "Hợp loại câu": L = list, S = summary, F = first/last/next, O = order/gap.

| Hạng | Bài / bộ | Hợp loại câu | Đạt bắt buộc? | Vì sao xếp ở đây |
|---|---|---|---|---|
| 1 | **ECT-QA** (TG-RAG, 2510.13590) | L (Enumeration 462), S (abstract 100), thứ tự tương đối (before/after 201) | Đạt | Có cả list và summary, tiếng Anh, kho 1,58M token, baseline gồm GPT-4o-mini (cùng LLM với extra), dữ liệu HF MIT. Trừ điểm: miền tài chính, judge LLM, không có mã chấm, số câu lệch 1.005/1.105 |
| 2 | **TLQA** (2506.21783, ICTIR 2025) | L (kèm khoảng thời gian) | Đạt | Wikipedia thật, đúng dạng "lịch sử một thực thể", metric Precision/Recall/F1 + Temporal Overlap/Jaccard, baseline GPT-4o-mini, mã chấm có trong repo. Trừ điểm: chỉ có list (không first/next/order), gold evidence chỉ là infobox, kho 2,12 GB trên Google Drive, hai quan hệ (P39, P54) |
| 3 | **TimE** (2505.12891, NeurIPS 2025 D&B) | F, O (Order Compare, Order Reasoning, Timeline, Duration, Computation) | Đạt | Dữ liệu HF CC-BY-4.0, bảng baseline đầy đủ, metric EM/F1 không cần judge. Trừ điểm: không có list/summary; kho Wiki/Dial là ngữ cảnh tổng hợp đưa thẳng vào prompt (không phải truy xuất); prompt chấm không có trong repo; model API không ghi bản |
| 4 | **TCELongBench** (2406.02472) | O (TLB-order: xếp 3 sự kiện), đọc hiểu, dự báo | Đạt (sau khi mã chấm, giấy phép thành điểm cộng) | Câu thứ tự là xếp hạng ba câu, có kho tin thật; baseline có bản model đầy đủ (`gpt-3.5-turbo-0613`, `-1106`, `gpt-4-1106-preview`), metric nêu công thức. Trừ điểm: kho 885 MB (ước khoảng 42M token, mỗi câu chỉ cần kho của một sự kiện), dữ liệu sinh bằng gpt-3.5, người đánh giá giải TLB-order đúng 71,11% (độ khó, không phải tỉ lệ nhãn sai); điểm cộng thiếu: giấy phép và mã chấm |
| 5 | **MemoryAgentBench / EventQA** (2507.05257, ICLR 2026) | F ("kế tiếp") | Đạt | Chung repo với FactConsolidation (đã chọn cho M3), MIT, nhiều baseline (BM25, HippoRAG-v2, Mem0...). Chỉ có loại "kế tiếp", trên tiểu thuyết (không có mốc ngày); số baseline `[T]` |

### Loại (có lý do)

| Bài / bộ | Lý do loại | Điều kiện để xét lại |
|---|---|---|
| **Timeline17 / Crisis / Entities** (người dùng loại 2026-12-02) | Đầu vào là cụm từ khóa chứ không phải câu hỏi, chỉ hợp loại summary; bài không nêu ngôn ngữ; giấy phép dữ liệu không nêu; ROUGE đo trùng chữ. Chi tiết ở mục 4.6 | Không |
| **TimelineQA** (Meta; người dùng loại 2026-12-02) | Không có bản dữ liệu dựng sẵn, phải tự sinh bằng mã; kho tổng hợp theo mẫu; baseline cũ (RAG-Token, RoBERTa, Tapex). Chi tiết ở mục 4.7 | Không |
| **ADQAB** (TA-RAG; người dùng loại 2026-12-02) | Chỉ trắc nghiệm xu hướng cổ phiếu, không list/summary/first/next; chưa đọc được README và kho. Chi tiết ở mục 4.8 | Không |
| **HistoryBankQA** (2509.12720) | **Dữ liệu chưa công khai**: bài ghi "sẽ phát hành khi được nhận"; liên kết mã chỉ là repo ẩn danh trả về trang rỗng. (Loại câu rất hợp: sắp xếp, đếm, thời lượng, 10 ngôn ngữ trong đó có tiếng Anh.) | Khi phát hành dữ liệu |
| **TimelineAgent / QUEST** (2610.25733, EMNLP 2026) | Bài ghi dữ liệu ở `github.com/taolusi/QUEST`, nhưng repo chỉ có `README.md` (1 commit), không có dữ liệu, mã, giấy phép; ngôn ngữ bài không nêu; truy vấn dạng chủ đề, không phải câu hỏi | Khi repo có dữ liệu |
| **TimelineReasoner** (2605.12518) | Không có URL dữ liệu hay mã; Open-TLS dựng bằng tìm kiếm web trực tiếp (Serper + Jina) nên không cố định; bài không nêu ngôn ngữ | Khi có bản phát hành |
| **TIM** (2506.21616) | Dữ liệu TLS-I tiếng Trung; "sẽ phát hành sau khi được nhận", không có URL dữ liệu, mã hay prompt; ngoài ra số bài báo lệch giữa bảng và văn bản (1.252.017 và 100.000) | Khi phát hành và có bản tiếng Anh |
| **DTELS** (2411.09297, NAACL 2025) | Dữ liệu **tiếng Trung**; mã chấm đầy đủ không có (chỉ bản đơn giản); metric dùng GPT-4o | Không |
| **TDBench** (2508.02045, ICLR 2026) | Không có kho văn bản: dữ liệu là bảng thời gian, trả lời kín (closed-book) hoặc nối thêm dòng bảng vào câu hỏi; không đo được bộ nhớ truy xuất trên văn bản; judge DeepSeek-R1-14B chỉ chấm phần mốc thời gian | Nếu tự dựng bảng thời gian từ kho của mình |
| **TimelineKGQA** (2501.04343) | Đồ thị tri thức (ICEWS, CronQuestions), không có kho văn bản; không có baseline LLM; bài sau (SCoP, 2609.22213) báo bản gốc có bản ghi trùng/rời rạc, không kiểm được | Không |
| **ComplexTempQA** (2406.04866) | 100.228.457 câu: vượt xa mức quy mô vừa; không có kho văn bản kèm theo; câu hỏi chủ yếu so sánh/đếm | Không |
| **ChronoQA** (2508.12282) | Tiếng Trung (người dùng đã loại) | Không |
| **TimeSET** (2403.00990) | Sắp xếp sự kiện **trong một bài** Wikinews (50 bài trong bài, 118 trong repo), không truy xuất, không phải bộ nhớ; số baseline LLM thấp (7B–70B few-shot) | Không |
| **CrisisLTLSum** (2210.14190) | Tweet khủng hoảng, neo theo tweet hạt giống; không có câu hỏi; baseline BART/BERT cần huấn luyện; ROUGE; ngôn ngữ không nêu | Không |
| **TACTICAL** (ECAI 2025) | Phân loại nhị phân hai phiên bản bài Wikipedia ("change/no_change"), không phải hỏi đáp hay dòng thời gian; không tìm thấy bài arXiv, không có baseline có số, dataset card trống, không có giấy phép dữ liệu | Không |

## 4. Chi tiết từng bài đạt (đối chiếu từng tiêu chí)

Ký hiệu: ✔ đạt, ◐ đạt một phần (ghi rõ), ✘ không đạt, ? đã thử nhưng không đọc được (ghi lý do).

### 4.1 ECT-QA (TG-RAG) — hạng 1
- Bài: [arXiv 2510.13590](https://arxiv.org/abs/2510.13590) (15/10/2025, chỉ có bản arXiv, chưa thấy nơi đăng). Mã: [hanjiale/Temporal-GraphRAG](https://github.com/hanjiale/Temporal-GraphRAG). Dữ liệu: [HF austinmyc/ECT-QA](https://huggingface.co/datasets/austinmyc/ECT-QA) (35,7 MB).
- Tiếng Anh ✔ (HF: English; transcript họp báo cáo thu nhập). Quy mô ✔: 480 transcript, 24 công ty, 5 ngành, 2020–2024, **1,58 triệu token**; kho gốc 384 tài liệu + kho mới 96 tài liệu.
- Câu hỏi (Bảng II, nguyên văn): **1.005** câu cụ thể + 100 câu trừu tượng. Theo phạm vi thời gian: một mốc "in" 483, nhiều mốc "between" 321, tương đối "before/after" 201. Theo kiểu suy luận: Comparison 282, **Enumeration 462**, Unanswerable 261. Câu trừu tượng ("How/Why", tóm tắt theo chủ đề): 43 một mốc + 57 nhiều mốc. Ví dụ list: "What was EPAM Systems, Inc.'s utilization in each quarter after 2024 Q1?"; ví dụ summary: "How did energy companies navigate cost pressures and enhance profitability across 2024?".
- **Số câu lệch:** văn bản bài (Mục V-A) và thẻ HF ghi 1.105, nhưng Bảng II, README GitHub và phép cộng 656 + 349 đều ra 1.005. Dùng 1.005. Không đếm trực tiếp được trong file câu hỏi (trang GitHub trả HTTP 503 hai lần).
- Baseline ✔ (Bảng III, câu gốc trên kho gốc, `[T]`): LLM-GT 0,902 / NaiveRAG 0,385 / QD-RAG 0,380 / GraphRAG 0,405 / LightRAG 0,406 / HippoRAG2 0,410 / **TG-RAG 0,599** (độ đúng "Correct"; kèm Refusal, Incorrect, ROUGE-L, F1). Model: lập chỉ mục `Gemini-2.5-flash-lite`; trả lời và **judge `GPT-4o-mini`** (không ghi bản); embedding `text-embedding-3-small`; Bảng IX thêm Llama-3.3-70B-Instruct, Qwen3-235B-A22B-Instruct-2507, DeepSeek-R1.
- Metric ✔ nêu rõ: Correct/Refusal/Incorrect (judge so từng phần tử với đáp án và bằng chứng), ROUGE-L, F1 mức token; câu trừu tượng so cặp (win rate) theo Comprehensiveness, Diversity, Temporal Coverage, Overall. Mã chấm/judge: **không có** trong repo (commit "remove eval in readme"); prompt judge nằm trong phụ lục bài (chỉ đọc được bản tóm tắt `[T]`).
- Dữ liệu ✔: file `ect-qa/corpus/{base,new}.jsonl.gz` và `ect-qa/questions/{local,global}_{base,new}.jsonl` (README GitHub); thẻ HF dùng tên file khác (`questions/local_questions_old.json`...), cần đối chiếu khi tải. Giấy phép: thẻ HF ghi MIT; **file LICENSE của repo trả 404** nên giấy phép mã không xác nhận được.
- Còn thiếu (đã thử): mẫu bản ghi câu hỏi (GitHub 503 hai lần), mã judge, bản của model judge.
- Hợp M2: list (Enumeration) và summary (abstract) trong một bộ; có cả kho cập nhật (kho mới), dùng được cho M3.

### 4.1a ECT-QA: cấu trúc dữ liệu và đề xuất track cho graph M2 (2026-12-02)
- **Bản ghi** (HF `austinmyc/ECT-QA`, `data/{old,new}/<sector>-<mã>-<năm>-q<n>.json`): `company_name`, `stock_code`, `sector`, `year`, `quarter`, `URL`, `raw_content`, `cleaned_content`, `token_count`. Mỗi file là **một công ty trong một quý** (24 công ty × 20 quý = 480). Mẫu kiểm: Crocs 2024 Q1: `raw_content` 47.819 ký tự (có Q&A), `cleaned_content` 18.907 ký tự, 3.556 token, **chỉ phần Prepared Remarks** (không có Q&A). Mới kiểm một bài.
- **Cấu trúc bài:** chỉ chia theo người nói (Operator, IR, CEO, CFO), không có đề mục chủ đề. CEO nói chiến lược, sản phẩm; CFO nói số liệu và guidance. Track vì vậy phải do LLM gán lúc ingest.
- **Câu hỏi** (`questions/local_questions_{old,new}.json`: 656 + 349 = 1.005; trường `question`, `answer`, `reasoning_type`, `question_type`, `num_hops`, `evidence_list`; nhãn hai trục có sẵn từng câu). **Nhiều câu hỏi nhiều công ty cùng lúc** (ví dụ free cash flow của 5 công ty trong 2023 q2; công ty nào có AFFO growth cao nhất trong 5 công ty). Có câu nhắc "Q2 2026", "2026-q1" trong khi kho tới 2024: **chưa đọc nhãn**, chưa biết có phải câu không trả lời được.
- **Số lần nhắc chỉ số trong 1.005 câu** (đếm chuỗi con, một câu có thể tính nhiều lần): cash 219, revenue 154, free cash flow 144, operating margin 134, net income 86, tax 77, earnings per share 73, gross margin 66, repurchase 60, EBITDA 58, store 46, guidance 42, dividend 40, operating income 34, debt 27, expense 23, capital expenditure 22, utilization 21.
- **Đề xuất 10 track (danh sách đóng, chưa kiểm trên transcript cả 24 công ty):** `revenue` (doanh thu, tăng trưởng, comparable/same-store) · `margin` (gross/operating margin) · `earnings` (net income, operating income, EBITDA, EPS) · `cash_flow` (operating/free cash flow, capex, tiền mặt) · `capital_return` (mua lại cổ phiếu, cổ tức) · `balance_sheet` (nợ, đòn bẩy, thanh khoản) · `costs_tax` (chi phí, SG&A, thuế, amortization) · `operations_kpi` (cửa hàng, người dùng, utilization, sản lượng, bookings) · `sector_metrics` (AFFO, NOI, doanh số theo mảng...) · `guidance_other` (guidance, chiến lược, sản phẩm, vĩ mô).
- **Khóa chỉ số chuẩn hóa** đi kèm trong track (vd `free_cash_flow`, `adjusted_ebitda`), vì cùng một chỉ số có thể gọi khác nhau giữa các quý ("adjusted" so với "GAAP"); cách chuẩn hóa chưa thiết kế.
- **Cách dựng graph:** trang = công ty (lấy từ metadata); ingest từng transcript độc lập (song song) để trích sự kiện (chỉ số, giá trị, quý) gán track; nối theo (công ty, track) sắp theo quý bằng cạnh kế tiếp, không đóng `end_time` (Timeline ≠ Conflict). `start`/`end` = đầu/cuối quý.
- **Việc phải sửa so với mã M2 hiện có:** `window.py` chỉ hiểu năm 4 chữ số và thập niên (cần "2021 Q2", "after 2024 Q1", "between … and …"); `_entries` chọn **một** trang (cần chọn nhiều trang theo tên công ty trong câu); 9 track hiện có là cho tiểu sử, phải thay bằng 10 track trên; prompt ingest mới.
- **Nhóm `sector_metrics`:** mỗi công ty thuộc một ngành (trường `sector` có sẵn trong metadata) và truy xuất chọn trang công ty trước rồi mới chọn track, nên nhóm này chỉ chứa chỉ số của đúng công ty đó; tách nhỏ theo ngành là có thể (`sector_metrics` + trường `sector` của trang) mà không cần thêm track.

### 4.1b ECT-QA: model index Gemini 2.5 Flash-Lite qua Surplus, chọn Flex (2026-12-02)
- **Mục đích:** dùng cùng model index với TG-RAG (họ index bằng `Gemini-2.5-flash-lite`; free tier của Google chỉ còn khoảng 20 lượt/ngày nên không dùng được). Trả lời và judge vẫn là GPT-4o-mini như họ. Ingest M1 của repo dùng Gemini 3.5 Flash-Lite (niêm yết 0,30 / 2,50 mỗi 1M, đắt hơn 2.5 Flash-Lite 3 lần ở chiều vào, 6 lần ở chiều ra).
- **Cấu hình:** profile `surplus_gemini_25_flash_lite` trong `configs/config.dev.yaml`: `model_id: google/gemini-2.5-flash-lite`, `base_url: https://api.surplusintelligence.ai/v1/resources/vercel/v1` (**thiếu `/v1` cuối thì 403 `platform_route_refused`**), khóa trong biến `SURPLUS_VERCEL_API_KEY` (`.env`, tách khỏi `SURPLUS_API_KEY`). Gọi thử qua `invoke_structured` có cache (`data/llm_cache/ping_gemini25fl/`): trả lời đúng, 72 token vào, 11 ra, lần chạy lại trúng cache. Chưa đặt `extra_body`; thinking: các lần gọi thử có `reasoning_tokens = 0` (mẫu nhỏ). Khóa cache không chứa `extra_body`, nên bản Flex phải dùng thư mục cache riêng.
- **Giá niêm yết** (dữ liệu model của Surplus, mỗi 1M token vào / ra): chuẩn 0,10 / 0,40; **Flex 0,05 / 0,20** (trường `service_tiers.flex`); Priority 0,18 / 0,72; id `google/gemini-2.5-flash-lite-batch` 0,05 / 0,20.
- **Flex:** thêm `"service_tier": "flex"` vào thân yêu cầu (với `extra_body`: `{service_tier: "flex"}`). Đã kiểm: phản hồi có `service_tier: "flex"` (chuẩn thì `serviceTier: null`). Nếu tầng không có sẵn thì Vercel âm thầm hạ về giá chuẩn, nên phải đọc trường này. Độ trễ ở yêu cầu nhỏ không khác (chuẩn 1,22 / 1,22 / 1,94 s; Flex 1,41 / 1,63 / 1,29 s), chưa thử dưới tải nhiều luồng.
- **Giá thực bị tính** (header `x-si-list-cost-micro` và `x-si-buyer-cost-micro`; cùng yêu cầu 9.717 token vào, 1 ra; micro-USD): chuẩn niêm yết 972, bị tính 680 (70%); Flex niêm yết 486, bị tính 340 (**35% giá chuẩn**: Flex nửa giá, Surplus giảm 30% trên đó). Hiệu dụng mỗi 1M: chuẩn 0,07 / 0,28; **Flex 0,035 / 0,14**. Ở đường Vercel, `usage.cost` trong thân là giá niêm yết, số tiền thật ở header (thân không có `usage.buyer_cost_micro`).
- **GPT-4o-mini qua Surplus (đường `/v1`):** thân phản hồi có `usage.buyer_cost_micro`. Lô pipeline extra `output/20261202_165904` (5.227 lệnh): tổng bị tính **$0,2418** so với niêm yết tự tính từ in/out/cache **$2,0175**, hệ số 0,1199 (giảm khoảng 88%), ổn định giữa các lệnh (p5 0,118, p95 0,121) và không đổi giữa lệnh có và không cache. Đơn giá hiệu dụng suy ra: 0,018 (vào), 0,009 (vào cache), 0,074 (ra) mỗi 1M. Vậy số "USD 2,02" trong handoff là giá niêm yết, chi phí thật khoảng $0,24. `buyer_cost_micro` lưu trong `llm_raw.jsonl`, không có trong `llm_calls.jsonl`.
- **So hai model:** Gemini 2.5 Flash-Lite Flex (0,035 / 0,14) đắt hơn GPT-4o-mini hiệu dụng (0,018 / 0,074) khoảng 1,9 lần. Ước index kiểu TG-RAG (6,3M vào + 7,1M ra): Flex khoảng $1,21; chuẩn $2,43; GPT-4o-mini $0,64 (phép tính của mình, chưa tính trả lời và judge).
- **Batch: không dùng.** Gọi `google/gemini-2.5-flash-lite-batch` ở endpoint chat trả 404 `model_not_found`; tài liệu Surplus không mô tả cơ chế Batch; Google nêu Batch tối đa 24 giờ. Quyết định: dùng Flex.
- **API Surplus hữu ích:** `GET /api/markets/keys` (công khai: giảm giá, hạn mức hôm nay của từng nhà cung cấp; Vercel 30%, cap $130/ngày dùng chung, còn $107 lúc đo), `GET /v1/prices` (công khai, chỉ thị trường chính), `GET /v1/resource/book/{provider}` (cần khóa), `GET .../v1/models` (giá niêm yết kèm `service_tiers`), tiền tố `/min{N}` để chỉ nhận offer giảm tối thiểu N%.
- **Hạn chế:** mức giảm 30% và hạn mức ngày thay đổi theo thời điểm (đo 2026-12-02, một mẫu); Flex có thể bị hủy hoặc chờ khi hệ thống tải cao (theo tài liệu Google); chưa đối chiếu số dư ví Surplus với tổng `x-si-buyer-cost-micro`.

### 4.1c ECT-QA: ingest thử, cách TG-RAG tổ chức, thiết kế truy xuất của hệ mình (2026-12-03)

**Dữ liệu (đã tải về `dataset/external/ect_qa/`, 38 MB, gitignored):** `data/old` 384 transcript (2020–2023), `data/new` 96 (2024), `questions/{local,global}_questions_{old,new}.json`. Mỗi transcript = một công ty × một quý (tên file `ngành-mã-năm-quý`). `raw_content` là cả trang Motley Fool (có Q&A), `cleaned_content` chỉ giữ Prepared Remarks; `token_count` đếm trên bản cleaned (tổng 480 bài = 1.583.661, khớp 1,58M của bài báo) nên kho của họ chỉ gồm Prepared Remarks và hệ mình ingest đúng phần này. `URL` chỉ là nguồn gốc, không dùng. Nhãn quý của dataset là nhãn của transcript (ADSK `2021-q2` là cuộc gọi "Q2 fiscal year '21"), nên lấy quý từ metadata file, không suy từ ngày.

**Câu hỏi (1.005 câu cụ thể):** 744 câu trả lời được có `evidence_list` (câu trích chuẩn kèm tên file); 130 câu (17%) cần 1 transcript, 614 (83%) cần từ 2, 393 (53%) từ 4, 84 từ 6; 584 trên 744 câu chỉ dùng một công ty (nhiều quý của cùng công ty là chỗ khó chính). Khớp tên 24 công ty: 440 câu nêu đúng 1 công ty, 200 câu 2 công ty, 199 câu từ 3; 166 câu không khớp công ty nào (phần lớn là công ty ngoài kho như Nomura, Nintendo, đáp án `unanswerable`; con số hơi cao vì xử lý dấu sở hữu). Không câu nào trong 1.005 câu (cả câu, đáp án, evidence) nhắc ESG (kiểm từ khóa). 390 câu cực trị (highest/lowest), 239 câu "mỗi quý/năm": ingest phải trích đủ giá trị mọi quý, không chọn lọc.

**TG-RAG tổ chức thế nào (bài, mục III và phụ lục, đọc bản HTML 2026-12-03):**
- **Cạnh = bộ bốn** (thực thể 1, thực thể 2, thời điểm, mô tả quan hệ), trích bằng LLM từ mỗi chunk 1.200 token (chồng 100). Ví dụ Bảng XI: (Western Digital Corporation, Operating Cash Flow, 2020 Q2, "In 2020 Q2, Western Digital Corporation's operating cash flow was $257 million."). Cùng một cặp thực thể ở hai quý là **hai cạnh riêng** (cạnh song song). Mô tả cạnh có công ty, kỳ, đại lượng, giá trị: gần như `claim` của hệ mình. Kho cơ sở (384 bài) có 16.817 thực thể và 28.157 cạnh (Bảng VIII). Mỗi cạnh nhớ chunk nguồn.
- **Đồ thị hai tầng:** tầng thực thể (cạnh mang mốc τ) và cây thời gian (năm, quý, tháng, ngày) là chỉ mục riêng, nút thời gian nối tới các cạnh đang hiệu lực. Mỗi nút thời gian có một **báo cáo thời gian**: đoạn tóm tắt do LLM viết (từ dưới lên) về sự kiện nổi bật, tương tác, xu hướng của mọi cạnh và báo cáo con gắn với nút đó (không phải tóm tắt từng sự kiện, không dùng để embed).
- **Truy vấn local (Thuật toán 1):** (1) LLM đọc câu hỏi lấy các mốc thời gian (logic at/before/after/between, dạng "2022-Q2") và khớp vào nút thời gian; (2) lấy **top K = 20 cạnh** (không phải chunk, không phải thực thể) theo cosine giữa embedding câu hỏi và embedding mô tả cạnh, trên toàn bộ cạnh, chưa lọc thời gian; 20 cạnh này và các nút đầu mút (tối đa 40) tạo đồ thị con (đọc: không mở rộng thêm); (3) lọc các cạnh có mốc trong cửa sổ làm hạt giống; (4) PPR chạy trên đồ thị thực thể con đó (không chạy trên nút thời gian; thời gian chỉ dùng làm bộ lọc và hạ điểm cạnh ngoài cửa sổ về 0); (5) điểm chunk = tích (1 + cosine) của các cạnh của chunk × tổng điểm cạnh; chỉ chunk nguồn của các cạnh (tối đa 20 chunk), không có reranker hay LLM xếp hạng lại; (6) xếp chunk theo điểm và nhét **chunk gốc** vào prompt cho tới đủ **12.000 token** (khoảng 10 chunk); nút, cạnh, mô tả cạnh không vào prompt. Bài không giải thích vì sao chỉ gửi chunk (suy đoán: bộ trích có thể sai hoặc sót).
- **Truy vấn global (câu trừu tượng):** bằng chứng = chunk điểm cao nhất (10% ngân sách) + báo cáo thời gian của các nút trong cửa sổ (90%); mỗi mẩu bằng chứng được LLM rút ra các "điểm" (mô tả, độ quan trọng, độ tin cậy), bỏ điểm tin cậy thấp cho vừa cửa sổ 24.000 token, xếp theo độ quan trọng, rồi LLM tổng hợp thành câu trả lời. Không biết điểm 0,599 của câu cụ thể dùng chế độ nào.
- Thứ tự local: hiểu thời gian câu hỏi, truy xuất ngữ nghĩa trước, lọc thời gian sau. Điểm yếu suy ra: 20 cạnh chọn theo độ giống trước khi lọc thời gian, và K = 20 giới hạn số sự việc lấy được (câu cần 4 chỉ số × 5 quý đã chạm trần; các chunk lấy kèm mang thêm sự kiện lân cận). Không đọc được: tên chính xác phần chi tiết phụ lục, k và ngân sách token của baseline.

**Vì sao các baseline thấp (0,385–0,410):** câu trả lời rải qua nhiều transcript giống nhau, retriever không có lọc thời gian hay công ty; bỏ truy xuất theo thời gian khỏi TG-RAG thì Correct tụt về 0,382 ≈ NaiveRAG 0,385; LLM-GT đạt 0,902 nên reader không phải điểm nghẽn. Đây là suy ra từ ablation của họ, hệ mình chưa có số đo. Bộ M2 cũ (Wikipedia, `docs/eval/12`) dễ vì kho nhỏ (khoảng 31 chunk/trang, phủ chunk gold ở k = 15 là 0,90–0,94) và câu hỏi nêu thực thể: dense/hybrid thuần 0,728/0,747 hơn graph cố định 0,700; chỉ agent + graph (0,853) cao nhất.

**Thiết kế truy xuất cho ECT-QA (chưa viết mã):**
1. Profiler câu hỏi trả: công ty (so gần đúng mềm tên trong câu với danh sách tên có trong kho, lấy 1–2 tên giống nhất nếu vượt ngưỡng; không chắc thì không lọc và để hybrid tìm trang, vì tên công ty nằm trong văn bản được nhúng; không so khớp mã ngắn như "O", "MAC", "HD"; không liệt kê biến thể tay; hệ phải chạy cả Wikipedia nên không dùng danh sách cứng. Khi chọn công ty bằng hybrid thì hệ cũng "lấy top trước rồi mới mở rộng" như TG-RAG; chỉ khi tên khớp chắc mới lọc đi trước), cửa sổ quý (sửa `window.py` hiểu "2021 Q2", "after 2024 Q1", "from … to …"; ưu tiên bao phủ hơn độ sát), track (nhiều nhãn, ưu tiên bao), không lọc cứng theo khóa chỉ số.
2. Trong (công ty, track, cửa sổ): xếp hạng theo độ giống câu hỏi và `claim`; cắt theo **ngân sách token** (đề xuất 8.000–12.000, ngang TG-RAG để so công bằng) thay vì `max_events=40` (khoảng 1.600 token). `_entries` phải chọn nhiều trang cho câu nhiều công ty; câu so sánh nhiều công ty trong một quý tra thêm theo (quý, track) trên mọi công ty.
3. Không có công ty nào trong 24 khớp: từ chối (phần lớn 261 câu `unanswerable`).
4. **Chỉ mục vector cho sự kiện (chưa xây):** nhúng chuỗi `công ty | quý | track | claim` (có tên công ty và kỳ trong văn bản nhúng, giống mô tả cạnh của TG-RAG) + BM25 cùng chuỗi, hybrid RRF; payload: công ty, track, khóa chỉ số, kỳ dạng số thứ tự quý (để lọc khoảng), basis, chunk_id. Chuỗi nhúng nên thêm tiền tố kỳ chuẩn và track vì claim chỉ nói "third quarter", không có năm (ví dụ `EOG | 2021-Q3 | cash_flow | EOG Resources, Inc. generated $1.4 billion of free cash flow in the third quarter.`). Thêm bộ chunk thô của transcript (khoảng 1,3 nghìn chunk 1.200 token) để (a) chọn trang khi tên không khớp, (b) làm NaiveRAG đối chứng; quay về câu gốc đã có sẵn qua trường `evidence` của sự kiện nên **chưa viết logic đường lùi về chunk**, chờ đo độ sót (agent có công cụ `read_chunk` nhưng có thể không gọi). Số sự kiện ước 17 nghìn (480 × khoảng 36). Embedder của hệ mình tự do (so với số công bố chỉ cần cùng model trả lời GPT-4o-mini và cùng judge); chỉ NaiveRAG do mình tự chạy làm đối chứng phải dùng cùng embedder với hệ mình để chênh lệch chỉ do cách tổ chức. Chọn embedder còn chờ quyết định (`text-embedding-3-small` hoặc BGE-M3 đã có trong repo).

**Ingest thử (6 bài: EOG, SPG, ADSK × 2021-q2, q3; Gemini 2.5 Flash-Lite qua Surplus Flex; script `local/ect_trial/ingest_trial.py`, prompt `local/ect_trial/prompts/ingest_v0..v3.md`, kết quả `out_v0..v3.json`, cache `data/llm_cache/ect_trial_*`; mỗi phiên bản một lần):**
- Đầu ra mỗi sự kiện: track (10 track đóng: revenue, margin, earnings, cash_flow, capital_return, balance_sheet, costs_tax, operations_kpi, sector_metrics, guidance_other), khóa chỉ số snake_case, claim, evidence (câu trích nguyên văn, từ v3), value, `period_start/end` dạng `YYYY-Qn`, basis (actual/guidance/historical). Công ty và quý lấy từ metadata file.
- Sự kiện sau lọc: v1 233, v2 218, v3 188 (cả 6 bài; mỗi bài khoảng 24–42).
- **Bịa số (số trong `value` không có trong văn bản, đã loại các ca chữ sang số):** v1 0, v2 8 (cả 8 ở ADSK q3: doanh thu $1,05 tỷ, EPS $1,16, thu nhập non-GAAP $362 triệu, dòng tiền hoạt động $448 triệu, RPO...; số thật của Autodesk nhớ từ huấn luyện), v3 4 (EPS $1,04, EPS GAAP $0,20, EBITDA $430 triệu, doanh thu $1,05 tỷ; model còn tự dựng câu trích). v1 đã bỏ nhầm dòng "Use only what the text says" của v0; v3 đưa lại thành mục Grounding và thêm `evidence`. Kiểm bằng code (câu trích phải có nguyên văn trong bài, `value` phải nằm trong câu trích) loại 6 sự kiện ở v3 (5 ADSK q3 gồm 1 gắn nhầm `billings_growth` 13% là con số của doanh thu, 1 SPG q2 "twice" bị loại oan do số viết bằng chữ). Còn lại sau lọc: 0 số bịa; chưa đo được trường hợp câu trích thật nhưng gắn sai chủ thể hay kỳ. Mỗi cấu hình chạy một lần, mẫu nhỏ, đổi nhiều thứ cùng lúc nên không tách được nguyên nhân bịa.
- **Kỳ:** v1 trả chuỗi tự do (khoảng 38 dạng); v2 và v3 yêu cầu `period_start` không bao giờ trống kèm quy tắc suy luận và ví dụ; lỗi còn lại: một sự kiện sai một quý (SPG q2 `expiring_leases_completed` kết thúc 2021-Q3 trong cuộc gọi Q2, không có căn cứ trong câu).
- **Model không tuân lệnh bỏ ESG** (EOG còn 6 sự kiện mỗi bài): lọc bằng regex sau khi trích (`\bghg|greenhouse|emission|methane|flaring|water_reuse|net-zero|climate|\bcarbon`). Khử trùng bằng code (cùng khóa, kỳ, basis, value, claim); còn trùng khác chữ (ADSK q2 `maintenance_revenue` 4 lần cho 2 fact).
- **Khóa chỉ số:** 87 khóa, chỉ 1 khóa nằm ở hơn một track (`well_cost_reduction`); khóa sai nghĩa (cổ tức tổng tiền gắn `dividend_per_share`, `guidance_other` làm khóa, % khóa chi phí giếng gắn vào `operating_cost_per_barrel`); khóa không đều giữa các quý (`adjusted_earnings_per_share` so với `earnings_per_share` cùng EPS điều chỉnh của EOG). Vì vậy **khóa chỉ để nhóm/khử trùng/gợi ý, không lọc cứng**; bước gộp khóa sau ingest (đếm khóa trên 480 bài, gộp theo chuỗi, một lệnh LLM nhỏ cho khóa hiếm) chưa làm.
- **Độ sót (script `local/ect_trial/recall.py`, không gọi API):** chỉ 8 câu evidence chuẩn rơi vào 6 bài, 8/8 được phủ (số và câu trích); mẫu quá nhỏ. Đề xuất ingest trọn 20 quý của EOG (20 lần gọi, khoảng $0,02) để đo tử tế.
- Track lệch ví dụ: `deals_over_1_million` vào `revenue`, `well_cost_reduction` lúc `costs_tax` lúc `operations_kpi`. Bài EOG q2 phình (khoảng 30 sau lọc nhưng nhiều chi tiết vận hành ít giá trị).
- **Chi phí ước cho 480 bài:** quan sát khoảng 4.900 token vào và 5.200 token ra mỗi bài, Flex khoảng $0,43 (giá chuẩn khoảng $0,86); nếu trúng nguồn giảm 50% của Surplus (đo 2026-12-03, 14 lần gọi liên tiếp đều bị tính 50% niêm yết, kể cả với tiền tố `/min50`; nguồn 50% còn $40 hạn mức/ngày dùng chung) thì khoảng $0,31.
- **Google trực tiếp không dùng được:** Gemini 2.5 Flash-Lite trả 404 "no longer available to new users" (kiểm 2026-12-03); toàn bộ lần gọi đi Surplus Flex (profile `surplus_gemini_25_flash_lite_flex`; profile `google_25_flash_lite` giữ để tham chiếu). Flex đôi khi lỗi 400 "Flex API is not supported" khi Google 503 và gateway chuyển sang Vertex; thử lại thì qua. `max_tokens` phải đặt (mặc định cắt ở 4.096 token làm hỏng JSON).

### 4.1d ECT-QA: phát hiện khi đọc lại bài (2026-12-03)

1. **Phạm vi của số 0,599:** Bảng III là *base queries trên base corpus*: **656 câu cụ thể** (`local_questions_old`) trên **384 transcript** (2020–2023). 349 câu mới (`local_questions_new`, cần dữ kiện 2020–2024) và 96 transcript 2024 thuộc phần cập nhật (Bảng IV). Bài ghi "1,105 specific queries" nhưng 656 + 349 = 1.005 (lỗi chép trong bài). Trong 656 câu base, **160 câu (24,4%) là `unanswerable`**; bằng chứng của các câu base chỉ rơi vào 282 trong 384 transcript. Câu mới: 101 trên 349 (28,9%) `unanswerable`, 74 trên 153 transcript evidence là file 2024. Phép so chính vì vậy chỉ cần ingest 384 transcript cũ (khoảng $0,34 Flex), phần 96 transcript 2024 dùng cho thử cập nhật. Các thống kê 4.1c tính trên cả 1.005 câu.
2. **Chỉ lấy Prepared Remarks là chính thức:** bài mục IV-B ghi "we only keep the prepared remarks section and discard the rest"; 24 công ty có đủ transcript mọi quý 2020–2024, 5 ngành.
3. **"Correct" rất có thể đã gồm từ chối đúng:** LLM-GT có Correct 0,902, Incorrect 0,075 (Refusal khoảng 0,023, tổng bằng 1) trong khi 24–26% câu là `unanswerable`; nếu từ chối đúng không tính vào Correct thì Refusal của LLM-GT phải lớn hơn nhiều. Đây là suy luận từ con số, bài không nói thẳng. Hệ quả: từ chối đúng 160 câu base đóng góp tới khoảng 0,24 điểm Correct, và từ chối nhầm câu trả lời được bị tính vào Refusal (TG-RAG 0,191). Câu `unanswerable` gồm ba loại: thực thể không có trong kho (Nomura, Nintendo), kỳ không có (2018, 2026), chỉ số hoặc fact không có dù công ty có trong kho (ví dụ DXC "organic growth rate"). Vì vậy phải từ chối theo *bằng chứng không đủ*, không chỉ theo tên công ty.
4. **Prompt trả lời local của họ nằm trong phụ lục** ("ONLY answer if you have clear, unambiguous evidence", từ chối nếu mơ hồ hay thiếu, chunk xếp theo độ liên quan) và prompt chấm cũng có (chấm theo từng yếu tố; mình mới đọc bản cho câu `unanswerable`, cần đọc bản cho câu trả lời được). Dùng cùng prompt trả lời (chỉ đổi dạng ngữ cảnh) và dựng lại judge theo phụ lục thì phép so mới công bằng. Câu cụ thể chấm được hoàn toàn (đáp án mình so với đáp án chuẩn, không cần câu trả lời của hệ khác).
5. **Câu trừu tượng không so được với số công bố:** phép chấm là so cặp hai câu trả lời (giám khảo chỉ thấy câu hỏi và hai câu trả lời), repo GitHub `hanjiale/Temporal-GraphRAG` chỉ có mã và dữ liệu, không có file đáp án hay kết quả của hệ nào, nên không tái tính được Bảng V nếu không chạy lại baseline. Quyết định tạm: bỏ phần trừu tượng khỏi phạm vi so sánh công bố; không so với NaiveRAG vì không có ý nghĩa với số công bố.
6. **Ablation (Bảng VII):** bỏ lọc thời gian thì Correct 0,599 → 0,382 và Refusal tăng lên 0,423; bỏ PPR chỉ tụt vừa phải; bỏ cả lọc thời gian lẫn PPR còn tốt hơn chỉ bỏ lọc thời gian (PageRank không có lọc thời gian truyền nhiễu). Phần lớn giá trị đến từ lọc thời gian, không phải đồ thị hay PPR, nên thiết kế của hệ mình (không PPR, thu hẹp công ty, track, cửa sổ trước) không bỏ mất thành phần quan trọng.
7. **Cách sinh câu hỏi:** GPT-4o-mini trích từ mỗi tài liệu các cặp (từ khóa, mốc thời gian, câu bằng chứng), gom bằng HDBSCAN, mỗi câu hỏi dùng 3–8 câu bằng chứng cùng một thực thể sự kiện; lọc bằng 4 tiêu chí LLM rồi duyệt tay. Đơn vị bằng chứng là một câu, nên sự kiện kèm câu trích nguyên văn của hệ mình cùng độ chi tiết với đáp án chuẩn; đo độ phủ theo `evidence_list` là phép đo đúng. Câu trừu tượng được sinh từ nhóm khoảng 18,22 tài liệu theo metadata (kỳ, công ty, ngành) với 10 persona; có 43 câu một mốc và 57 câu nhiều mốc.
8. **Chi phí index của họ:** 6,3 triệu token vào và 7,1 triệu token ra trên 384 bài (cùng Gemini-2.5-flash-lite với mình), cập nhật 96 bài là 1,6 triệu vào và 2,0 triệu ra (GraphRAG: 30,0 triệu vào, 7,8 triệu ra). Ước hệ mình theo số đo thử (khoảng 4.900 vào và 5.200 ra mỗi bài): khoảng 1,9 triệu vào và 2,0 triệu ra cho 384 bài.

### 4.1e ECT-QA: phạm vi đo đã chốt và đầu vào từng bảng (2026-12-03)

**Bài báo:** *RAG Meets Temporal Graphs: Time-Sensitive Modeling and Retrieval for Evolving Knowledge*, arXiv 2510.13590 (https://arxiv.org/abs/2510.13590, HTML: https://arxiv.org/html/2510.13590v1). Mã và dữ liệu: https://github.com/hanjiale/Temporal-GraphRAG.

**Quyết định (người dùng chốt):** chỉ đo **Bảng III và Bảng IV** (câu cụ thể, đủ 5 metric: Correct, Refusal, Incorrect, ROUGE-L, F1, kèm chi phí index). Bỏ: câu trừu tượng (Bảng V chỉ có tỷ lệ thắng theo cặp của TG-RAG trước 3 baseline, không có điểm tuyệt đối, không có đáp án của hệ nào); Bảng IX (đổi model trả lời); ablation (Bảng VII); NaiveRAG đối chứng tự chạy; chạy lại baseline. Phần phân tích chia theo loại câu chỉ dùng nội bộ để chẩn đoán.

**Đầu vào:**

| | Bảng III | Bảng IV |
|---|---|---|
| Kho | 384 transcript (2020–2023) | 480 transcript (thêm 96 bài 2024) |
| Câu | 656 base | 656 base (đo lại) + 349 mới = 1.005 |

| `reasoning_type` | Base | Mới |
|---|---|---|
| enumeration | 313 | 149 |
| comparison | 183 | 99 |
| unanswerable (out-of-scope) | 147 | 95 |
| unanswerable (nonfact) | 13 | 6 |

| `question_type` | Base | Mới |
|---|---|---|
| single-time, multi-keywords | 185 | 75 |
| single-time, multi-companies | 124 | 99 |
| multi-time | 246 | 75 |
| relative-time | 101 | 100 |

Gộp lại như Bảng II của bài: một mốc 483, nhiều mốc 321, tương đối 201; enumeration 462, comparison 282, unanswerable 261 (tổng 1.005). Bảng II chỉ là thống kê tập dữ liệu, không phải kết quả, không cần đo.

`num_hops` (bài không dùng từ này; trong file là **số câu bằng chứng** của câu hỏi, bài nói mỗi câu hỏi gom 3–8 câu bằng chứng cùng một thực thể sự kiện), không phải số bước vector hay graph: base 0 (unanswerable) 160, 3: 159, 4: 164, 5: 92, 6: 28, 7: 24, 8: 29; mới 101, 75, 78, 54, 17, 16, 8. Transcript là bằng chứng: 282/384 (base), 153 (mới, 74 là file 2024).

**Cập nhật dữ liệu theo quy trình của họ (mục III-A4):** *cập nhật vào đồ thị đã có*, không dựng lại. Trích quadruple từ bài mới và gộp vào đồ thị; chỉ tạo nút thời gian mới khi cần; sinh time report cho nút lá mới rồi cập nhật dần các báo cáo tổ tiên; nút không bị ảnh hưởng giữ nguyên (1,6M vào + 2,0M ra token, so với GraphRAG phải sinh lại toàn bộ 30,0M + 7,8M). Hệ của mình ingest từng transcript độc lập thành sự kiện nên cập nhật = ingest thêm 96 bài rồi thêm vào chỉ mục; chi phí cập nhật là chi phí 96 bài, so với 1,6M/2,0M của họ.

**Quyết định lưu trữ (người dùng chốt 2026-12-03): GraphDB là Neo4j.** Mỗi sự kiện trích ra là một node (theo `docs/design/01_INITIAL_BASE_DESIGN.md`); kỳ (`period_start`, `period_end`), `basis`, track, khóa, giá trị, `evidence` và `source` là thuộc tính của node. Không có node riêng cho quý hay cho (công ty, track). Các node cùng (công ty, track) nối bằng cạnh `[TIẾP_THEO]` xếp theo `period_start`. Lọc theo công ty, track và kỳ chạy trên node; vector index tìm node bắt đầu. Chưa làm: dựng Neo4j, nạp, truy vấn.

### 4.1f ECT-QA: ingest sự kiện, các vòng tune prompt và mã lọc (2026-12-03)

Thử trên 6 transcript (EOG, SPG, ADSK × 2021-q2/q3), model Gemini 2.5 Flash-Lite qua Surplus Vercel Flex (`surplus_gemini_25_flash_lite_flex`, thinking không có), mỗi cấu hình một lần, cache `data/llm_cache/ect_trial_<ver>/`. Mã và prompt nằm ở `local/ect_trial/` (gitignored): `prompts/ingest_v0..v10.md`, `ingest_trial.py` (đến v7), `ingest_trial8.py`/`ingest_trial10.py` (schema có `kind`, `scope`, `is_current`), `postfilter.py`, `recall.py`, `verify_pass.py`.

**Lưu trữ:** GraphDB là Neo4j (người dùng chốt). Mỗi sự kiện là một node; thuộc tính gồm track, khóa, giá trị, kỳ, basis, kind, scope, evidence, source. Không có node quý hay node (công ty, track). Các node cùng (công ty, track) nối `[TIẾP_THEO]` theo `period_start`. `source` (quý của bài) chỉ để truy nguồn, không quyết định vị trí thời gian. Chưa dựng Neo4j.

**Khái niệm:** khóa (`metric`) là tên cụ thể của đại lượng (LLM đặt), nằm trong track (nhóm loại, 10 nhãn đóng); cả hai chỉ là gợi ý mềm khi truy xuất. Bộ lọc cứng chỉ gồm công ty (metadata) và cửa sổ thời gian (giao kỳ: `period_start ≤ b` và `period_end ≥ a`). `basis`: `actual` (đã xảy ra, gồm số cũ) hoặc `guidance` (dự báo); truy vấn thực tế loại `guidance`. Bỏ `historical` vì truy vấn không cần phân biệt. `is_current`: số liệu của chính quý họp; mã gán kỳ = quý header. Một câu nhiều số cho nhiều sự kiện. Sự kiện kéo dài ("since 2016") có kỳ là cả khoảng; so sánh với mốc nền ("tăng 13% so với năm ngoái") có kỳ là kỳ hiện tại, mốc nền nằm trong `claim`.

**Các vòng prompt (6 bài):**

| Bản | Thay đổi | Kết quả |
|---|---|---|
| v0–v2 | prompt đầu, ví dụ kỳ, luật khóa | v2 bịa 8, trùng nhiều |
| v3 | thêm Grounding và trường `evidence` | bịa 4 sau lọc, 188 sự kiện |
| v5 | v3 bỏ "Do not skip numbers" | bịa 5, 183 sự kiện: câu đó không phải nguyên nhân bịa |
| v6 | thêm `compared_to` do LLM điền | 11/38 sai hoặc tự đoán kỳ: bỏ; còn gây lỗi schema ở SPG q3 |
| v7 | v5 + luật nhãn năm tài chính, luật so sánh/khoảng, luật khóa, bỏ sự kiện thiếu giá trị | sửa lệch năm ADSK q3, giá trị rỗng 0, độ phủ 8/8 |
| v8 | viết lại 905 từ, thêm `kind`/`scope`, bỏ danh sách khóa | khóa đúng nghĩa hơn nhưng lệch năm ADSK quay lại, khóa phân biệt 70→99 |
| v9 | v8 + khôi phục câu năm tài chính | ADSK q3 vẫn lệch; 254 sự kiện thô |
| v10 | v9 + `basis` 2 nhãn + `is_current` | thô 205, giữ 189, sau mã 167, bịa 1, độ phủ 8/8, ADSK q3 đúng |

**Mã lọc `postfilter.py` (không gọi LLM):** loại giá trị rỗng hoặc chữ không phải lượng (15 ở v9); giá trị chữ không có trong evidence; đơn vị không khớp khóa (`*_per_share` không có `$`, "22 years" dưới khóa không phải thời lượng); ESG quét cả evidence; bỏ `guidance`/`target` khỏi khóa; ghép hậu tố khóa từ `kind` (không đổi dấu `_reduction`); `adjusted_`→`non_gaap_`; loại sự kiện `scope = industry`; loại trùng (cùng khóa, kỳ, số hoặc cùng evidence và giá trị); thống nhất track theo khóa; gán kỳ quý header cho `is_current`; sửa nhãn "fiscal 'YY" từ evidence; nếu ≥80% sự kiện `is_current` của một bài lệch cùng một năm so với header thì dịch các sự kiện tương đối không có năm trong câu trích (heuristic, chỉ ADSK q3 kích hoạt). Đã thử và bỏ: gộp khóa theo token (gộp sai 5/8), lượt LLM kiểm lại từng sự kiện (46/224 gắn cờ nhưng chỉ khoảng 6 sửa đúng, một số làm xấu thêm).

**Còn lại không sửa được bằng mã:** sai chủ thể (số của công ty con, danh mục gán cho cả công ty); khóa hoặc `kind` sai nghĩa (đọc mẫu khoảng 15–27% sự kiện, mẫu nhỏ); "past 12 months" lệch một quý; khóa phân mảnh. Ảnh hưởng truy xuất: lỗi kỳ là nặng nhất (bộ lọc cứng), lỗi khóa/track nhẹ (gợi ý mềm). Công ty lệch lịch (ADSK, DXC; 15% câu hỏi có bằng chứng ở hai công ty này) cần giao kỳ và có thể nới cửa sổ.

**Dự đoán độ phủ (suy luận, chưa đo):** câu trả lời được cần trung bình 4,4 câu bằng chứng; nếu mỗi câu tới được với xác suất 0,90–0,97 thì 65–90% câu có đủ bằng chứng. Phần xếp hạng truy xuất chưa đo.

**Hạ tầng:** Flex trả lỗi 400 ("Flex API is not supported") khi Google 503 rồi gateway thử Vertex; có lúc lỗi liên tục khoảng 10 phút rồi tự hết; chỉ chạy lại, không hạ về giá chuẩn. Một gọi trực tiếp không qua cache bị chặn: mọi lần gọi phải qua cache.

**Việc tiếp (cập nhật ở mục 4.1g; (1) đã xong):** (1) ingest EOG đủ 20 quý bằng v10 (xong, mục 4.1g); (2) cài cách cứu JSON bị cắt vào script ingest, rồi ingest 384 bài (khoảng $0,34) và kiểm riêng ADSK, DXC; (3) xây chỉ mục sự kiện, nạp Neo4j, profiler (công ty, cửa sổ quý có nới, basis, track mềm); (4) judge dựng từ phụ lục (Correct/Refusal/Incorrect, ROUGE-L, F1); (5) viết lại mục 5.

### 4.1g ECT-QA: kiểm trên EOG 20 quý, mã lọc bản cuối, prompt chốt (2026-12-03)

**Chốt:** prompt `src/tam/llm/prompts/ingest_extra_m2.md` (= v10) cộng `postfilter.py`. Bản chụp mã ở `scripts/ect_extra_m2/` (`ingest_trial10.py`, `postfilter.py`, `salvage.py`, `recall.py`; chạy gốc ở `local/ect_trial/`, đường dẫn trong bản chụp vẫn trỏ về `local/ect_trial/`). Model Gemini 2.5 Flash-Lite (Surplus Vercel Flex), thinking không có, một lần chạy, cache `data/llm_cache/ect_trial_v10/`. Biến môi trường thêm: `ECT_GLOB` (chọn bài, đọc cả `data/old` và `data/new`), `OUT_NAME` (tên file ra).

**Kết quả EOG (20 bài, 2020-q1 đến 2024-q4):** 844 sự kiện thô (có cứu bài q3 2020), 690 sau lọc. Độ phủ evidence chuẩn: 14/15 câu (theo số cũng 14/15); 10/11 câu hỏi có đủ mọi evidence. Câu sót duy nhất là nhận định chung không có số (EOG 2022-q2). Mẫu nhỏ nên chỉ nói được là tốt, chưa kết luận chắc.

**Quý mất trắng và cách cứu:** `EOG-2020-q3` không trả JSON hợp lệ ở cả 6 lần thử: model lặp lại sự kiện đến hết 16.000 token (`finish_reason: length`, 89 claim chỉ 28 khác nhau). Không phải lỗi Flex. Cứu bằng `salvage.py`: lấy các sự kiện JSON hoàn chỉnh từ raw log, chạy lại grounding và bỏ trùng: 88 hoàn chỉnh, 30 giữ, phủ khoảng 90% bài. **Chưa cài vào script ingest**; cần làm trước khi chạy 384 bài.

**Lỗi do heuristic dịch khối năm tài chính:** kiểm EOG thấy heuristic này dịch nhầm 40 sự kiện (số liệu 2022 của bài 2022-q4 bị đẩy về 2021, kế hoạch 2023 kéo về 2022). Nguyên nhân là nó chạy trên công ty lịch thường. Sửa: chỉ chạy khi file có ≥3 sự kiện nhắc "fiscal" (ADSK, DXC). Sau sửa, số sự kiện có kỳ không chứa năm nêu trong evidence/claim giảm từ 34 xuống 15 (phần còn lại là mốc "since 2020" hợp lệ). Luật "evidence nêu rõ một năm thì lấy năm đó" đã cài (`year_from_evidence`) nhưng sau sửa gần như không kích hoạt (1 lần).

**Mã thêm ở vòng này:** bảng bí danh khóa (`cash_return*`, `dividend*`, `production*`, `capital_expenditure*`; 80 khóa chuẩn hóa, khóa phân biệt 279 → 260); `dividend_per_share` mang giá trị triệu/tỷ đổi thành `dividends` (7); nới khoảng giá trị (`between $12 billion and $22 billion`, 8); khóa `_growth` mà claim chỉ nói giảm đổi thành `_reduction` (16). Đã thử và bỏ: đổi `guidance` thành `actual` khi evidence không có từ dự báo (khoảng nửa là sai vì evidence là mệnh đề cắt ngắn, vd "limit well cost inflation in '23 to just 10%").

**Lỗi còn lại (đọc tay 30 sự kiện ngẫu nhiên, 690 sự kiện sau lọc):** không thấy lỗi sai số, sai công ty hay sai năm; khoảng 8/30 sai nhẹ nhãn phụ (`kind` thay đổi ghi `level`, khóa lệch nghĩa, kỳ ước lượng, `guidance` dùng rộng). Đo trên cả bộ: 12 sự kiện khóa `_growth` mà claim nói giảm (claim lẫn hai chiều), 25 sự kiện `kind=level` nhưng là thay đổi, 73 sự kiện `guidance` không có từ dự báo (khoảng nửa đúng). Chưa kiểm: DXC và công ty lệch lịch; độ chính xác ngoài mẫu 30; xếp hạng truy xuất.

**Về tính hợp lệ:** mã chỉ đọc transcript và đầu ra LLM, không đọc câu hỏi hay đáp án; TG-RAG cũng dùng mã ngoài LLM (hash, gộp theo khóa). Rủi ro rò rỉ gián tiếp: `evidence_list` dùng để đo độ phủ trên 6 bài đầu và EOG, và bảng bí danh khóa viết sau khi xem EOG, nên các bài này là tập dev; kết quả cuối phải báo cả toàn bộ 1.005 câu lẫn nhóm câu không có evidence trong bài dev, và không tune thêm sau khi thấy điểm.

**Truy vấn giúp được gì (thiết kế, chưa đo):** LLM trả lời đọc `evidence` nguyên văn nên khóa/kind sai ít ảnh hưởng đáp án; khóa và track chỉ là gợi ý mềm. Không cứu được: sự kiện không được trích, quý mất trắng (cần đường lui sang chunk gốc theo mẫu Boomerang), khối năm tài chính lệch về hai phía. Việc cần dựng: nới cửa sổ cho công ty lệch lịch và đường lui sang chunk.

### 4.1h ECT-QA: chạy Bảng III, vòng lặp của model, tách khối, đọc tay (2026-12-03)

**Bộ chạy:** `scripts/ect_extra_m2/ingest_ect.py` (Bảng III: 384 bài `data/old`; Bảng IV thêm 96 bài `data/new` bằng `--split new`). 20 luồng, mỗi bài một lần gọi, cache `data/llm_cache/ect_trial_v10/` (dùng lại cache lần thử), `query_id` riêng `c-<tên bài>`, số liệu `output/<ts>/llm_calls.jsonl`, `llm_raw.jsonl`, `run_meta.json`; kết quả từng bài ghi ngay vào `local/ect_ingest/<tag>/files/` nên chạy lại là tiếp tục. Đã chạy 98/384 bài (97 ok, 1 hỏng) rồi người dùng tạm dừng (`output/20261203_170144`, 209 lệnh gọi). Chi phí đo được khoảng $0,0026/bài (đầu ra 5.700–15.500 token mỗi bài; ước ban đầu $0,0009 là sai vì dựa trên EOG); còn lại khoảng $1. Flex trả 400 "not supported" thường xuyên (có lúc cả một công ty), script chờ 30, 60, 90 giây rồi gọi lại, không hạ giá chuẩn. 

**Vòng lặp (`finish_reason: length`):** trong 91 bài đã gọi, 7 bài (7,7%) có ít nhất một phản hồi bị cắt ở 16.000 token, 3 bài (3,3%) hỏng cả ba lần thử. Gọi lại ở nhiệt độ 0 cho kết quả giống hệt từng ký tự nên thử lại vô ích. Ví dụ: một chunk ADSK sinh 118 sự kiện mà chỉ 3 claim khác nhau (một câu lặp 116 lần), vòng lặp bắt đầu ở 4% chunk. Có hai loại: lặp thật, và bài có hơn khoảng 110 sự kiện (Skechers Q2: 101 claim đều khác nhau mà vẫn chạm trần). `frequency_penalty = 0,1` được đặt đúng (`_default_params`) nhưng cho đầu ra giống hệt từng ký tự: cổng Surplus/Vercel bỏ qua hoặc model bỏ qua. Lọc phần lặp (cứu JSON) giữ được các sự kiện trước chỗ lặp nhưng mất phần sau chỗ lặp.

**Cấu trúc transcript và tách theo khối:** mỗi bài có trung vị 3 người nói (tối đa 6) và 5 khối phát biểu (Operator và từng lượt; ranh giới là dòng "Tên / -- / Chức danh"); trung vị 672 token mỗi khối, tối đa 1.840. Các khối ít phụ thuộc nhau (0 sự kiện nào mở đầu khối bằng đại từ cần khối trước; 0,6% có tham chiếu rõ). Mật độ sự kiện: khối dưới 300 token gần như rỗng (54% số khối, 1,1% sự kiện); từ 600 token trở lên gần như luôn có sự kiện. Chọn **ngưỡng 600 token**: cộng dồn khối liền nhau đến khi đủ 600, khối đã đủ đứng riêng, đuôi chưa đủ nhập vào đơn vị trước (`merge_small` trong `ect_split.py`); trung bình 2,8 lệnh gọi/bài, 1.064 lệnh cho 384 bài. Mỗi chunk giữ tiêu đề công ty/quý và thêm dòng "Part i of n of the prepared remarks of this call".

**So nguyên bài và tách 600 trên 6 bài cũ (cùng prompt v10 và `postfilter`):** phủ 8/8 cả hai; sự kiện sau lọc 166 → 180; bộ số của `value`: 138 chung, 3 chỉ nguyên bài, 9 chỉ tách 600; 18 lệnh gọi so với 6; 1 chunk (ADSK q2, phần 4/5) lặp hết token. Ghép 141 cặp: 75% giống hệt mọi trường; trong 22 cặp khác ở kỳ, `basis`, `kind`, `is_current`, mình đọc thấy tách 600 đúng hơn ở khoảng 11, nguyên bài đúng hơn ở khoảng 8: chất lượng xấp xỉ nhau, sai ở chỗ khác nhau (nhiễu của model). Điểm yếu của tách khối: cổ tức "announced" bị gắn `guidance` (4 cặp) và một kỳ sai ở ADSK q2 ("past year").

**Mình tự đọc hai bài và lập danh sách sự việc có số (không tính ESG):** EOG 2021-q3 có 23 sự việc: nguyên bài lấy 15 (4/18 sự kiện sai nghĩa, ví dụ cổ tức ghi `earnings_per_share`), tách 600 lấy 18 (2/23 sai nghĩa). ADSK 2021-q2 có 21 sự việc: nguyên bài 14, tách 600 17 (1 kỳ sai). Cả hai cùng sót các số thứ hai, thứ ba trong một câu (82%, 72%, 10% trong cùng đoạn cổ tức), hạn mức 30%/60%, "$39 oil", "maintenance 5% of revenue" và ">40% converted"; đó là giới hạn của model nhỏ và luật prompt, không thấy hướng mã rẻ.

**Mã sửa thêm trong `postfilter.py`:** giá trị "N years" đổi tên khóa thành `<khóa>_years` thay vì bỏ (22 năm trả cổ tức nay giữ được; giá trị chứa "average" vẫn bỏ); `guidance` đổi thành `actual` khi câu gốc có announced/declared/approved/paid/completed/signed/closed mà không có từ dự báo (will, expect, plan, goal, target, guidance, commit, minimum of, by the end of…); 4–6 sự kiện đổi nhãn, tất cả là cổ tức đã tuyên bố hoặc việc đã xong. Độ phủ không đổi (6 bài 8/8; EOG 14/15). Một luật "đổi guidance sang actual khi thiếu từ dự báo" đã thử và bỏ (khoảng nửa sai vì evidence là mệnh đề cắt ngắn).

**Quyết định (người dùng chốt):** nguyên bài làm đường chính; bài bị lặp hoặc `length` thì cứu phần JSON hoàn chỉnh và chạy lại bằng tách 600 token; prompt giữ nguyên v10 (không tune thêm), chỉ thêm dòng "Part i of n" cho chunk. **Chưa làm:** cài vào `ingest_ect.py` (không thử lại khi `length`; cứu JSON ngay trong lần chạy; chạy lại bài lỗi bằng `ect_split.merge_small`), rồi chạy tiếp 384 bài và đo độ phủ trên toàn bộ câu hỏi.

### 4.1i ECT-QA: quy trình ingest chốt và kết quả Bảng III (2026-12-03)

**Quy trình** (`scripts/ect_extra_m2/ingest_ect.py`; prompt `ingest_extra_m2` v10 không đổi; model Gemini 2.5 Flash-Lite qua Vercel Flex):
1. **Nguyên bài.** Mỗi transcript là một lần gọi (tiêu đề công ty/quý + toàn bộ lời phát biểu), `max_tokens` 16.000, nhiệt độ 0. Qua cache; lỗi hạ tầng (Flex 400/503) thì chờ 30, 60, 90... giây rồi gọi lại, không hạ về giá chuẩn.
2. **Đọc phản hồi (`Out` khoan dung).** Phản hồi hợp lệ thì dùng. Sự kiện nào sai định dạng (vd `period_end` trống, `2021-H2`) chỉ bị bỏ riêng sự kiện đó, các sự kiện còn lại giữ nguyên. Bài đọc được theo cách này có `status=ok` (không có sự kiện sai) hoặc `ok_lenient` (đã bỏ ít nhất một sự kiện sai, hoặc bài từng bị bác trước khi `Out` được sửa).
3. **Tách khi nguyên bài không đọc được.** JSON bị cắt (model lặp một sự kiện đến hết 16.000 token, `finish_reason=length`) hoặc hỏng cú pháp thì KHÔNG gọi lại bài nguyên (nhiệt độ 0 cho kết quả y hệt). Chạy lại bằng `merge_small(600)`: tách theo khối phát biểu ("Tên / -- / Chức danh / lời nói"), cộng dồn các khối liền nhau cho đến khi đủ 600 token mới thành một phần, phần đuôi chưa đủ nhập vào phần trước, khối quá dài (>8.000 ký tự) cắt theo đoạn. Mỗi phần một lần gọi, cùng prompt, tin nhắn người dùng thêm dòng "Part i of n of the prepared remarks of this call". Gộp sự kiện các phần rồi bỏ trùng. Status `split`. Cache riêng `data/llm_cache/ect_split_v10/`.
4. **Phần tách vẫn hỏng.** Nếu một phần vẫn không đọc được (lặp đến `length` ngay cả khi chỉ ~880 token, hoặc lỗi cú pháp): lấy các đối tượng sự kiện hoàn chỉnh trong phản hồi thô của phần đó, bỏ trùng (`salvage_text`). Không gọi lại, không có nhánh cắt nhỏ hơn. **Tự động trong `ingest_ect.py`** (hàm `rescue`, đọc phản hồi thô theo `query_id` của chính lệnh gọi; JSON đọc với `strict=False` để chấp nhận ký tự điều khiển trong chuỗi); phần được cứu ghi vào `chunks_rescued`. Status giữ `split`; nếu phần hỏng hoàn toàn không cứu được sự kiện nào thì `split_partial`. Thử trên `EPAM_US-2023-q4` (4 lệnh gọi, $0,004): `split`, `chunks_rescued=[2]`, phần 3 có đủ 7 sự kiện.
5. Hậu xử lý chung: `ect_schema.post` (grounding, ESG, bỏ trùng), `postfilter.run`.

**Giải nghĩa status.** `ok`: nguyên bài, không sự kiện sai. `ok_lenient`: nguyên bài, bỏ riêng sự kiện sai định dạng. `split`: nguyên bài hỏng nên chia ≥600 token, mọi phần đọc được (kể cả phần phải cứu sự kiện). `split_partial`: có phần mất hẳn (hiện 0 bài). `failed`: không lấy được gì (hiện 0 bài). `rebuild_from_raw.py` dựng lại kết quả từ `llm_raw.jsonl` mà không gọi LLM; đã dùng để sửa 48 bài của Bảng III chạy trước khi `Out` khoan dung và cứu tự động được cài (các lần chạy sau không cần nữa).

**Sửa nhầm đã xảy ra (ghi lại để khỏi lặp).** Lần chạy đầu coi mọi JSON không hợp lệ là lý do tách, nên 48 bài (12,5%) bị tách, trong đó 14 bài chỉ vì MỘT sự kiện sai định dạng (nguyên bài thực ra đọc được). Chỉ có 32 lần `length` trong 478 lần gọi. Cứu sự kiện từ nguyên bài bị cắt cũng đã thử và bỏ: `PRU-2023-q4` còn 1 sự kiện, `CINF-2020-q2` còn 12 (so với 45 và 54 khi tách), nên nguyên bài hỏng thì tách, chỉ phần tách mới được cứu.

**Kết quả Bảng III** (`local/ect_ingest/t3_old/`): 384/384 bài, 336 `ok`, 14 `ok_lenient`, 34 `split`, 0 `failed`, 0 `split_partial`. 21.645 sự kiện thô, 19.431 sau lọc, mọi phản hồi qua Flex, chạy 556 giây, cost khoảng $0,78 cho 287 bài mới. EOG 20 quý (`eog20`): 702 sự kiện.
- Hai bài có phần được cứu sự kiện: `ADSK_US-2021-q4` phần 5/6 (lặp 114 lần một sự kiện, cứu 3 sự kiện khác nhau; mô tả sản phẩm, không câu có số nào bị sót ngoài một câu về Jacobs) và `EPAM_US-2023-q4` phần 3/7 (lỗi cú pháp, ký tự điều khiển trong chuỗi, `finish=stop`; `strict=False` cứu đủ 7 sự kiện, bài còn 131 sự kiện). Số cuối của Bảng III sau khi dựng lại: 21.645 sự kiện thô, 19.431 sau lọc.
- Bài ít sự kiện (`YUMC_US-2022-q1` 5, `ADSK_US-2021-q1` 14, `ADSK_US-2021-q2` 15, `VICI-2023-q2` 17): đã đối chiếu các câu có số, gần như phủ hết (còn sót vài câu: "40% maintenance customers converted", VICI "$37 tỷ CMBS", "190 triệu cổ phiếu"), nên ít sự kiện vì bài ít số liệu, không phải lỗi ingest.

**Bảng IV, 96 bài mới (`--split new`, `local/ect_ingest/t4_new/`):** 90 `ok`, 6 `split`, 0 `failed`, 0 `split_partial`, không phần nào phải cứu; 5.466 sự kiện thô, 4.800 sau lọc; mọi phản hồi qua Flex (123 lệnh, 0 lỗi 400); 261 giây, $0,22. Tỷ lệ tách 6% (Bảng III khoảng 9%: 34/384).

**Tách hay nguyên bài (14 bài đọc được cả hai cách).** Tách cho 871 sự kiện sau lọc so với 662 của nguyên bài (+32%), nhưng chỉ khoảng 48 sự kiện có con số mới (3–4 mỗi bài). Đọc tay 45 sự kiện chỉ có ở bản tách: khoảng 18% lỗi (câu trích quá ngắn thiếu chủ thể, nhãn khóa lệch), cao hơn nguyên bài (lỗi nghiêm trọng ước 2–3% trên mẫu 60, sai nhẹ khoảng 10%). Quyết định: nguyên bài là đường chính; chỉ tách khi không đọc được. Chưa đo lợi ích độ phủ của tách trên câu hỏi thật.

**Giới hạn.** Tune trên 24/480 bài (6 bài tune prompt + EOG 20 quý), hầu hết là EOG. Con số lỗi dựa trên đọc tay mẫu nhỏ. Mọi số liệu chất lượng sự kiện cần đo lại bằng 1.005 câu hỏi.

### 4.1j ECT-QA: chỉ mục đã dựng và quyết định truy xuất (2026-12-03)

**Đã dựng cho Bảng III** (`scripts/ect_extra_m2/build_index.py`, chỉ `t3_old`; Bảng IV chưa nạp): 19.430 sự kiện (1 sự kiện thiếu kỳ bị bỏ), 24 công ty.
- **Embedding:** `openai/text-embedding-3-small` (1536 chiều, như TG-RAG) qua Surplus (đường Vercel, key riêng `SURPLUS_EMBED_API_KEY`), profile `embedding.profiles.dense.openai_small_surplus`, khối chọn `retrieval_extra_m2`. Provider `openai_api` (không có hậu tố extra). Cache theo (model, chuỗi) ở `data/llm_cache/embed_openai_api/`. Nhúng 19.430 chuỗi mất 135 giây (8 yêu cầu song song, 256 chuỗi mỗi yêu cầu). Không có Flex hay Batch cho embedding (trang Surplus chỉ liệt kê "Embeddings"; chưa kiểm bằng lần gọi riêng).
- **Chuỗi nhúng:** `Công ty (mã) | start → end | track | claim` (một mốc nếu start = end).
- **Qdrant** (collection `ect_events_extra_m2`, cosine): payload chỉ gồm trường để lọc: company, sector, track, basis, period_start/end, start_idx/end_idx (= năm×4 + quý−1), year (năm transcript nguồn, để tách Bảng III/IV khi nạp cả hai), event_id. Thuộc tính đủ (claim, evidence, value, metric, kind, scope) ở Neo4j.
- **Neo4j** (container `tam-neo4j`, image của compose `neo4j:5.26.31-community-ubi10`, dữ liệu `data/neo4j_compose/`; container cũ đổi tên `tam-neo4j-old`, dữ liệu `data/neo4j/`, chưa xóa): 19.430 node `:Event`, 19.194 cạnh `[:TIẾP_THEO]` trong 236 nhóm (công ty, track), 7 node cô lập. Community chỉ có một cơ sở dữ liệu nên hai bảng dùng chung, tách bằng `year` của nguồn (96 bài mới đều thuộc 2024; chưa kiểm cho cả 24 công ty).

**Quyết định truy xuất (người dùng chốt hôm nay):**
- Nhóm tune profiler (đã sửa 2026-12-03): **50 câu** bốc từ 91 câu nhắc EOG, SPG hoặc Autodesk, gồm 10 câu không trả lời được (4 kỳ ngoài kho, 6 `nonfact`) và 40 câu trả lời được chia theo loại câu hỏi (seed 7, danh sách `local/profiler/tune50_idx.json`); đo trên 606 câu còn lại.
- Cửa sổ quý và track do LLM (GPT-4o-mini); track mềm (nhiều nhãn); công ty khớp bằng mã từ tên trong kho.
- **Bỏ lọc `basis`:** 43/496 câu có bằng chứng hỏi thẳng về guidance, mục tiêu hay dự báo (khoảng 9%), nên lọc cứng sẽ làm mất chúng; `basis` chỉ còn là thuộc tính, không lọc và chưa dùng để cộng điểm.
- Từ chối (đã sửa 2026-12-03, xem 4.1k): **không còn từ chối sớm bằng mã**; mọi câu đi hết đến bước LLM trả lời, từ chối chỉ do LLM trả lời khi thấy bằng chứng không đủ.

**Số liệu bộ câu hỏi Bảng III (656 câu):** 496 có bằng chứng, 160 không (147 `out-of-scope`, 13 `nonfact`). Trong 496 câu, 482 chứa đúng tên đầy đủ của công ty trong kho, 14 dùng tên ngắn (Prudential 12, Skechers 1, Western Digital 1). Trong 160 câu không có bằng chứng, 89 nhắc công ty không có trong kho và 71 nhắc công ty trong kho nhưng kỳ ngoài phạm vi (2018, 2019...). Bằng chứng gold: 409 câu một công ty, 35 câu ba, 32 câu bốn, 20 câu năm.

**Chưa quyết:** quy tắc khớp tên bỏ hậu tố/phần đầu tên; đường dự phòng embedding khi tên không khớp (cần thí nghiệm: top K có chọn đúng công ty không, ngưỡng cosine tách 89 câu ngoài kho); có reranker không (đề xuất: không ở lần so chính); K (khoảng 100) và ngân sách token (8.000–12.000); mở rộng cửa sổ một quý cho công ty năm tài chính lệch; prompt trả lời tự tune (không dùng của TG-RAG).

### 4.1k ECT-QA: khớp công ty, profiler và truy xuất (2026-12-03)

**Khớp tên công ty bằng mã** (`scripts/ect_extra_m2/company_match.py`, không LLM): chuẩn hoá chữ thường, bỏ dấu câu; bí danh = tên đầy đủ, tên bỏ hậu tố pháp lý (Inc, Corp, Company, Group...), từ đầu đặc trưng (≥5 ký tự, duy nhất trong 24 công ty, trừ từ chung `enterprise`/`western`/`realty`); khớp nguyên từ, bí danh dài nhất trước; không dùng mã chứng khoán. Kết quả: 496/496 câu có bằng chứng ra đúng tập công ty (lần đầu sai 3 câu vì "enterprise SSD" khớp Enterprise Products); trong 160 câu không bằng chứng, 75 khớp một công ty trong kho (71 theo tên đầy đủ + 4 "Prudential" kỳ 2018-2019), 85 không khớp.

**Profiler** (`src/tam/llm/prompts/profiler_extra_m2.md`, `scripts/ect_extra_m2/profile_tune.py`, `profile_track_check.py`; GPT-4o-mini qua `surplus_gpt_4o_mini`, cache `data/llm_cache/profiler_extra_m2`): đầu vào chỉ là câu hỏi; trả JSON `{period_start, period_end, tracks}` (quý `YYYY-Qn`, "before X" thì start null, track 0-3 từ 10 nhãn đóng). Lần chạy đầu bị 404 `minimum_discount_not_met` (mức giảm giá tối thiểu 85% của tài khoản Surplus, nhà bán tốt nhất 82,454%); người dùng hạ mức rồi chạy lại.
- Bản v0 (đã lưu `archive/profiler_extra_m2_v0.md`): 37/40 cửa sổ khớp đúng quý đầu-cuối của bằng chứng, 1 câu sai (357: "each quarter in 2021" trả null-null vì luật "each quarter không kỳ thì null"), track 29/40 (5 câu trả `[]` với deferred revenue / retention).
- Bản hiện tại: sửa ba chỗ (luật "có năm thì không null", lưỡng lự thì liệt kê cả hai track, mô tả deferred revenue/RPO → `balance_sheet`, billings → `revenue`, net revenue retention → `operations_kpi`) và thêm luật "kỳ mơ hồ thì chọn cách đọc rộng hơn": cửa sổ khớp đúng 38/40, track 34/40 (6 lệch: 5 do phép đo, vì một câu bằng chứng nói cả earnings và FCF; 1 là câu "What records..." quá chung). 4/4 câu kỳ ngoài kho (2018, 2019) được giữ nguyên kỳ; 6 câu `nonfact` có kỳ trong kho nên cửa sổ không chặn được, phải do LLM trả lời.
- Phép ghép bằng chứng vàng với sự kiện: lần đầu 42 bằng chứng không ghép được là do độ trùng tính theo câu vàng (dài hơn); tính theo câu ngắn hơn còn 5 bằng chứng (EOG-2022-q2 production guidance, ADSK-2021-q4 retention, DXC-2022-q2 câu định tính, ...) là chỗ ingest hụt thật.

**Truy xuất** (`scripts/ect_extra_m2/retrieve.py`): mọi câu đi hết đến LLM trả lời, không từ chối sớm bằng mã.
- Công ty: khớp được thì lọc cứng theo tập công ty; không khớp thì không lọc công ty.
- Thời gian: lọc cứng theo quý chồng lên cửa sổ; rỗng thì nới ±1 quý, rồi bỏ lọc thời gian.
- Vector: cosine câu hỏi với chuỗi nhúng của sự kiện (text-embedding-3-small). Track chỉ là thưởng cộng điểm nhỏ (không lọc); danh sách = top K có thưởng ∪ top K thuần cosine (che lỗi track của profiler và của nhãn ingest).
- Không có reranker mô hình ở lần so chính.
- Neo4j: lấy đủ trường từ `event_id`; từ các hạt giống (top S theo điểm) đi theo `[TIẾP_THEO]` trong cùng (công ty, track), giữ các sự kiện cùng `metric` có kỳ nằm trong cửa sổ, để phủ đủ các quý của câu "mỗi quý" (chỉ trong cửa sổ gốc của câu hỏi, kẹp theo khoảng quý của kho; cửa sổ ngoài kho thì không mở rộng); sự kiện mở rộng được chấm cosine bằng một truy vấn Qdrant theo `event_id`.
- Cắt theo ngân sách token (mặc định 12.000, bằng TG-RAG, vốn nhét khoảng 10 chunk gốc cho tới đủ 12.000 token), ưu tiên điểm cao; sắp theo công ty rồi kỳ; kèm cho LLM trả lời: công ty khớp (hoặc không), kỳ hỏi, khoảng quý của kho, cờ nới lỏng đã dùng.
- Đo: recall của sự kiện vàng (ghép bằng chứng vàng với `event_id`) trước và sau mở rộng, bật/tắt thưởng track, bật/tắt hợp hai danh sách, bật/tắt mở rộng; số sự kiện cuối.

**Chốt cấu hình truy xuất (2026-12-03, sau khi đo):** hai cấu hình **K = 5** và **K = 20** sự kiện mỗi công ty khớp được (pool vector), lọc cứng công ty + cửa sổ gốc, thưởng track 0,03 (không lọc), không hợp danh sách thuần cosine, **graph mở rộng theo `metric`** (cùng công ty, trong cửa sổ gốc, đi vô hướng theo `[TIẾP_THEO]`), điền thêm ứng viên vector xếp kế (tổng 3K mỗi công ty; K = 5 thì mỗi công ty có 15 ứng viên và cả 15 vào danh sách vì chưa chạm ngân sách), cắt ở 12.000 token (bằng TG-RAG, nhưng đơn vị là sự kiện, không phải chunk), mỗi (công ty, quý) giữ ít nhất 2 sự kiện. Chưa có BM25 và reranker.
- **Recall của sự kiện vàng** (nhóm 91 câu, 81 câu có bằng chứng, 336 sự kiện vàng; sự kiện vàng ghép bằng chứng với `event_id` theo độ trùng token tính trên câu ngắn hơn ≥ 0,6): K = 5: top K 0,783, sau graph 0,833, sau điền 0,911, danh sách cuối 0,911 (53 sự kiện, 4.026 token, 0/91 câu vượt 12.000); K = 15: 0,943; K = 20: 0,926 → 0,935 → 0,958, cuối 0,955 (126 sự kiện, 9.563 token, 60/91 câu vượt ngân sách, cắt giữ khoảng 157). Graph theo track: recall sau graph 0,917 / cuối 0,926 (K = 5) nhưng 81 sự kiện, 10/91 câu vượt.
- Trước khi sửa (top 20 chung thay vì mỗi công ty): recall 0,569; câu nhiều công ty bị một công ty chiếm hết top. Sau khi tách theo công ty: 0,970 trên 50 câu tune.
- Sự kiện vàng còn thiếu hầu hết do phép đo (câu bằng chứng nói cả earnings và FCF bị ghép sang sự kiện `earnings`), câu quá chung (66), và ingest hụt (147 production guidance, 21 và 123 deferred revenue 2022-Q3); không thấy ca nào do thiếu từ khoá nên chưa cần BM25.
- **Prompt trả lời** (`answer_extra_m2.md` = a3; ba prompt `profiler/answer/judge_extra_m2`, chi tiết ở `docs/decisions/03_PROMPT_CHANGELOG.md`): trên 91 câu K = 5: 57 correct / 23 incorrect / 1 từ chối nhầm trên 81 câu trả lời được, refuse đúng 7/10; K = 20: 54 / 25 / 2, 7/10. Graph theo track kém hơn (K = 5: 54 / 25 / 2, 8/10), vì kéo thêm sự kiện cùng track khác metric (`free_cash_flow` lẫn `operating_cash_flow` v.v.) làm model lẫn chỉ số.
- Lỗi còn lại của a3: gold đáng ngờ (57, 134, 464: DXC $550 triệu là gold dù Baidu RMB 6,6 tỷ lớn hơn; 41 và 78: 88% so với 88,5%), so sánh sai đơn vị (383, 530, 541), refuse nonfact còn 3/10 sai (221, 311, 613), câu mơ hồ (66, 560).
- **Hạn chế khi báo cáo:** 91 câu đều thuộc nhóm công ty đã dùng để tune ingest, profiler và prompt nên số liệu lạc quan; judge là GPT-4o-mini với prompt của mình, chưa kiểm bằng người; chưa so được 1:1 với 0,599 của TG-RAG; bảng chính sẽ gồm M2 K = 5, M2 K = 20 và số trong paper.
- **Việc kế:** đã chạy 656 câu cho K = 5 và K = 20 (kết quả ở mục 4.1l); còn Bảng IV, kiểm judge bằng người, cải thiện câu nhiều dữ kiện.
### 4.1l ECT-QA Bảng III: kết quả M2 đầy đủ (656 câu, 2026-12-03)

Chạy bằng `scripts/ect_extra_m2/answer_run.py` (`--stage profile`, rồi `--stage answer --k 5` và `--k 20`); kết quả ở `local/ect_run/t3_old/` (`profiles.jsonl`, `k5.jsonl`, `k20.jsonl` một câu một dòng; `summary_profile.json`, `summary_k5.json`, `summary_k20.json`). 656 câu, 0 lỗi, 16 luồng. Cấu hình: profiler `profiler_extra_m2`, khớp công ty bằng mã, K sự kiện mỗi công ty (K = 5 và K = 20, 3K ứng viên), graph theo `metric`, thưởng track 0,03, cắt 12.000 token, prompt trả lời `answer_extra_m2` (a3), judge `judge_extra_m2`; GPT-4o-mini qua Surplus, embedding text-embedding-3-small.

**Độ chính xác** (nhãn của judge; "Correct" và "Refusal" tính trên cả 656 câu, câu không trả lời được mà từ chối đúng được tách riêng):

| | K = 5 | K = 20 |
|---|---|---|
| **Correct / Refusal / Incorrect (cả 656; từ chối đúng câu `unanswerable` tính là Correct)** | **413 (0,630) / 27 (0,041) / 216 (0,329)** | **413 (0,630) / 19 (0,029) / 224 (0,341)** |
| Số câu trả lời được đúng (259 và 265), cộng từ chối đúng 154 và 148 = 413 | 0,395 + 0,235 | 0,404 + 0,226 |
| 496 câu trả lời được: Correct / Refusal / Incorrect | 52,2% / 5,4% / 42,3% | 53,4% / 3,8% / 42,7% |
| ROUGE-L, F1 (496 câu trả lời được; cách tách token của mình, **không theo paper**, xem số theo paper ở dưới) | 0,295, 0,334 | 0,308, 0,347 |
| 160 câu không trả lời được: từ chối đúng | 154 (96,3%) | 148 (92,5%) |

**Chấm lại bằng judge kiểu paper (j2, 2026-12-03; số chính để so với TG-RAG):** paper chấm từng yếu tố trong câu trả lời (Correct, Refusal, Incorrect là tỉ lệ yếu tố, tổng bằng 1 mỗi câu, rồi trung bình). `judge_extra_m2.md` (j2) làm vậy: judge liệt kê yếu tố của câu trả lời và trả số đếm `n_correct`, `n_incorrect`, `n_correct_refusal`, `n_wrong_refusal`, `n_missing`; Correct = (correct + từ chối đúng) / tổng, Refusal = từ chối nhầm câu có đáp án / tổng, Incorrect = sai / tổng. Mã `scripts/ect_extra_m2/rejudge.py` chấm lại các đáp án đã có (không chạy lại truy xuất hay trả lời), cache `data/llm_cache/judge_extra_m2_elem`; luật hậu xử lý theo định nghĩa: gold `unanswerable` thì mọi lần từ chối là từ chối đúng, gold có đáp án thì mọi lần từ chối là từ chối nhầm (judge từng gán nhầm 30% câu không trả lời được là "wrong_refusal"). Kết quả `summary_k5_j2.json`, `summary_k20_j2.json`:

| Hệ (656 câu) | Correct | Refusal | Incorrect | ROUGE-L | F1 |
|---|---|---|---|---|---|
| TG-RAG (paper) | 0,599 | 0,191 | 0,210 | 0,493 | 0,490 |
| **M2 K = 5** | **0,772** | 0,074 | 0,154 | 0,240* | 0,174* |
| **M2 K = 20** | **0,792** | 0,050 | 0,158 | 0,250* | 0,186* |

Chia nhỏ (K = 5 / K = 20): 496 câu trả lời được: Correct 0,715 / 0,753, Refusal 0,098 / 0,066, Incorrect 0,188 / 0,181; 160 câu không trả lời được: từ chối đúng 0,950 / 0,913; nhóm chưa tune (565 câu): Correct 0,764 / 0,789. Tỉ lệ câu đúng **trọn vẹn** (mọi yếu tố đúng, không sai, không từ chối nhầm, không bỏ ý của đáp án vàng): 0,619 / 0,619 trên 656 câu (0,512 / 0,524 trên 496 câu trả lời được). **Cảnh báo:** theo cách đếm của paper chỉ yếu tố có trong câu trả lời được tính, nên câu bỏ sót ý không bị phạt (trung bình 0,51 / 0,39 ý của đáp án vàng bị bỏ mỗi câu); số "đủ ý" ở trên là mức chặt hơn. Paper có thể có cách phạt phần bỏ sót mà phụ lục tóm tắt không nói, và prompt của mình dựng lại từ mô tả (cấu trúc, khóa JSON, luật "exact matching unless obviously equivalent"), không phải bản nguyên văn. Chưa kiểm judge bằng người. \* ROUGE-L, F1 tính theo cách của paper (suy ngược từ Bảng XII của paper và kiểm lại: ROUGE-L = LCS kiểu thư viện rouge của Google, chữ thường, ký tự không phải chữ-số thành khoảng trắng, ra 0,583 và 0,720 đúng như paper; F1 = trùng token tách theo khoảng trắng, chữ thường, không bỏ dấu câu, ra 0,500 và 0,632 đúng như paper), trên cả 656 câu với chữ nguyên văn của câu trả lời so với đáp án vàng (câu từ chối thì so chữ từ chối với "unanswerable", gần như 0). Chỉ tính 496 câu trả lời được: ROUGE-L 0,318 / F1 0,230 (K = 5), 0,331 / 0,246 (K = 20). **Hai cột này của M2 thấp hơn paper nhiều** (TG-RAG 0,493 / 0,490, thậm chí NaiveRAG 0,375 / 0,366): câu trả lời của mình dài và có chữ thừa ("Realty Income Corporation's occupancy rate in 2021-Q1 was 98%...") trong khi đáp án vàng ngắn ("98%, 88%, and 90.8%."); đây là phong cách trả lời chứ không phải độ đúng, sửa được bằng prompt trả lời (trả lời ngắn dạng "mục: giá trị") nhưng phải chạy lại phần trả lời. Số 0,458 / 0,487 báo trước đó dùng cách tách token của mình và coi từ chối đúng bằng 1, không theo paper nên bỏ.

**Đọc kỹ paper TG-RAG: các cột nghĩa là gì (đọc lại toàn bộ HTML arXiv 2510.13590, 2026-12-03):**
- Mục V-C: Correct = yếu tố là khẳng định đúng, có bằng chứng và đúng phạm vi thời gian; Refusal = yếu tố mà model nói rõ không trả lời được vì thiếu bằng chứng; Incorrect = sai, không có bằng chứng hoặc bịa. **Ba số cộng bằng 1 cho mỗi câu**, rồi lấy trung bình. Cột Correct có mũi tên ↑, Incorrect ↓, **Refusal không có mũi tên** (trung tính); bài viết "we expect the model to appropriately refuse answering rather than providing incorrect information" (từ chối đúng chỗ tốt hơn bịa).
- **Prompt judge duy nhất được in** ("Local Query Prediction Evaluation Prompt", sau phần tài liệu tham khảo) có ô đáp án vàng ghi sẵn "(unanswerable)", chỉ có hai nhãn cho mỗi yếu tố của câu trả lời, **"Correctly Refusal"** và **"Incorrect"**, đầu ra JSON `{"correctly refusal": int, "incorrect": int}`, kèm hai luật: "Use exact matching unless it's obvious the meaning is equivalent", "Only consider content explicitly present in the prediction. Do not infer missing values". Nghĩa là đây là prompt cho **câu không trả lời được**; prompt cho câu có đáp án (cho ra nhãn Correct) **không được in**. Prompt không có trường bằng chứng, dù V-C nói judge so "with reference to the provided evidence".
- **Câu không trả lời được nằm đâu trong Bảng III:** Bảng II tính 261 câu `Unanswerable` trong tổng 1.005 câu cụ thể (160 câu của 656 câu base + 101 câu của 349 câu mới). Nếu từ chối đúng của chúng nằm ở cột **Refusal** (với prompt trên chúng không thể là Correct), thì Refusal + Incorrect của LLM-GT phải ≥ 0,244 (160/656); thực tế chỉ 0,023 + 0,075 = 0,098. Câu mới cũng vậy (101/349 = 0,289 so với 0,044 + 0,082 = 0,126). Vậy cách "từ chối đúng tính vào Refusal" **bị loại** bởi chính các con số của paper. Còn lại hai khả năng: (a) câu không trả lời được bị loại khỏi Bảng III (mẫu số là 496 câu có đáp án), hoặc (b) từ chối đúng được tính là Correct (cách người dùng chốt). Paper không nói rõ; M2 hơn TG-RAG ở Correct theo cả hai: (a) 496 câu (j2): Correct 0,715 / Refusal 0,098 / Incorrect 0,188 (K = 5), 0,753 / 0,066 / 0,181 (K = 20); (b) 656 câu: 0,772 / 0,074 / 0,154 và 0,792 / 0,050 / 0,158. Refusal của TG-RAG (0,191) so với M2 (0,098 theo (a)): TG-RAG từ chối nhiều hơn nhưng không phải vì từ chối câu không trả lời được.

**Judge cũ (j1, chấm cả câu một nhãn, nghiêm hơn)** vẫn lưu ở `archive/judge_extra_m2_j1.md` và số ở trên bảng trước: Correct 0,630 / Refusal 0,041 / Incorrect 0,329 (K = 5), 0,630 / 0,029 / 0,341 (K = 20).

- So với TG-RAG (Correct 0,599, Refusal 0,191, Incorrect 0,210): từ chối đúng câu cần từ chối là Correct (người dùng chốt 2026-12-03), nên M2 là Correct 0,630 / Refusal 0,041 / Incorrect 0,329 (K = 5). Paper không nói rõ câu không trả lời được nằm trong mẫu số 656 và được xếp nhãn nào; LLM-GT có Refusal chỉ 0,023 nên nhiều khả năng từ chối đúng nằm trong Correct. Hạn chế lớn: judge của paper chấm **từng yếu tố** của câu trả lời (Correct, Refusal, Incorrect là tỉ lệ yếu tố, tổng bằng 1 mỗi câu), judge của mình chấm cả câu, nên nghiêm hơn; chưa chấm lại theo kiểu paper. Judge của mình là GPT-4o-mini với prompt riêng, chưa kiểm bằng người.
- **Nhóm tune và nhóm chưa tune:** tuned91 (91 câu dùng để tune profiler, prompt): K = 5 correct 70,4% trên câu trả lời được, K = 20 66,7%; nhóm chưa tune (565 câu): K = 5 **48,7%**, K = 20 **50,8%** (refusal 6,3% / 4,1%; ROUGE-L 0,281 / 0,296; F1 0,321 / 0,338; từ chối đúng 147/150 và 141/150). Khoảng 20 điểm giữa hai nhóm cho thấy nhóm tune lạc quan; số báo cáo chính là của nhóm chưa tune (565 câu; mọi câu có bằng chứng ở tài liệu tune đều nằm trong 91 câu nên không có nhóm trung gian).
- **Điểm yếu** (Correct trong câu trả lời được, K = 5 / K = 20): `single-time query|multi-keywords` (141 câu) chỉ **14,2% / 22,0%**; `enumeration` 36,4% / 38,7%; `comparison` 79,2% / 78,7%; `multi-time` 68,8% / 69,3%; `relative-time` 65,1% / 60,3%; `single-time query|multi-companies` 65,5% / 62,1%. Câu multi-keywords hỏi 3-5 dữ kiện cùng lúc (ví dụ "total organic revenue growth, adjusted EBITDA và net lease adjusted leverage"), judge đòi đúng hết, và model hay lấy nhầm số năm thay vì quý, hoặc bỏ sót mục. Từ chối đúng: `out-of-scope` 98,6% / 96,6%; `nonfact` 69,2% / 46,2% (K = 20 trả lời nhầm nhiều hơn: 12 câu thay vì 6).
- K = 5 và K = 20 chênh nhau 6 câu correct (259 và 265), không đáng kể, trong khi K = 20 đưa ngữ cảnh gấp 2,8 lần. Chưa thấy lý do chọn K = 20 trừ khi báo cáo cả hai.

**Truy xuất:** K = 5: 28,5 sự kiện mỗi câu (p90 62), ngữ cảnh 2.186 token, 1/656 câu vượt 12.000 token; K = 20: 79,2 sự kiện (p90 157), 6.153 token sau cắt (7.241 trước cắt), 104/656 câu (15,9%) bị cắt. Cờ: 85 câu không khớp công ty nào (không lọc công ty), 22 câu bị bỏ lọc thời gian, 5 câu nới ±1 quý; 1 câu không có kỳ, 16 câu profiler trả danh sách track rỗng.

**Thời gian** (chỉ tính lần gọi thật, không tính trúng cache cục bộ; giây): profiler p50 1,48 / p90 1,97; nhúng câu hỏi (K = 5, thật) p50 0,79 / p90 1,14; Qdrant p50 0,018 / p90 0,030; Neo4j mở rộng p50 0,004 / p90 0,007; Neo4j lấy trường p50 0,006 / p90 0,014; truy xuất tổng p50 0,82 / p90 1,18 (hầu hết là nhúng; thời gian truy xuất của K = 20 ghi 0,04 vì lần đó nhúng trúng cache, nên không so được); trả lời p50 3,65 / p90 5,60 (K = 5), 4,18 / 7,05 (K = 20); chấm p50 1,33 / p90 1,76. Độ trễ từ câu hỏi đến đáp án (khớp công ty + profiler + truy xuất + trả lời): K = 5 p50 6,18 / p90 8,34 / p99 13,1; K = 20 p50 5,84 / p90 8,81 / p99 15,8.

**Token, cache, chi phí** (giá niêm yết GPT-4o-mini 0,15 / 0,60 USD mỗi triệu token vào/ra, chỉ là ước lượng, không phải hóa đơn Surplus): profiler 559 lần gọi thật (97 trúng cache), 490 nghìn token vào, 14 nghìn ra, 0,08 USD; trả lời K = 5: 559 lần, 1,71 triệu vào, 86 nghìn ra, 0,31 USD; K = 20: 551 lần, 3,92 triệu vào, 86 nghìn ra, 0,64 USD; chấm K = 5: 559 lần, 0,04 USD; K = 20: 289 lần thật (367 trúng cache vì cùng câu trả lời), 0,02 USD. Tổng cho một lần chạy: K = 5 khoảng 0,43 USD, K = 20 khoảng 0,75 USD (profiler dùng chung). Chỉ 1 lần thử lại, không lỗi.

**Chi phí chỉ mục (Bảng III):** ingest (Gemini 2.5 Flash-Lite Flex): 520 lần gọi (42 lần 400 "not supported" của Flex, chờ rồi gọi lại), 2,37 triệu token vào, 3,41 triệu ra, 0,778 USD theo `summary_ect_ingest.json` của lần chạy gốc (`output/20261203_181429`; số sự kiện trong file đó 21.823 thô / 19.588 sau lọc cũ hơn con số sau sửa 21.645 / 19.431 ở mục 4.1i), 529 giây với 20 luồng, mỗi lần gọi p50 15,9 giây / p90 32,0 giây; embedding 19.430 sự kiện, mỗi chuỗi trung bình 149 ký tự (~37 token), tổng khoảng 0,72 triệu token, khoảng 0,014 USD theo giá niêm yết ($0,02/triệu); Qdrant và Neo4j nạp cục bộ. Thời gian nhúng không được ghi.

**Chưa làm:** Bảng IV (96 transcript 2024 và 349 câu mới; chưa nạp Qdrant và Neo4j); kiểm judge bằng người trên mẫu; ngưỡng chung với paper cho câu không trả lời được; thử mô hình trả lời mạnh hơn cho multi-keywords; BM25 và reranker (chưa có bằng chứng cần).


### 4.1m ECT-QA Bảng III: bảng so chốt với các hệ trong paper (2026-12-04)

Người dùng chốt: mọi cột tính trên **cả 656 câu** (paper không nói rõ mẫu số); ROUGE-L và F1 của câu `unanswerable` chấm 0 (160 câu, trung bình 0,000); **bỏ nhóm tune (91 câu) khỏi bảng so**. Judge j2, prompt trả lời a3, một lần chạy mỗi K.

| Hệ | Correct | Refusal | Incorrect | ROUGE-L | F1 |
|---|---:|---:|---:|---:|---:|
| LLM-GT | 0,902 | 0,023 | 0,075 | 0,626 | 0,647 |
| NaiveRAG | 0,385 | 0,325 | 0,290 | 0,375 | 0,366 |
| QD-RAG | 0,380 | 0,329 | 0,291 | 0,369 | 0,359 |
| GraphRAG | 0,405 | 0,280 | 0,315 | 0,371 | 0,375 |
| LightRAG | 0,406 | 0,160 | 0,434 | 0,350 | 0,359 |
| HippoRAG2 | 0,410 | 0,345 | 0,245 | 0,382 | 0,385 |
| TG-RAG | 0,599 | 0,191 | 0,210 | 0,493 | 0,490 |
| **M2 K = 5** | **0,772** | 0,074 | 0,154 | 0,240 | 0,174 |
| **M2 K = 20** | **0,792** | 0,050 | 0,158 | 0,250 | 0,186 |

- Chi phí index Bảng III (token vào / ra): GraphRAG 37,1M / 17,7M; LightRAG 17,1M / 9,0M; HippoRAG2 3,2M / 1,1M; TG-RAG 6,3M / 7,1M; **M2 2,37M / 3,41M** (một index chung cho K = 5 và K = 20). NaiveRAG, QD-RAG: paper không ghi.
- Chi phí truy vấn của M2 (paper không công bố): K = 5 ngữ cảnh TB 2.186 token (28,5 sự kiện), ~0,43 USD cho 656 câu; K = 20: 6.153 token (79,2 sự kiện), ~0,75 USD (giá niêm yết, ước lượng).
- Vì sao index rẻ (suy luận, chưa kiểm chứng): một lần gọi trích sự kiện cho mỗi transcript (520 lần cho 384 bài), graph nối bằng mã (không tốn token), không tóm tắt cộng đồng. Khác model (GPT-4o-mini so với Gemini-2.5-flash-lite) nên token chỉ gần tương đương. Chưa tính embedding (~0,72M token).
- Đọc: M2 hơn ở Correct và Incorrect; thua ở ROUGE-L và F1 (thấp hơn cả NaiveRAG) vì câu trả lời dài. Judge j2 chưa kiểm bằng người.

### 4.1n ECT-QA Bảng III: agent M2, tune trên 50 câu cũ (2026-12-04)

Code: `scripts/ect_extra_m2/agent_tools.py` (công cụ), `agent_run.py` (chạy + chấm j2 + so với pipeline trên cùng câu), prompt `agent_extra_m2.md` (= bản chốt v3; v1, v2, v4 ở `archive/agent_extra_m2_v*.md`). GPT-4o-mini qua Surplus, `max_steps` 8, không profiler: agent chỉ nhận câu hỏi thô; mã công ty, định dạng quý, định dạng event id, track nằm trong prompt và mô tả công cụ.

**Công cụ (Qdrant + Neo4j của pipeline M2):** `search_events` (vector, lọc cứng công ty và cửa sổ quý, top `limit` mỗi công ty; ưu tiên sự kiện nằm trọn cửa sổ, sự kiện nhiều quý gắn nhãn `[MULTI-QUARTER]` chỉ điền chỗ còn lại), `timeline` (tự tìm vài sự kiện gốc theo cosine rồi đi theo `[TIẾP_THEO]` cùng metric, trả cả danh sách theo quý), `compare_values` (đọc số kèm đơn vị, xếp hạng, báo mục thiếu; không so đơn vị tiền), `coverage` (đếm sự kiện mỗi quý).

**Tune (tối đa 3 lần, mỗi lần: chạy 50 câu, đọc mọi câu sai, sửa, test 4 câu):** v1 0,734 → v2 0,786 → v3 0,831 Correct (50 câu cũ; pipeline K=5 0,795, K=20 0,783). v4 (thêm tự kiểm `Checks`, ví dụ từ chối, ép `timeline` khi ≥3 quý) không tốt hơn nên bỏ. Lưu ý v1 bị 3 câu lỗi judge 404 tính sai (phóng đại gain khoảng 2 điểm).

**Trên 91 câu đã chọn (50 câu đã tune agent + 41 chưa tune):**

| | Correct | Refusal | Incorrect | ROUGE-L | F1 |
|---|---:|---:|---:|---:|---:|
| Agent v3 (91) | 0,809 | 0,025 | 0,166 | 0,315 | 0,263 |
| Agent v4 (91) | 0,784 | 0,044 | 0,172 | 0,305 | 0,250 |
| Pipeline K=5 (91) | 0,820 | 0,021 | 0,159 | 0,341 | 0,291 |
| Pipeline K=20 (91) | 0,811 | 0,040 | 0,150 | 0,340 | 0,291 |

41 câu chưa tune agent: v3 0,805, v4 0,830, pipeline K=5 0,850, K=20 0,845. Chi phí agent v3: 3,0 lượt LLM và 5,6 lần gọi công cụ mỗi câu, khoảng 16,6 nghìn token vào (pipeline khoảng 1,9 nghìn).

**Đọc kết quả:** (1) Cấu hình agent chốt là **v3 (một cấu hình)**. (2) Agent ngang pipeline trên 91 câu, không hơn: dữ liệu đã chuẩn hóa (công ty khớp bằng mã, quý là trường lọc cứng) nên truy xuất của pipeline đã phủ 0,91 (K = 5) đến 0,96 (K = 20) sự kiện vàng; phần agent có thể thêm là trần nhỏ. (3) `timeline` ít được gọi (18/91 câu, 15 đến 16 trên 22 câu nhiều quý) vì lọc quý bằng metadata đã đủ; ép bằng prompt (v4) không đổi số lần gọi. Giá trị đo được của graph là recall K = 5 từ 0,783 lên 0,833 ở pipeline; chưa thấy ở điểm cuối. (4) Lỗi còn lại phần lớn không do truy xuất: kho thiếu sự kiện (Autodesk 2022-Q3: #21, #66, #123) hoặc gold lệch (Baidu RMB so với DXC USD ở #57, #134, #464; #150, #560, #651, #655). (5) Agent hơn rõ trên bộ M1 extra (66 đến 71 so với pipeline 57) vì kho đó không chuẩn hóa; ECT-QA là bộ sạch nên agent chỉ tốn thêm chi phí. (6) Số trên 50 câu tune lạc quan (agent v3 0,831 ở 50 câu trong lần tune, 0,805 ở 41 câu chưa tune, so với pipeline K=5 0,850). Số v3 của 91 câu là 0,809 (tính từ nhãn `f` của judge; một bản tính tay trước đó cho 0,816 vì coi `n_correct_refusal` ở câu có đáp án là đúng).

### 4.1o ECT-QA: ablation graph trên 91 câu, pipeline và agent (2026-12-04)

Bốn cấu hình mới, mỗi cái chạy một lần (5 luồng mỗi cái, song song), cùng 91 câu (`local/profiler/group91_idx.json` = 50 câu tune + 41 câu chưa tune), judge j2: **pipeline K = 5 và K = 20 không graph** (`answer_run.py --no-graph --idx ...`, bỏ bước mở rộng `[TIẾP_THEO]` của Neo4j, giữ vector + bộ lọc công ty/quý; kết quả `local/ect_run/t3_old_nograph_k5`, `..._k20`), **agent v3 không `timeline`** (`agent_run.py --no-timeline --prompt extra_m2_v3_notimeline`; prompt ở `archive/agent_extra_m2_v3_notimeline.md`; kết quả `local/ect_run/agent_v3nt`). Đối chứng có graph/`timeline`: các lần chạy cũ (`t3_old`, `agent_v3g`). Surplus trả 404 `minimum_discount_not_met` nhiều lần nên `answer_run.py`, `rejudge.py`, `agent_run.py` thử lại có chờ (lần đầu của hai pipeline không graph hỏng 60 và 57 câu, đã chạy lại phần lỗi trên cache).

Correct (Refusal, Incorrect, ROUGE-L, F1 trên 91 câu):

| Cấu hình | 91 câu | 50 tune | 41 chưa tune | 22 multi-time | Refusal | Incorrect | ROUGE-L | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pipeline K=5 có graph | 0,820 | 0,795 | 0,850 | 0,870 | 0,021 | 0,159 | 0,341 | 0,291 |
| Pipeline K=5 **không graph** | 0,822 | 0,771 | 0,885 | 0,906 | 0,021 | 0,157 | 0,344 | 0,296 |
| Pipeline K=20 có graph | 0,811 | 0,783 | 0,845 | 0,872 | 0,040 | 0,150 | 0,340 | 0,291 |
| Pipeline K=20 **không graph** | 0,826 | 0,770 | 0,893 | 0,843 | 0,034 | 0,140 | 0,342 | 0,295 |
| Agent v3 (có `timeline`) | 0,809 | 0,813 | 0,805 | 0,842 | 0,025 | 0,166 | 0,315 | 0,263 |
| Agent v3 **không `timeline`** | 0,822 | 0,801 | 0,848 | 0,849 | 0,021 | 0,157 | 0,317 | 0,261 |
| Agent v4 (ép `timeline`) | 0,784 | 0,747 | 0,830 | 0,848 | 0,044 | 0,172 | 0,305 | 0,250 |

- Sự kiện/câu và token ngữ cảnh: K=5 có graph 52,9 sự kiện, 4.026 token (graph mở rộng thêm 10,4 sự kiện); không graph 49,8 sự kiện, 3.788 token. K=20 có graph 125,5 sự kiện, 9.563 token (mở rộng 27,9); không graph 123,3, 9.395. Chi phí agent v3: 5,6 lần gọi công cụ, 16,6 nghìn token vào mỗi câu, ~0,25 USD cho 91 câu; không `timeline`: 5,3 lần gọi, 14,7 nghìn token, ~0,22 USD; `coverage` được gọi nhiều hơn (187 so với 86).
- **Kết luận: graph/`timeline` không cải thiện điểm cuối trên bộ này**, ở cả pipeline lẫn agent. Pipeline: số câu khác nhau chỉ 9 (K=5: graph tốt hơn 4, không graph tốt hơn 5) và 6 (K=20: 2 và 4). Agent: 12 câu khác nhau (có `timeline` tốt hơn 5, không có tốt hơn 7). Mọi chênh lệch tổng thể nằm trong khoảng 0,015, nhỏ hơn nhiễu của 91 câu và một lần chạy. Chỉ số duy nhất graph cải thiện là recall sự kiện vàng của K = 5 (0,783 lên 0,833, `4.1k`), nhưng không chuyển thành câu đúng thêm.
- **Lý do (người dùng nêu, phù hợp số đo):** dữ liệu đã chuẩn hóa (công ty khớp bằng mã, quý là trường lọc cứng), bộ lọc metadata đã gom gần đủ sự kiện; sự kiện đã mang `period_start`/`period_end` nên LLM tự đọc được thứ tự thời gian; cạnh `[TIẾP_THEO]` nối các sự kiện cùng (công ty, track) theo thứ tự kỳ (`build_index.py`); bộ lọc `metric` nằm ở truy vấn (`e.metric = s.metric`, so chuỗi chính xác trên thuộc tính của node Neo4j, không có trong payload Qdrant), nên không bắc cầu được qua các tên metric khác nhau (revenue / sales / net_sales). Chọn track lúc xây vì nhãn đóng 10 giá trị, chuỗi liền; truy vấn thu hẹp xuống metric vì graph theo track kéo thêm sự kiện khác metric và tệ hơn (`4.1k`: K=5 54/25/2 so với 57/23/1). Graph chỉ có ích khi bằng chứng trải nhiều kỳ mà không lọc được theo trường thời gian (chưa kiểm chứng ở đây).
- Giới hạn: 91 câu, một lần chạy mỗi cấu hình, judge j2 do mình dựng; nhóm 50 tune đã dùng để tune agent nên lạc quan.

### 4.1p ECT-QA Bảng III: ablation graph trên đủ 656 câu, pipeline và agent (2026-12-04)

Bốn cấu hình mới, mỗi cái một lần, **cả 656 câu**, judge j2, GPT-4o-mini: pipeline K=5 và K=20 **không graph** (`answer_run.py --no-graph`, kết quả `local/ect_run/t3_nograph_k5`, `..._k20`), agent v3 (`agent_run.py --tag v3full`, `local/ect_run/agent_v3full`) và agent v3 **không `timeline`** (`--no-timeline --prompt extra_m2_v3_notimeline`, `agent_v3ntfull`). Đối chứng có graph: `t3_old` (K=5, K=20). ROUGE-L/F1 tính trên 656 câu, câu unanswerable = 0. Số của 91 câu ở `4.1o`; 50 trong 91 câu đó đã dùng để tune agent nên số agent hơi lạc quan.

| 656 câu | Correct | Refusal | Incorrect | ROUGE-L | F1 | Câu đúng hoàn toàn |
|---|---:|---:|---:|---:|---:|---:|
| Pipeline K=5 có graph | 0,772 | 0,074 | 0,154 | 0,240 | 0,174 | 406 |
| Pipeline K=5 **không graph** | 0,747 | 0,088 | 0,166 | 0,235 | 0,172 | 383 |
| Pipeline K=20 có graph | 0,792 | 0,050 | 0,158 | 0,250 | 0,186 | 406 |
| Pipeline K=20 **không graph** | 0,790 | 0,048 | 0,163 | 0,251 | 0,187 | 407 |
| Agent v3 (có `timeline`) | 0,778 | 0,054 | 0,169 | 0,243 | 0,169 | 396 |
| Agent v3 **không `timeline`** | 0,761 | 0,061 | 0,178 | 0,237 | 0,165 | 391 |
| TG-RAG (paper, đối chiếu) | 0,599 | 0,191 | 0,210 | 0,493 | 0,490 | |

Nhóm câu có đáp án (496) / unanswerable (160), Correct: K=5 có graph 0,715 / 0,950; không graph 0,689 / 0,925; K=20 0,753 / 0,913 và 0,750 / 0,913; agent v3 0,722 / 0,950; không `timeline` 0,705 / 0,934. Agent v3 từ chối 58 câu (31 unanswerable, 27 có đáp án); không `timeline` 72 (42 và 30).

- **K=20: graph không đổi điểm** (0,792 so với 0,790; 406 so với 407 câu đúng hoàn toàn). **K=5: graph giúp 2,5 điểm** (0,772 so với 0,747; 23 câu đúng hoàn toàn). Phù hợp với việc graph chỉ nâng recall của K thấp (0,783 lên 0,833, `4.1k`): graph bù độ phủ khi K nhỏ, không thêm thông tin mà vector K lớn chưa phủ. Kết quả 91 câu của K=5 (0,820 so với 0,822) nằm trong nhiễu; 656 câu cho thấy chênh lệch nhỏ nhưng có.
- **Agent:** `timeline` giúp 1,7 điểm (0,778 so với 0,761; 396 so với 391 câu đúng hoàn toàn), cùng chiều và cỡ với graph ở K=5, nhưng chênh lệch này trong khoảng nhiễu của một lần chạy, nên không nên coi là hiệu ứng chắc. Agent v3 (0,778) thấp hơn pipeline K=20 (0,792) và gần K=5 có graph (0,772), trong khi tốn khoảng 12,1 nghìn token vào mỗi câu (pipeline K=5 2,2 nghìn, K=20 6,2 nghìn); 2,5 lượt LLM và 3,8 lần gọi công cụ mỗi câu; không `timeline` 11,8 nghìn token và 4,0 lần gọi. Ước tính giá niêm yết 1,31 USD và 1,28 USD cho 656 câu (số token đọc lại từ cache của lần chạy gốc; thời gian tường không đại diện vì phần lớn chạy từ cache).
- **Đọc chung:** trên ECT-QA graph chỉ có một loại quan hệ là thứ tự kỳ trong cùng (công ty, track), mà mỗi sự kiện đã mang `period_start`/`period_end`, nên graph không thêm quan hệ mới; nó chỉ có ích khi K thấp. Vector được nhúng theo từng sự kiện (chuỗi `công ty | kỳ | track | claim`), không theo chunk gốc, nên K cao đã phủ gần hết. Kết luận chỉ cho ECT-QA, chưa nói gì về quan hệ khác (`SUPERSEDES`, `CORRECTS`) của M1/M3. Neo4j vẫn cần cho cả bản không graph vì Qdrant không chứa `claim`, `metric`, `value` (payload chỉ có trường lọc); đây là chi tiết triển khai, không phải kết quả.
- Giới hạn: một lần chạy mỗi cấu hình; judge j2 do mình dựng, chưa kiểm bằng người; ROUGE-L/F1 thấp vì câu trả lời dài (xem `4.1m`). Surplus trả 404 `minimum_discount_not_met` nhiều lần và Neo4j tắt hai lần giữa chừng; script thử lại có chờ, cuối cùng cả 656 câu đều có câu trả lời và được chấm (0 câu lỗi).

### 4.1q ECT-QA Bảng IV: M2 trên corpus đã cập nhật (480 bài), 1.005 câu (2026-12-04)

**Thiết lập.** Corpus 480 bài (384 cũ + 96 bài 2024), 1.005 câu = 656 câu cũ + 349 câu mới (248 có đáp án, 101 unanswerable), đúng cách Bảng IV của paper tách "base queries" và "new queries" trên corpus đã cập nhật. Chỉ mục **dựng riêng**, không đụng chỉ mục Bảng III: Qdrant collection `ect_events_extra_m2_t4` (24.224 điểm), Neo4j nhãn `EventT4` (24.224 node, 23.988 cạnh `[TIẾP_THEO]`); dữ liệu 384 bài cũ nằm trong cả hai chỉ mục (cùng 19.430 `event_id`, embedding lấy từ cache), chỉ nhúng mới 4.789 sự kiện của 96 bài. Chọn bằng biến môi trường `ECT_PROFILE=t4` (`scripts/ect_extra_m2/ect_cfg.py`: collection, nhãn Neo4j, kho 2020-Q1..2024-Q4, danh sách 1.005 câu; mặc định t3 giữ nguyên hành vi cũ); dựng bằng `build_index.py --stage embed qdrant neo4j`. Agent dùng `agent_extra_m2_t4.md` = v3 chỉ đổi "2023-Q4" thành "2024-Q4" (hai chỗ) và `agent_extra_m2_t4_notimeline.md` (v3 không `timeline`, cũng đổi năm). Pipeline giữ nguyên profiler/answer a3/judge j2; judge j2, GPT-4o-mini, thinking không áp dụng, mỗi cấu hình một lần. Ghi vào `local/ect_run/`: `t4_all` (K=5, K=20 có graph), `t4_nograph_k5`, `t4_nograph_k20`, `agent_v3t4`, `agent_v3t4nt`. Sáu cấu hình đều chấm đủ 1.005 câu, 0 câu lỗi.

Correct / Refusal / Incorrect, theo phần câu hỏi (tỉ lệ yếu tố mỗi câu rồi trung bình, `4.1l`; từ chối đúng câu unanswerable là Correct):

| Hệ | 1.005 câu | 656 câu cũ | 349 câu mới |
|---|---|---|---|
| Pipeline K=5 có graph | 0,777 / 0,078 / 0,145 | 0,767 / 0,074 / 0,159 | 0,795 / 0,085 / 0,120 |
| Pipeline K=5 **không graph** | 0,760 / 0,094 / 0,146 | 0,752 / 0,082 / 0,165 | 0,775 / 0,115 / 0,110 |
| Pipeline K=20 có graph | 0,801 / 0,051 / 0,148 | 0,791 / 0,051 / 0,158 | 0,821 / 0,049 / 0,130 |
| Pipeline K=20 **không graph** | 0,805 / 0,050 / 0,145 | 0,796 / 0,049 / 0,155 | 0,820 / 0,052 / 0,128 |
| Agent v3 | 0,767 / 0,067 / 0,166 | 0,761 / 0,071 / 0,169 | 0,779 / 0,059 / 0,162 |
| Agent v3 **không `timeline`** | 0,779 / 0,058 / 0,163 | 0,771 / 0,062 / 0,167 | 0,794 / 0,052 / 0,155 |
| TG-RAG (paper, Bảng IV) | | 0,587 / 0,193 / 0,220 | 0,617 / 0,216 / 0,167 |
| LLM-GT (paper) | | 0,902 / 0,023 / 0,075 | 0,874 / 0,044 / 0,082 |
| NaiveRAG / QD-RAG (paper) | | 0,366 / 0,347 / 0,287 và 0,362 / 0,374 / 0,264 | 0,390 / 0,406 / 0,205 và 0,407 / 0,355 / 0,238 |
| GraphRAG / LightRAG / HippoRAG2 (paper) | | 0,380 / 0,327 / 0,293; 0,386 / 0,203 / 0,412; 0,399 / 0,347 / 0,253 | 0,398 / 0,368 / 0,234; 0,382 / 0,229 / 0,389; 0,372 / 0,492 / 0,136 |

Nhóm 1.005 câu, Correct có đáp án (744) / unanswerable (261): K=5 có graph 0,719 / 0,943; K=20 có graph 0,755 / 0,935; agent v3 0,716 / 0,914; agent không `timeline` 0,736 / 0,902. Chi phí agent: v3 2,7 lượt LLM, 4,1 lần gọi công cụ, ~13,3 nghìn token vào mỗi câu, ~2,19 USD cho 1.005 câu (giá niêm yết, token đọc lại từ cache của lần chạy gốc); không `timeline` 4,5 lần gọi, ~13,1 nghìn token, ~2,18 USD. Index 96 bài mới của mình: $0,22 (Flex, `4.1i`), paper: TG-RAG 1,6M / 2,0M token, GraphRAG 30,0M / 7,8M.

- **So paper:** cả sáu cấu hình hơn TG-RAG khoảng 0,15 đến 0,2 Correct ở cả hai nửa, như Bảng III; thêm 96 bài 2024 gần như không đổi điểm trên cùng 656 câu cũ (K=5 0,772 ở kho 384 bài, 0,767 ở kho 480 bài; K=20 0,792 và 0,791); 349 câu mới còn cao hơn nửa cũ (K=5 0,795, K=20 0,821). Nhãn j2 do mình dựng (paper không công bố prompt judge cho câu có đáp án; mã chấm của họ chưa phát hành, `evaluation/__init__.py` còn "TODO"), nên so với paper là so cùng chiều chứ không phải cùng thước đo.
- **Graph (ablation, 1.005 câu):** K=5 graph giúp 1,7 điểm (0,777 so với 0,760; giống Bảng III: +2,5); K=20 không giúp (0,801 so với 0,805). Khớp kết luận ở `4.1p`: graph chỉ bù độ phủ khi K thấp. `timeline` của agent không giúp (0,767 có, 0,779 không), cũng ngược chiều so với Bảng III (có hơn 1,7); hai bảng đều trong khoảng nhiễu, nên kết luận chung là **`timeline` không có tác dụng chắc chắn trên ECT-QA**.
- **Agent không hơn pipeline trên Bảng IV:** agent v3 0,767 so với K=5 0,777 và K=20 0,801; theo loại: enumeration (462) 0,680 so với 0,669 (K=5) và 0,733 (K=20); comparison (282) 0,773 so với 0,800 và 0,790; unanswerable ngoài phạm vi (242) 0,936 so với 0,971 và 0,963; unanswerable không phải sự kiện (19) 0,632 so với 0,579 và 0,579. Lý do (suy luận, chưa kiểm riêng từng cái): (1) dữ liệu chuẩn hóa (công ty khớp bằng mã, quý là trường lọc cứng, sự kiện tách sẵn) nên pipeline K=20 đã phủ gần hết sự kiện vàng (recall 0,93 đến 0,96, `4.1k`), còn ít chỗ cho agent "tìm thêm"; agent hơn rõ ở kho không chuẩn hóa (M1 extra: 66 đến 71 so với 57); (2) pipeline có profiler và khớp công ty bằng mã (quyết định cứng), agent tự đọc công ty và quý từ câu hỏi thô nên có thêm bước dễ sai; (3) câu unanswerable là chỗ agent thua rõ nhất (khoảng 3 điểm): agent tìm được sự kiện gần giống rồi trả lời, còn pipeline có dòng header báo "kỳ ngoài kho"; (4) agent chỉ tune 3 vòng trên 50 câu; (5) chi phí agent gấp nhiều lần (13,3 nghìn token vào mỗi câu so với 2,2 nghìn K=5 và 6,2 nghìn K=20). Với 1.005 câu sai số chuẩn khoảng 1,3 điểm: K=20 hơn agent 3,4 điểm là có ý nghĩa; K=5 hơn agent 1,0 điểm thì chưa.
- **Giới hạn:** một lần chạy mỗi cấu hình; j2 chưa kiểm bằng người; paper không nêu cách chấm ROUGE-L/F1 cho câu unanswerable nên không đưa vào bảng so này (đã tính, ở `local/ect_run/*`); Surplus trả 404 `minimum_discount_not_met` nhiều lần và Neo4j tắt hai lần giữa chừng (script thử lại có chờ). Số token/thời gian agent đọc lại từ cache nên thời gian tường không đại diện.

**Bảng gộp M2 và các hệ trong paper (bổ sung, Bảng IV, Correct / Refusal / Incorrect).** Paper chỉ báo hai cột (câu cũ 656 và câu mới 349), không có số gộp; cột 1.005 câu của các hệ paper do mình **tự tính** bằng trung bình có trọng số (656 × cột cũ + 349 × cột mới) / 1.005 (đúng vì chỉ số là trung bình theo câu); các số ở hai cột còn lại của hệ paper là nguyên văn Bảng IV. ROUGE-L/F1 bỏ qua.

| Hệ | 1.005 câu | Câu cũ (656) | Câu mới (349) |
|---|---|---|---|
| M2 pipeline K=5 có graph | 0,777 / 0,078 / 0,145 | 0,767 / 0,074 / 0,159 | 0,795 / 0,085 / 0,120 |
| M2 K=5 không graph | 0,760 / 0,094 / 0,146 | 0,752 / 0,082 / 0,165 | 0,775 / 0,115 / 0,110 |
| M2 pipeline K=20 có graph | 0,801 / 0,051 / 0,148 | 0,791 / 0,051 / 0,158 | 0,821 / 0,049 / 0,130 |
| M2 K=20 không graph | 0,805 / 0,050 / 0,145 | 0,796 / 0,049 / 0,155 | 0,820 / 0,052 / 0,128 |
| M2 agent v3 | 0,767 / 0,067 / 0,166 | 0,761 / 0,071 / 0,169 | 0,779 / 0,059 / 0,162 |
| M2 agent v3 không `timeline` | 0,779 / 0,058 / 0,163 | 0,771 / 0,062 / 0,167 | 0,794 / 0,052 / 0,155 |
| TG-RAG (paper) | 0,597 / 0,201 / 0,202 (tự tính) | 0,587 / 0,193 / 0,220 | 0,617 / 0,216 / 0,167 |
| HippoRAG2 (paper) | 0,390 / 0,397 / 0,212 (tự tính) | 0,399 / 0,347 / 0,253 | 0,372 / 0,492 / 0,136 |
| GraphRAG (paper) | 0,386 / 0,341 / 0,273 (tự tính) | 0,380 / 0,327 / 0,293 | 0,398 / 0,368 / 0,234 |
| LightRAG (paper) | 0,385 / 0,212 / 0,404 (tự tính) | 0,386 / 0,203 / 0,412 | 0,382 / 0,229 / 0,389 |
| QD-RAG (paper) | 0,378 / 0,367 / 0,255 (tự tính) | 0,362 / 0,374 / 0,264 | 0,407 / 0,355 / 0,238 |
| NaiveRAG (paper) | 0,374 / 0,367 / 0,259 (tự tính) | 0,366 / 0,347 / 0,287 | 0,390 / 0,406 / 0,205 |
| LLM-GT (paper, trần) | 0,892 / 0,030 / 0,077 (tự tính) | 0,902 / 0,023 / 0,075 | 0,874 / 0,044 / 0,082 |

Đọc: mọi cấu hình M2 hơn TG-RAG khoảng 0,16 đến 0,21 Correct ở cả hai nửa và Refusal thấp hơn nhiều (0,05 đến 0,09 so với 0,20); còn cách trần LLM-GT khoảng 0,09 đến 0,13; HippoRAG2 từ chối rất nhiều ở câu mới (0,492). Biến thể TG-RAG của paper (bỏ PPR, bỏ temporal retrieval, bỏ temporal indexing, Bảng VII) chỉ có cho Bảng III nên không đưa vào đây.

### 4.1r ECT-QA: token và chi phí quy theo giá chính thức (2026-12-04)

**Giá dùng** (trang chính thức, tra 2026-12-04; không dùng giá giảm của Surplus): Gemini 2.5 Flash-Lite (`ai.google.dev/gemini-api/docs/pricing`) **Standard $0,10 vào / $0,40 ra** mỗi 1M token, Flex và Batch $0,05 / $0,20; GPT-4o mini (`platform.openai.com/docs/models/gpt-4o-mini`, trang ghi model "Deprecated") **$0,15 vào, $0,075 vào đã cache, $0,60 ra**; text-embedding-3-small (`.../models/text-embedding-3-small`) **$0,02**. Mọi con số là chi phí của **một lần chạy sạch** (coi mọi lượt gọi là gọi thật, không tính cache của đồ án và không giảm giá Surplus); token "đã cache" là cache prompt phía nhà cung cấp (`cached_input_tokens`, chỉ agent có: tiền tố giống nhau trên 1.024 token), tính giá $0,075; phần nằm trong "vào". Chưa tính các lần tune prompt, chạy hỏng vì 404 và chạy lại.

**Nguồn số.** Đo thật: token ingest từ `llm_calls.jsonl` (`output/20261203_181429`: 384 bài cũ, 520 lượt gọi; `output/20261203_185359`: 96 bài mới, 123 lượt, 92 bài gọi thật và 4 bài trúng cache) và token agent từ `rows.jsonl` (mỗi câu, tin/tout/cached_in, lần gọi gốc). Ước tính: (1) token **trả lời của pipeline** cho mọi hệ bằng hồi quy từ các lượt gọi thật của Bảng IV: `input = 991 + 1,08 × context_tokens_est` (R² 0,954; kiểm: dự báo K=5 Bảng IV 3,509M so với đo 3,472M) và đầu ra trung bình 149,6 (K=5) và 154,7 (K=20) token mỗi câu, vì summary của Bảng III bị ghi đè khi chạy lại trên cache; (2) profiler (877 vào / 24 ra mỗi câu) và judge (650 vào / 38 ra mỗi câu) bằng trung bình các lượt gọi thật của Bảng IV, judge của agent cũng dùng số này; (3) embedding truy vấn bằng tokenizer cl100k (câu hỏi; agent 15 token mỗi lần search/timeline). Profiler tính riêng cho từng hệ dù thực tế dùng chung cache.

**Ingest và index (dùng chung cho mọi hệ của cùng bảng):**

| Bước | Token vào | Token ra | Standard | Flex |
|---|---:|---:|---:|---:|
| Ingest 384 bài cũ (Gemini 2.5 Flash-Lite, Bảng III) | 2.37M | 3.41M | $1.60 | $0.80 |
| Ingest 96 bài mới (đo 92 bài thật: 0,65M / 0,98M; quy 96 bài) | 0.68M | 1.02M | $0.48 | $0.24 |
| **Ingest tổng Bảng IV (480 bài)** | 3.05M | 4.43M | **$2.08** | **$1.04** |
| Embedding index Bảng III (19.430 sự kiện) | 0.82M | | $0.016 | |
| Embedding index Bảng IV (24.224 sự kiện; riêng 96 bài mới 0.20M) | 1.02M | | $0.020 | |

Paper TG-RAG cùng model ingest (Gemini 2.5 Flash-Lite): 6,3M vào / 7,1M ra cho 384 bài (khoảng $3,47 giá Standard) và 1,6M / 2,0M cho 96 bài cập nhật; M2 chỉ bằng khoảng 0,38 và 0,48 lần ở token vào và ra.

**Trả lời và chấm (GPT-4o mini + embedding), từng hệ** (triệu token; USD là giá chính thức, cột cuối là USD nếu không hưởng cache prompt):

| Hệ | Câu | Vào | Trong đó cache | Ra | USD | USD không cache |
|---|---:|---:|---:|---:|---:|---:|
| T3 pipeline K=5 có graph | 656 | 3,20 | 0,00 | 0,139 | 0,56 | 0,56 |
| T3 pipeline K=20 có graph | 656 | 6,01 | 0,00 | 0,142 | 0,99 | 0,99 |
| T3 pipeline K=5 không graph | 656 | 2,86 | 0,00 | 0,139 | 0,51 | 0,51 |
| T3 pipeline K=20 không graph | 656 | 5,69 | 0,00 | 0,142 | 0,94 | 0,94 |
| T4 pipeline K=5 có graph | 1005 | 5,04 | 0,00 | 0,213 | 0,88 | 0,88 |
| T4 pipeline K=20 có graph | 1005 | 9,32 | 0,00 | 0,218 | 1,53 | 1,53 |
| T4 pipeline K=5 không graph | 1005 | 4,49 | 0,00 | 0,213 | 0,80 | 0,80 |
| T4 pipeline K=20 không graph | 1005 | 8,85 | 0,00 | 0,218 | 1,46 | 1,46 |
| T3 agent v3 | 656 | 8,38 | 6,00 | 0,212 | 0,94 | 1,38 |
| T3 agent không timeline | 656 | 8,14 | 5,24 | 0,224 | 0,96 | 1,36 |
| T4 agent v3 | 1005 | 14,03 | 9,30 | 0,346 | 1,61 | 2,31 |
| T4 agent không timeline | 1005 | 13,86 | 7,82 | 0,361 | 1,71 | 2,30 |

Tổng 12 cấu hình trả lời và chấm: **$12.90** (không cache $15.03). Kèm ingest Bảng IV (Standard) khoảng $2.08.

- Pipeline K=5 mỗi 1.000 câu tốn khoảng $0,8 đến $0,9 và K=20 khoảng $1,5; agent v3 khoảng $1,6 đến $1,7 sau khi trừ cache (khoảng $2,3 nếu không cache): token vào gấp 2,8 lần pipeline K=5 và 1,5 lần K=20, nhưng cache prompt giảm 30% chi phí agent (khoảng 66% token vào của agent trúng cache).
- Judge và profiler chiếm phần nhỏ (khoảng 0,65M và 0,88M token vào mỗi 1.005 câu).
- Embedding truy vấn dưới $0,001, không đáng kể.

### 4.1s ECT-QA: trích công ty bằng LLM, nhóm bù, đo lại 8 cấu hình (2026-12-05)

**Vấn đề.** Khớp công ty ở M2 cũ dùng mã (bí danh `match()` dựa trên danh mục 24 công ty), nên quá "đóng": danh mục có sẵn trong mã. Người dùng chốt thiết kế mới, không dùng bất kỳ mã nào để trích công ty.

**Thiết kế chốt.**
1. LLM (GPT-4o-mini qua Surplus, prompt `company_extract_m2.md`, tiếng Anh, JSON `{"companies": [...]}`) chỉ chép tên công ty đúng như viết trong câu hỏi; **không đưa danh mục công ty vào prompt** (chỉ có ví dụ hư cấu), không có luật mã trong bước trích.
2. Mã chỉ so tên đã trích với trường `company` trong payload Qdrant, bằng so khớp bằng nhau sau chuẩn hóa (hạ chữ thường, bỏ dấu câu, bỏ `'s`). Khớp thì lọc theo công ty như cũ.
3. Tên không khớp (n tên): **nhóm bù**, truy vấn vector trên các công ty còn lại (loại các công ty đã khớp), lấy top K×n (tìm 3·K·n, pool K·n, phần dư làm filler); sau đó vào graph và các quy tắc như cũ, xếp theo điểm như cũ; không hỏi lại LLM. Câu unanswerable có tên không khớp cũng chạy bình thường để xem LLM có từ chối không. Agent v3 không đổi (tự suy luận).
4. Chỉ chạy lại các câu có profile sai công ty; câu còn lại giữ dòng cũ (`--merge-from`), cache đầy đủ, đủ chỉ số. Mỗi câu mỗi cấu hình 3 lượt gọi (trả lời, j1, j2); j2 là số "Correct" chính.

**Độ chính xác trích.** Bảng III (496 câu có công ty): 479 khớp đúng; 17 sai chủ yếu do tên viết rút gọn (ví dụ "Prudential" so với "Prudential Financial, Inc.", "Skechers", "Western Digital"). Bảng IV: 12 trên 248 sai cùng kiểu. Câu sai đi vào nhóm bù.

**Kết quả (j2 Correct, cũ khớp mã → mới).**

| Cấu hình | Cũ | Mới |
|---|---|---|
| III K=5 | 0,7720 | 0,7718 |
| III K=20 | 0,7919 | 0,7855 |
| III K=5 không graph | 0,7466 | 0,7491 |
| III K=20 không graph | 0,7896 | 0,7860 |
| IV K=5 | 0,7771 | 0,7740 |
| IV K=20 | 0,8014 | 0,7977 |
| IV K=5 không graph | 0,7601 | 0,7553 |
| IV K=20 không graph | 0,8047 | 0,7965 |
| IV 349 câu mới, K=5 / K=20 | 0,7954 / 0,8206 | 0,7870 / 0,8130 |

- Chênh −0,8 đến +0,3 điểm, hầu hết dưới 0,6; ablation graph vẫn rõ (K=5 có graph hơn không graph khoảng 2,3 điểm ở Bảng III, 1,9 điểm ở Bảng IV).
- **Câu có evidence nhưng sai profile** (20 câu Bảng III, 33 câu Bảng IV): chính xác giảm mạnh (K=20: Bảng III 0,649 → 0,438; Bảng IV 0,643 → 0,468), Refusal tăng (Bảng III K=20 0,083 → 0,381), vì tên rút gọn rơi vào nhóm bù thay vì lọc đúng công ty.
- **Câu unanswerable có công ty ngoài kho** (94 câu Bảng III, 120 câu Bảng IV, chạy qua nhóm bù): từ chối đúng 97,9% (III) và 97,5 đến 99,2% (IV); nhóm bù không làm LLM bịa.
- Giới hạn: một lần chạy mỗi cấu hình (không đo dao động nên chênh dưới 1 điểm chưa kết luận được); các dòng idx 125, 570, 583 của Bảng IV chạy lại do 404 hoặc j1 trả JSON sai 3 lần: 570 (K=5 không graph), 583 (K=20 có graph và không graph) có nhãn j1 `invalid` (đáp án giữ, j2 hợp lệ), số j1 của ba dòng này không dùng. Chi phí nhỏ: chỉ 53 câu có evidence và 214 câu unanswerable phải gọi mới. Kết quả ở `local/ect_run/cm_t3*`, `cm_t4*`; bản cũ giữ nguyên. Mã: `scripts/ect_extra_m2/{company_extract,make_profiles_cm,retrieve,answer_run}.py`.

### 4.1t ECT-QA: agent chỉ text (đọc nguyên transcript), thang agent text / vector / vector + graph (2026-12-08)

Agent không vector, không graph, không sự kiện đã trích: `list_files`, `grep`, `read_file` trên transcript (`scripts/ect_extra_m2/agent_text_tools.py`, kho dựng từ `cleaned_content`; t3 384 file, t4 480 file), prompt `agent_extra_m2_text.md` / `_t4.md` chép nguyên văn `agent_extra_m2.md` / `_t4.md`, chỉ đổi 13 dòng nhắc công cụ; không tune. GPT-4o-mini, `max_steps` 8, 20 luồng, một lần mỗi bộ, cache `agent_extra_m2_text_{t3,t4}`, judge j2. Dữ liệu: `local/ect_run/agent_text_{t3,t4}/`.

| Bộ | Agent text | Agent v3 không `timeline` (vector) | Agent v3 (vector + graph) | Pipeline K=5 | Pipeline K=20 |
|---|---|---|---|---|---|
| Bảng III, 656 câu (t3) | 0,754 | 0,761 | 0,778 | 0,772 | 0,792 |
| Bảng IV, 1.005 câu (t4) | 0,763 | 0,779 | 0,767 | 0,777 | 0,801 |

Chi tiết (token vào/ra/cache, công cụ, từ chối, giới hạn tràn ngữ cảnh, nhiễu giữa t3 và t4 trên 656 câu cũ, sự cố nhà cung cấp): `docs/eval/18_ABLATION_COVERAGE.md` mục 7. Kết luận: trên ECT-QA mỗi transcript ngắn (khoảng 3.300 token) và tên file đã nêu công ty, quý, nên agent chỉ text ngang agent có chỉ mục (chênh ≤ 2,5 điểm, trong khoảng nhiễu một lần chạy); giá niêm yết t3 2,15 USD và t4 3,33 USD, cùng bậc với agent v3.

### 4.2 TLQA — hạng 2
- Bài: [arXiv 2506.21783](https://arxiv.org/abs/2506.21783), ICTIR 2025 (Padua, 18/7/2025). Mã và dữ liệu: [elixir-research-group/TLQA](https://github.com/elixir-research-group/TLQA) (Apache-2.0 cho mã). Kho: [Google Drive TLQA_corpus](https://drive.google.com/drive/folders/1KyYiQEYob5SkK3zyUCXoPRT19dANy2-a) (liên kết mở được, 1 file `title_to_infobox.json` khoảng 2,12 GB; chưa thử tải).
- Tiếng Anh ✔ (kho Wikipedia tiếng Anh bản 4/2024, mẫu câu tiếng Anh: "List all teams <subject> played for to this day." / "List all political positions <subject> held to this day."). Bài không có câu "tiếng Anh" tường minh.
- Quy mô ✔: 1.655 câu (trung bình 8,641 đáp án/câu); Political 881 (train 630, test 251), Sports 774 (train 528, test 246); **test 497**. Thêm hai tập sinh bằng GPT-4o: TLQA-TS 423, TLQA-TM 460. Kho khoảng 4,5 triệu bài Wikipedia có infobox (bài ghi đã phát hành).
- Bản ghi (đọc trực tiếp file test): `question`, `answers` (tên mục → chuỗi năm, ví dụ `"Blackburn Rovers F.C.": "1998-2000"`), `subject`, `wikidata_ID`, `aliases`; bản "golden evidence" thêm `wikipedia_title`, `evidence` (chuỗi infobox). Có "2007-present" và chuỗi năm lẻ.
- Baseline ✔ (Bảng 5, nguyên văn; P/R/F1/TO/TJ): **GPT-4o-mini** đóng sách: few-shot 0,625/0,451/0,501/0,595/0,533; kNN few-shot 0,620/0,487/0,525/0,610/0,550. Mở (BM25): 0,735/0,666/0,685/0,751/0,729. Golden evidence kNN few-shot: 0,937/0,950/0,934/0,960/0,949 (trần). Mistral v0.2 7b: đóng 0,558/0,257/0,330; BM25 0,746/0,547/0,607. Nhiệt độ 0,3. Bản model: bài ghi "GPT 4o-mini", "Mistral v0.2 7b"; mã gán `gpt-4o-mini-2024-07-18` nhưng bị ghi đè bởi `together_ai/meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo`, nên **bản model dùng cho Bảng 5 phải dựa vào bài, không suy từ mã**.
- Metric ✔: Precision/Recall/F1 trên thực thể khớp; Temporal Overlap = |Y_exp ∩ Y_gen| / |Y_exp|; Temporal Jaccard = |∩|/|∪| (Y là tập năm). **Mã chấm có** (`evaluation/evaluateResults.py`, đọc hết 31.028 ký tự): khớp ba bước (chuỗi con, fuzzy `token_set_ratio` > 90, MiniLM `all-MiniLM-L6-v2` cosine > 0,85). **Khác bài:** bài ghi "BERT token-level", mã dùng độ tương đồng cả chuỗi; regex chỉ nhận năm 4 chữ số nên "2007-present" thành năm 2007; mục không có đáp án sinh ra bị bỏ khỏi trung bình. Judge LLM không dùng để chấm (chỉ dùng lọc dữ liệu sinh TS/TM).
- Dữ liệu ✔ có điều kiện: tách train/test trong repo (`test_split_benchmark_v0.0.json` 376.725 byte, `..._golden_evidence.json` 1.175.115 byte, `benchmark_v0.0.json` 1.247.766 byte). **Không có kho văn bản trong repo**; chỉ có ánh xạ tiêu đề → infobox (Drive). Chạy RAG cần Chroma/Elasticsearch tự dựng.
- Giấy phép: Apache-2.0 (mã); giấy phép dữ liệu và nội dung Wikipedia **không nêu**.
- Còn thiếu: số liệu Bảng 7 (TS/TM) chỉ có bản tóm tắt `[T]`; chưa thử tải file Drive 2,12 GB.
- Hợp M2: chỉ list (kèm mốc), không có first/next/order ("sắp xếp chính xác thời gian nằm ngoài phạm vi").

### 4.3 TimE — hạng 3
- Bài: [arXiv 2505.12891](https://arxiv.org/abs/2505.12891) (NeurIPS 2025, Datasets & Benchmarks, spotlight; v4 8/10/2025). Dữ liệu: [HF SylvainWei/TIME](https://huggingface.co/datasets/SylvainWei/TIME) (một file `TIME_Newest.json` 1,11 GB), [HF TIME-Lite](https://huggingface.co/datasets/SylvainWei/TIME-Lite). Mã: [sylvain-wei/TIME](https://github.com/sylvain-wei/TIME).
- Tiếng Anh ✔ (HF: English). Quy mô ✔: **38.522** câu, 3 mức, 11 tác vụ con (Wiki 13.848, News 19.958, Dial 4.716); **TIME-Lite 943** câu kiểm tay (bài ghi 938/945/943 ở ba chỗ). HF có 104.951 dòng: do News lặp theo ba bộ truy xuất; phần dư không giải thích được từ các trang đã đọc.
- Tác vụ hợp M2: Order Compare ("which happened earlier?"), Order Reasoning ("the third position X held"), **Timeline** (sắp xếp 8 sự kiện theo thời gian), Duration Compare, Computation (khoảng cách thời gian), Co-temporality, Extract. Không có list, không có summary.
- Ngữ cảnh: Wiki khoảng 1.150–1.190 token và Dial khoảng 20.700 token **đưa thẳng vào prompt**; News là RAG (top-3 chunk, bộ truy xuất BM25/Vector BGE-M3/Hybrid). Ngữ cảnh Wiki là đoạn văn do DeepSeek-V3 viết lại từ sự kiện Wikidata; câu hỏi nhiều khi liên quan nhiều người trong cùng ngữ cảnh.
- Baseline ✔ (Bảng 2–4 nguyên văn, v4): ví dụ TimE-Wiki, Qwen2.5-72B-Instruct: Computation 41,37, Duration Compare 66,64, Order Compare 84,22, Order Reasoning 44,84, Timeline 4,08; QwQ-32B: 49,59 / 88,20 / 93,53 / 37,77 / 25,38. TIME-Lite-Wiki: o3-mini 49,17 / 92,86 / 93,33 / 52,62 / 33,33; GPT-4o 33,82 / 67,86 / 90,00 / 45,83 / 20,00. News (Hybrid, Qwen2.5-32B-Instruct) Timeline 25,92, BM25 27,54. Bản model: chỉ tên họ (`Qwen2.5-72B-Instruct`, `GPT-4o`, `OpenAI o3-mini`...), **không có bản/ngày của model API**; giải mã tham lam; bài đánh giá 24 model.
- Metric ✔: EM mức token cho Timeline, F1 mức token cho các câu tự do, F1 mức lựa chọn cho trắc nghiệm; **không dùng judge**. Mã chấm: `evaluation/eval.py` (167 dòng, đọc hết) gọi `utils.compute_score` (chưa đọc `utils.py`). **Prompt chấm không có trong repo** (README: "prompt templates referenced by eval.py are not included"); trong bài, Phụ lục C.4 chỉ đọc được bản tóm tắt `[T]`.
- Giấy phép: dữ liệu CC-BY-4.0 (HF + `LICENSE.txt`); mã: **không có LICENSE** (GitHub 404).
- Cẩn thận khi so: Timeline chấm EM nên hệ trả lời diễn giải sẽ được 0; câu counterfactual có đáp án "There is no answer"; hai trang dự án khác nhau (`sylvain-wei.github.io/TIME/` và `omni-time.github.io`).

### 4.4 TCELongBench — hạng 4
- Bài: [arXiv 2406.02472](https://arxiv.org/abs/2406.02472) (chỉ arXiv, 4/6/2024; không thấy nơi đăng). Mã: [Zhihan72/TCELongBench](https://github.com/Zhihan72/TCELongBench); dữ liệu: [Google Drive](https://drive.google.com/drive/folders/1sca15cVDE9zkersh2kT510HPwtgCakp6) (mở được, thấy tên và dung lượng).
- Tiếng Anh ◐: không có câu tường minh; prompt và ví dụ tiếng Anh, người gán nhãn "thành thạo đọc tiếng Anh". Kho tin từ GDELT (Mideast-TE), giấy phép kho **không nêu**.
- Quy mô ◐: 2.289 sự kiện phức hợp (TCE), trung bình 29,31 bài và 17,44 ngày mỗi TCE, 18.589 token mỗi TCE. QA: TLB-detail 61.053, **TLB-order 21.164** (test 2.967), TLB-forecast 6.604, tổng 88.821; split 1602/343/344 TCE. Kho: `TCE_News_Articles.json` (tải và đo 2026-12-02) có **274.795 bài**, 131,5 triệu từ (ước khoảng 171 triệu token); phần lớn (247.083 bài, `ce_id = -1` trong `map_md5_to_ce_date.csv`) không thuộc TCE nào. **340 TCE của tập test order có 15.059 bài, trung vị 33 bài/TCE** (ước khoảng 7–8 triệu token theo trung vị 387 từ/bài, chưa đếm token). Bài không nói rõ chỉ mục RAG có gồm các bài không thuộc TCE hay không. Mỗi câu chỉ cần kho của một TCE.
- TLB-order ✔ hợp O: "xếp hạng", ba lựa chọn là câu điểm chính có mốc, đáp án như `A,C,B`; CSV chỉ có cột `choices` và `ground_truth` (không có cột câu hỏi). Không có list/summary.
- Baseline ✔ (Bảng 3 nguyên văn): `gpt-4-128k` (trên mẫu 1.000 câu) TLB-detail 91,9; order Acc 29,6 / F1 45,0; forecast MCQ 72,0; `gpt-3.5-16k` 82,4; 19,5 / 33,9; 61,4. RAG 4k (top-3 chunk 512): gpt-3.5-4k Hybrid 84,0; Llama-2-13b-4k Hybrid 79,8. Bản model nguyên văn (Phụ lục B.1): `gpt-3.5-turbo-0613`, `gpt-3.5-turbo-1106`, `gpt-4-1106-preview`; sinh dữ liệu bằng `gpt-3.5-turbo-instruct`.
- Metric ✔ nêu rõ: Accuracy, F1 có trọng số, khoảng cách Levenshtein (order); BLEU, METEOR (dự báo mở); Acc_Doc/Acc_Date/Acc_Dates cho bộ truy xuất (công thức 1–3). Mã chấm/bộ truy xuất **không có** trong repo (chỉ có mã dựng dữ liệu).
- Giấy phép: **không có** (repo, bài, Drive đều không nêu).
- Điểm yếu đã ghi: dữ liệu sinh và kiểm bằng gpt-3.5 (cũng là baseline); **đính chính 2026-12-02:** 77,38% (tổng) và 71,11% (TLB-order) là độ chính xác của người khi *tự giải* câu hỏi (Phụ lục A.2, mục "Human Performance"), tức mức độ khó, không phải tỉ lệ nhãn sai; "88% quality" ở phần mở đầu là điểm trung bình các tiêu chí kiểm chất lượng, mẫu chỉ 84 câu từ 10 TCE; khi cắt bớt, mô hình ngữ cảnh dài luôn giữ bài ở mốc vàng; chỉ các TCE 2019.

### 4.5 MemoryAgentBench / EventQA — hạng 5
- Bài: [arXiv 2507.05257](https://arxiv.org/abs/2507.05257) (ICLR 2026, theo README). Dữ liệu: [HF ai-hyz/MemoryAgentBench](https://huggingface.co/datasets/ai-hyz/MemoryAgentBench) (MIT; 146 dòng, 76,6 MB; EventQA nằm trong split `Accurate_Retrieval` 22 dòng). Mã: [HUST-AI-HYZ/MemoryAgentBench](https://github.com/HUST-AI-HYZ/MemoryAgentBench) (MIT).
- EventQA: đọc tiểu thuyết rồi chọn sự kiện "kế tiếp" sau tối đa 5 sự kiện trước (6 lựa chọn: 1 đúng + 5 nhiễu `[T]`); 5 cuốn từ ∞Bench, 100 câu mỗi cuốn (500 câu `[T]`), ngữ cảnh khoảng 534K token. Tiếng Anh ✔.
- Baseline ✔ `[T]` (Bảng 3): GPT-4o 77,2; GPT-4o-mini 59,0; GPT-4.1-mini 82,6; BM25 74,6; Text-Embed-3-Large 70,0; HippoRAG-v2 67,6; MemoRAG 56,0; Mem0 37,5; Zep 42,5; MemGPT 26,2. Bản model: chỉ tên.
- Metric ✔: `substring_exact_match` (README); mã nằm ở `utils/eval_other_utils.py` (GitHub 503 hai lần, **chưa đọc hàm**). Không dùng judge cho EventQA.
- Hợp M2: chỉ "kế tiếp", trên truyện không có mốc ngày; số lượng câu có thể khác bản HF hiện tại (README ghi đã đổi cách lấy mẫu).

### 4.6 Timeline17 / Crisis / Entities — ĐÃ LOẠI (giữ chi tiết làm hồ sơ)
- Bài gốc bộ dữ liệu: [arXiv 2005.10107](https://arxiv.org/abs/2005.10107) (Ghalandari & Ifrim, ACL 2020). Repo và liên kết dữ liệu: [complementizer/news-tls](https://github.com/complementizer/news-tls) (mã MIT), [Google Drive dữ liệu](https://drive.google.com/drive/folders/1gDAF5QZyCWnF_hYKbxIzOyjT6MSkbQXu) (mở được: thư mục `crisis`, `entities`, `t17`). Metric: [smartschat/tilse](https://github.com/smartschat/tilse). Baseline LLM: [SUnSET 2507.21903](https://arxiv.org/abs/2507.21903), [NTS-CoT 2606.13171](https://arxiv.org/abs/2606.13171). Các bộ gốc: Tran et al. 2013 (T17), Tran et al. 2015 (Crisis); hai bài này chưa đọc.
- Quy mô ✔ (Bảng 2, trung bình mỗi tác vụ): T17 9 chủ đề, 19 dòng thời gian, khoảng 508 bài/chủ đề; Crisis 4 chủ đề, 22 dòng, khoảng 2.310 bài/chủ đề; Entities 47 chủ đề, 47 dòng, khoảng 959 bài/chủ đề, trải khoảng 12 năm (CNN Fast Facts làm gold, bài Guardian). Ngôn ngữ: **bài không nêu tường minh** (tin tức, Guardian).
- Đầu vào ✘ loại câu: tập bài + cụm từ khóa truy vấn (tiêu đề dòng thời gian); đầu ra là dòng thời gian ngày–tóm tắt. Chỉ hợp loại **summary**.
- Baseline ✔: bài 2020 (Bảng 4; AR1-F / AR2-F / Date-F1; nhãn Crisis/Entities suy từ thứ tự hàng): T17 Datewise 0,120/0,035/0,544, Clust 0,082/0,020/0,407; Crisis Datewise 0,089/0,026/0,295; Entities Datewise 0,057/0,017/0,205. LLM: SUnSET (Bảng 2, nguyên văn) Crisis `SUnSET Qwen72B` 0,129/0,047/0,389, `GPT-4o` 0,107/0,036/0,381; T17 `SUnSET Qwen72B` 0,136/0,044/0,576. NTS-CoT (Bảng 1) dùng Llama3-8B-Instruct: T17 0,116/0,032/0,541. Bản model API: không ghi.
- Metric ✔: AR-1/AR-2 (ROUGE căn theo ngày) và Date-F1 theo Martschat & Markert 2017, qua `tilse`; SUnSET dùng một phần `tilse`. Chưa xác nhận tên hàm nào ứng với AR-1/Date-F1 (trang tilse không có các chuỗi đó).
- Giấy phép dữ liệu: **không nêu** (README và LICENSE chỉ nói về mã MIT).
- Cần biết: số của SUnSET và NTS-CoT cho cùng "LLM-TLS" khác nhau (Crisis 0,111/0,036/0,326 so với 0,089/0,022/0,288), không so trực tiếp; LLM hay thêm lời khiến AR thấp hơn phương pháp trích xuất; dữ liệu có thể đã lọt vào dữ liệu huấn luyện LLM (DTELS nêu).

### 4.7 TimelineQA (Meta) — ĐÃ LOẠI (hồ sơ)
- Bài: [arXiv 2306.01069](https://arxiv.org/abs/2306.01069) (ACL Findings 2023; bài/trang arXiv không ghi nơi đăng). Mã: [facebookresearch/TimelineQA](https://github.com/facebookresearch/TimelineQA).
- Loại câu hợp M2: mẫu "When was the first/last time I X?", "Did I go to X before I went to Y?", "How many times did I X?", đáp án list/count/argmax/average. Nguyên văn Bảng 6: count 1.776, argmax 1.668, average 360, list 480 `[T]`.
- Quy mô ◐: 3.000 lifelog (1.000 mỗi mức thưa/vừa/dày), tổng 128.023.476 mục; multi-hop test 120 lifelog / 4.284 câu; atomic test 5.000 câu mỗi lifelog (600.000). Quá lớn nếu dùng hết; dùng một phần được.
- Dữ liệu ✘ ("tải được"): **không có bản dựng sẵn**; repo chỉ có mã sinh (`src/generateDB.py`, seed mặc định 12345, `-c sparse|medium|dense`) và vài CSV/mẫu (`data/multihop/{marriages,travel,travel_dining,travel_places_visited}-qa.csv`). Có tái sinh được hay không (tất định theo seed) **chưa kiểm**.
- Baseline: RAG-Token và RoBERTa (`deepset/roberta-base-squad2`) đọc + DPR; atomic EM/F1 (Bảng 4: RAG ZS 8,4/32,9; RAG OR 73,7/84,4; Extractive OR 83,3/94,8), multi-hop Tapex/BART accuracy; InstructGPT 175B trên 100 câu (`[T]`). Đều là model cũ; không có LLM hiện đại.
- Giấy phép: **CC BY-NC 4.0** (đọc `LICENSE` thô). Mã chấm: không thấy file đánh giá riêng (`multihopQA/multihopQA.py` chưa đọc).
- Kho tổng hợp theo mẫu ("mẫu cố định nên mô tả thiếu đa dạng").

### 4.8 ADQAB (TA-RAG) — ĐÃ LOẠI (hồ sơ)
- Bài: [arXiv 2507.22917](https://arxiv.org/abs/2507.22917) ("Reading Between the Timelines", chưa thấy nơi đăng). Mã/dữ liệu: [kwunhang/TA-RAG](https://github.com/kwunhang/TA-RAG) (CC BY-NC-SA 4.0).
- 525 câu **trắc nghiệm** về xu hướng giá cổ phiếu: Specific Time Period, Before/After (mốc năm/tháng), Time Range; 7 kiểu con × 75 câu. Kho: 27.037 tài liệu, 77.965 chunk (tin thật FNSPID 23.737 bài + tin tổng hợp 3.300 bài). Không có list/summary/first/next.
- Dữ liệu ✔: `DQABench/dqabench_MCQA.json` là file JSON thật (khoảng 918,5 KB, qua endpoint LFS), bản ghi có `question`, `choices` A–D, `correct_answer_key`. `C_final.jsonl` (kho) lớn hơn 10 MB, **không đọc được** (giới hạn dung lượng của công cụ). README trả 503 hai lần, nên **ngôn ngữ kho và giấy phép trong README chưa đọc**.
- Baseline ✔ (độ chính xác %, k = 5/10/20/50, `[T]`): BM25 36,72/55,09/65,79/79,39; Naive RAG 44,27/56,72/67,50/74,82; + Reranker 48,30/59,39/72,42/82,10; TA-RAG đầy đủ 71,73/84,84/88,23/88,00. Model: Llama3.3-70B-Instruct (sinh đáp án), Llama3.1-7B-Instruct (trích thời gian), nomic-embed-text-v1.5, bge-reranker-v2-m3; **model sinh đáp án của baseline không nêu**; mã chấm và judge: không có (độ chính xác chọn đáp án).

## 5. Đề xuất bộ chạy cho M2 (chờ người dùng chốt)

Còn 5 bài đạt. Đề xuất chạy **ba bộ**, giữ hai bộ dự phòng:

1. **ECT-QA (chính; phạm vi đã chốt 2026-12-03: chỉ Bảng III và IV của bài báo, câu cụ thể).** Bảng III: 656 câu trên 384 transcript; Bảng IV: 1.005 câu trên 480 transcript. Metric: Correct/Refusal/Incorrect, ROUGE-L, F1, chi phí index. Câu trừu tượng, Bảng IX và ablation đã bỏ (bài không công bố câu trả lời từng hệ). Ingest: prompt `ingest_extra_m2.md` + `postfilter.py` (mục 4.1g); lưu Neo4j (mỗi sự kiện một node, nối `[TIẾP_THEO]`). Việc còn lại: ingest 384 bài, dựng chỉ mục và profiler, judge từ phụ lục.
2. **TLQA (chính, list có mốc).** Wikipedia thật, đúng dạng "lịch sử một thực thể", baseline GPT-4o-mini, metric có Precision đi kèm Recall. Chỉ cần dựng kho cho các thực thể của 497 câu test (lấy từ `title_to_infobox.json`), không cần cả 4,5 triệu bài. Hạn chế: gold evidence chỉ là infobox.
3. **TimE-Lite (phụ, thứ tự/đầu-cuối).** 943 câu, rẻ; Order Compare, Order Reasoning, Timeline, Duration. Chấm EM/F1 không cần judge. Hạn chế: ngữ cảnh Wiki/Dial là văn bản tổng hợp đưa thẳng vào prompt; chỉ phần News (299 câu Lite) cần truy xuất.

Dự phòng, chưa nên chạy: **TCELongBench** (thứ tự, kho lớn 885 MB, dữ liệu sinh bằng gpt-3.5, chưa có mã chấm) và **EventQA** (chỉ "kế tiếp", trên tiểu thuyết không có mốc ngày; chỉ đáng thêm nếu muốn cùng nguồn với FactConsolidation của M3).

Loại câu `first_last_next` và `order_gap` trên kho thật có TimE (một phần) và TCELongBench (thứ tự); bốn loại của M2 chưa có bộ công bố nào gói đủ, nên bộ tự dựng `timeline_gold` vẫn cần.

## 6. Việc đã thử nhưng chưa xong (ghi để làm tiếp, không đoán)

- ECT-QA: mã judge và prompt phụ lục; nhãn các câu nhắc 2026; đếm chính xác số câu nhiều công ty; cấu trúc transcript 3–4 công ty ngành khác (mới kiểm Crocs). Đã xong 2026-12-02: mẫu bản ghi và 1.005 câu (HF).
- TLQA: tải thử `title_to_infobox.json` (2,12 GB) và số câu trong `TLQA-hard/`.
- TimE: đọc `utils.py` (hàm `compute_score`); bảng kết quả TIME-Lite đầy đủ (Phụ lục, chưa đọc nguyên văn); phần dư của 104.951 dòng.
- TCELongBench: mở ba thư mục `TLB_detail/`, `TLB_forecast/`, `TLB_order/` trong `generate_then_verify_paradigm/`; mở file CSV thật để xem cột.
- EventQA: đọc hàm `substring_exact_match`; số câu EventQA hiện có trong HF.
- ADQAB: README (503), ngôn ngữ kho, `C_final.jsonl`.
- TimelineQA: kiểm sinh lại có tất định không; mã chấm.
- Hai bài gốc T17/Crisis (Tran 2013, 2015); tên hàm tilse ứng với AR-1/Date-F1.
- Thấy trong kết quả tìm kiếm nhưng **chưa đọc** (chưa xét, không xếp hạng): TEMPO (2601.09523) và Chronos (2604.05096, đã xét ở M1), "RAG or Learning?" (ACL Findings 2026), ChunQiuTR (2604.06997, văn bản cổ tiếng Trung), "Do Retrieval Ranking Models Capture Event Order?" (2611.04343), TemporalWiki Drift (HF), PERMA (2603.16862), KnowMe-Bench (ACL 2026), LongMemEval (đã xét ở M3).

## 7. Danh sách liên kết

- ECT-QA / TG-RAG: https://arxiv.org/abs/2510.13590 · https://github.com/hanjiale/Temporal-GraphRAG · https://huggingface.co/datasets/austinmyc/ECT-QA
- TLQA: https://arxiv.org/abs/2506.21783 · https://github.com/elixir-research-group/TLQA · https://drive.google.com/drive/folders/1KyYiQEYob5SkK3zyUCXoPRT19dANy2-a
- TimE: https://arxiv.org/abs/2505.12891 · https://github.com/sylvain-wei/TIME · https://huggingface.co/datasets/SylvainWei/TIME · https://huggingface.co/datasets/SylvainWei/TIME-Lite
- TCELongBench: https://arxiv.org/abs/2406.02472 · https://github.com/Zhihan72/TCELongBench · https://drive.google.com/drive/folders/1sca15cVDE9zkersh2kT510HPwtgCakp6
- MemoryAgentBench: https://arxiv.org/abs/2507.05257 · https://github.com/HUST-AI-HYZ/MemoryAgentBench · https://huggingface.co/datasets/ai-hyz/MemoryAgentBench
- T17 / Crisis / Entities: https://arxiv.org/abs/2005.10107 · https://github.com/complementizer/news-tls · https://github.com/smartschat/tilse · https://arxiv.org/abs/2507.21903 · https://arxiv.org/abs/2606.13171
- TimelineQA: https://arxiv.org/abs/2306.01069 · https://github.com/facebookresearch/TimelineQA
- ADQAB / TA-RAG: https://arxiv.org/abs/2507.22917 · https://github.com/kwunhang/TA-RAG
- Loại: HistoryBankQA https://arxiv.org/abs/2509.12720 · QUEST https://arxiv.org/abs/2610.25733 và https://github.com/taolusi/QUEST · TimelineReasoner https://arxiv.org/abs/2605.12518 · TIM https://arxiv.org/abs/2506.21616 · DTELS https://arxiv.org/abs/2411.09297 và https://github.com/chenlong-clock/DTELS-Bench · TDBench https://arxiv.org/abs/2508.02045 và https://github.com/ssoy0701/tdbench · TimelineKGQA https://arxiv.org/abs/2501.04343 · ComplexTempQA https://arxiv.org/abs/2406.04866 · ChronoQA https://arxiv.org/abs/2508.12282 · TimeSET https://arxiv.org/abs/2403.00990 và https://github.com/kimihiroh/timeset · CrisisLTLSum https://arxiv.org/abs/2210.14190 và https://github.com/CrisisLTLSum/CrisisTimelines · TACTICAL https://github.com/hsuvas/tactical và https://huggingface.co/tacticalv2 · SemEval-2015 Task 4 http://alt.qcri.org/semeval2015/task4/
