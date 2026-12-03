# Ứng viên so sánh mới cho Cơ chế 1 (truy xuất tại mốc thời gian T)

Ngày ghi: 2026-12-01. Tìm cùng đợt với [`06_NEW_TEMPORAL_CONFLICT_CANDIDATES.md`](../conflict_resolution/06_NEW_TEMPORAL_CONFLICT_CANDIDATES.md) (Cơ chế 3).

> **Nguồn và độ tin cậy.** Mọi mục dưới đây do agent đọc qua công cụ tóm tắt (WebFetch dùng model nhỏ), nên số liệu và trích dẫn **cần đối chiếu bản gốc trước khi đưa vào luận văn**. Đánh dấu `[G]` = đọc từ nguồn gốc (arXiv HTML, README, HF card/API, GitHub API), `[S]` = chỉ snippet tìm kiếm. Không tải dữ liệu, không chạy code.

## 0. Tiêu chí (người dùng chốt 2026-12-01)

- Bắt buộc: phương pháp mô tả đủ rõ; model nêu tên + bản; cách chấm/metric rõ; dữ liệu công khai, đầy đủ, tải được; câu hỏi có **mốc T rõ**; **tiếng Anh**; kích thước vừa (kho dưới khoảng 5M token là tốt).
- Không bắt buộc: code công khai (bài không có code vẫn được xét nếu đủ các mục trên); prompt (người dùng tự tune).
- Loại sớm: dữ liệu không public hoặc không đầy đủ, không nêu model, chấm nhập nhằng, tiếng Trung/Đức/Pháp/Hàn, không có mốc T.
- Người dùng đã bỏ: **ChronoQA** (tiếng Trung), **FRESCO** (rerank, không có truy vấn "as-of", CC-BY-NC), **HoH** (không có mốc T), **TG-RAG/ECT-QA cho Cơ chế 1** (kho 1,58M token tài chính, đã dùng cho Cơ chế 2).

## 1. Kết luận: những bài còn lại sau khi kiểm

Không bài nào đạt trọn mọi mục. Xếp theo mức dùng được:

| # | Bài / bộ | Dùng cho | Vì sao còn | Thiếu gì |
|---|---|---|---|---|
| 1 | **DyG-RAG / TimeQA hard** (2507.13396) | Chính (đã chọn) | Kho 3.159 tài liệu, 2.613 câu, có mốc T, model rõ (Qwen2.5-14B-Instruct, theo issue #12), có baseline | Dữ liệu trên Drive chưa mở được; issue #13 báo lệch nhãn; baseline không có mã; metric nhập nhằng (mục 2) |
| 2 | **Chronos** (2604.05096) | Phụ | Dữ liệu tải được đầy đủ (MIT), mốc T rõ, model + nhiệt độ 0 rõ, chấm bằng luật | Kho chỉ 513 bộ tứ, vừa gọn một context; không có khoảng hiệu lực (mục 3) |
| 3 | **TNP / TS-Retriever** (CIKM 2024) và **TMRL** (2601.05549) | Phụ (chỉ truy xuất) | Có train/dev/test, kho khoảng 1.000 passage, mốc T rõ, nDCG/Recall định nghĩa | Một miền (giải Nobel); bài CIKM gốc chưa đọc; repo không có license (mục 4) |
**Đã loại thêm (người dùng 2026-12-01: "không nêu model hoặc không phát hành dữ liệu là loại yếu, loại hết"):** TEMPS (không phát hành lại dữ liệu, mục 5), Temporal Wiki + Unified Clark (không nêu embedding, số câu, split; mục 6), TA-RAG (model "7B" mơ hồ, dữ liệu Git LFS chưa xác nhận, phải tự dựng phần tin thật; mục 7). Các mục 5–7 giữ lại làm hồ sơ.

**Gợi ý:** giữ DyG-RAG/TimeQA làm chính. Chronos làm bộ phụ vì rõ và rẻ. TNP/TS-Retriever chỉ nếu muốn thêm một bộ đo truy xuất thuần (mục 4).

## 2. DyG-RAG / TimeQA hard: vấn đề đã biết

Nguồn: arXiv 2507.13396 [G], repo `RingBDStack/DyG-RAG` (issue, commit, `reproduce/`) [G]. Xếp theo mức nghiêm trọng đối với việc chạy lại và so công bằng.

1. **Dữ liệu có thể lệch nhãn** (issue #13, mở từ 2026-01-08, chưa ai trả lời). Người báo nêu ID 3047–3077: câu hỏi về một người nhưng chunk bằng chứng nói về người khác. Chưa biết tỉ lệ. Cần tự đối chiếu `Question.json` với `Corpus.json` trước khi chạy.
2. **Dữ liệu là bản tác giả tự xử lý**, không phải TimeQA gốc: gộp ngữ cảnh thành kho chung, khử trùng, lọc câu mơ hồ, gán lại ID (`reproduce/README.md`). Chính README cảnh báo không so trực tiếp được với benchmark chưa lọc.
3. **Baseline không có mã** (issue #15, mở từ 2026-02-17, chưa ai trả lời). `reproduce/` chỉ có `README.md`, `complextr.py`, `tempreason.py`, `timeqa.py`. Số baseline trong Bảng 3 không tái lập được độc lập; nếu đặt cạnh số của mình phải ghi là số copy.
4. **Metric nhập nhằng.** Bài ghi Accuracy và Recall theo token, không có công thức. README và issue #10 nói F1 + exact match. `timeqa.py` gọi `graphrag.evaluate.run_evaluation` (mã lấy từ JayLZhou/GraphRAG) và không xuất Recall. Cần đọc `graphrag/evaluate.py` trước.
5. **Mã dễ hỏng khi chạy không giám sát:** thiếu biến môi trường (`VLLM_BASE_URL`, `QWEN_BEST`, `LOCAL_BGE_PATH`) thì gọi `input()` và treo; `insert` lỗi vẫn truy vấn tiếp trên đồ thị dở dang; `processed_docs=0` gây `ZeroDivisionError`; khóa cache chỉ gồm model + messages; kết quả ghi theo thứ tự hoàn thành; mỗi tài liệu bị chèn dòng `Document ID`.
6. **Nhiệt độ và max_tokens không nêu** (bài lẫn mã), dùng mặc định vLLM.
7. **Model:** bài ghi "Qwen2.5-14B"; tác giả trả lời ở issue #12 (2025-12-09) là `Qwen/Qwen2.5-14B-Instruct` chạy vLLM, NER là `dslim/bert-base-NER`. `examples/` lại dùng gpt-4o-mini/gpt-3.5/gpt-4o.
8. **Repo gần như ngừng bảo trì:** commit cuối 2025-08-28; 3 issue mới nhất không được trả lời. Bài chỉ có v1, không có OpenReview.
9. **Drive:** chỉ thấy 3 thư mục ngoài cùng (`ComplexTR`, `TempReason`, `TimeQA`); chưa mở được bên trong nên chưa xác nhận có `Corpus.json` và `Question.json`.
10. **Số liệu khác nhau giữa các nguồn:** ComplexTR 312 câu (DyG-RAG) so với 329 (IA-RAG).
11. **Không có bài nào tái lập độc lập.** IA-RAG chỉ copy số (trùng khít Bảng 3).

Kết luận của agent: giữ làm đối thủ có điều kiện (kiểm dữ liệu, chốt metric từ mã, coi số baseline là số copy). Nếu dữ liệu hỏng nặng, chỉ so với số công bố và ghi chú rõ.

### Bảng số (Accuracy / Recall %, in lại từ IA-RAG, 2606.06044)

IA-RAG chưa có code. Số DyG-RAG ở đây trùng Bảng 3 của DyG-RAG nên nhiều khả năng là copy, không phải chạy lại.

| Phương pháp | TimeQA | TempReason | ComplexTR |
|---|---|---|---|
| IA-RAG | **61,72 / 69,25** | 80,21 / 89,64 | **65,95 / 77,42** |
| DyG-RAG | 58,78 / 67,02 | **84,75 / 91,47** | 55,62 / 69,88 |
| Vanilla RAG | 56,33 / 64,98 | 70,96 / 82,53 | 55,01 / 68,68 |

(Vanilla RAG TimeQA trong DyG-RAG là 37,58 / 44,14; hai bài dùng cấu hình Vanilla khác nhau, chưa rõ vì sao.)

## 3. Chronos (arXiv 2604.05096, Findings ACL 2026) [G]

- **Dữ liệu:** HF `windszzlang/Chronos`, public, không gated, **license MIT**, 7 file tổng khoảng 0,7 MB: `knowledge.jsonl` (78 KB), `h_qa`, `c1_qa`, `c2_qa`, `c3_qa`, `cs_qa`. Không có train/dev/test; mỗi file là một tác vụ, toàn bộ dùng để đánh giá. Repo GitHub không có thư mục `data/` và không có lệnh tải. Thẻ HF ghi tên trường `ssource`/`tsource` ở C2/C3 (nhiều khả năng lỗi thẻ).
- **Kho:** 513 bộ tứ `(subject, relation, object, timestamp)`, 2024-01-01 đến 2025-10-31, 10 miền, tiếng Anh, trích từ Wikipedia bằng LLM (không nêu model) rồi kiểm tay. Timestamp là một ngày quan sát, không có start/end.
- **Câu hỏi có mốc T tường minh** (nguyên văn do agent đọc từ HF):
  - H (111): "Who was President of the United States on January 1, 2019?"
  - C1 (513, một mốc): "Who held the position of President of the United States on 2024-02-12?"
  - C2 (218, nhiều mốc của một thực thể); C3 (59, nhiều thực thể + mốc): "On 2024-10-01, who were the Prime Minister of Japan and the President of South Korea?"
  - CS (817): TruthfulQA MC1, không phụ thuộc thời gian.
  - Số 111/513/218/59/817 khớp thẻ HF và bài; agent tự đếm khớp ở knowledge, H, C2, C3 (C1, CS chưa đếm).
- **Phương pháp:** LLM tách thực thể + viết lại câu hỏi bỏ thời gian + rút cửa sổ `[t_s, t_e]`; lấy 20 ứng viên theo cosine rồi xếp lại `Score = 0,75·sim + 0,25·exp(−Δ/τ)`, τ = 180 ngày, mỗi thực thể top-4 (Δ = 0 nếu trong cửa sổ, ngược lại là khoảng cách ngày tới biên gần nhất); LLM tự tái dựng lịch sử trong cửa sổ; "Event Evolution Graph" thực chất là hai view văn bản có sắp thứ tự (theo thời gian, theo chủ thể); trả lời chuỗi suy luận; tự phản chiếu (retrieve hoặc augment).
- **Model:** GPT-4o (`gpt-4o-2024-11-20`), Claude (`claude-3-haiku-20240307`), Llama-3.1-8B-Instruct; nhiệt độ 0; embedding `all-mpnet-base-v2`; A800 80 GB cho ROME/MEMIT/WISE/LoRA. `max_tokens` không nêu.
- **Baseline:** direct, vanilla RAG (top-4, chỉ similarity, timestamp nằm trong text), ReAct RAG (tối đa 3 bước), ROME, MEMIT, WISE, LoRA.
- **Chấm:** `utils.py` (`evaluate_qa_exact_match`): tách theo dấu phẩy, chuẩn hóa (lowercase, bỏ ngoặc, bỏ dấu câu), so hai tập, trả tỉ lệ khớp. Không có LLM judge. Mẫu số của điểm một phần (C2, C3) chưa rõ; cần đọc mã.
- **Số chính (EM tổng, Llama / Claude / GPT-4o):** Direct 21,17 / 27,02 / 30,34; Vanilla RAG 38,68 / 48,56 / 47,48; ReAct RAG 39,65 / 56,94 / 54,53; Chronos 63,64 / 73,06 / 73,86.
- **Prompt:** Phụ lục G (Hình 4–10) không trích được từ HTML; trong repo các prompt nằm inline trong `chronos.py` và `baselines/rag.py`.
- **Hạn chế:**
  1. Kho 513 bộ tứ (khoảng 10–15K token, ước của agent), vừa một context, nên truy xuất ít phân biệt được hệ.
  2. Mốc rời, không có khoảng hiệu lực: không thử được cơ chế đóng `end_time`.
  3. Ngày sau T chỉ bị phạt mềm, không lọc cứng: khác bất biến chặn rò rỉ tương lai của đồ án.
  4. Câu hỏi chủ yếu "ai giữ chức X tại ngày T", đáp án ngắn, template hóa.
  5. `chronos.py` gắn cứng Claude-3-haiku; GPT-4o-2024-11-20 và Claude-3-haiku có thể đã ngừng cung cấp.
  6. α và τ chọn qua "validation" nhưng không có split validation được mô tả; Eq.10 lệch chỉ số.

## 4. TNP / TS-Retriever (CIKM 2024) và TMRL (arXiv 2601.05549) [G một phần]

- **Danh tính bài CIKM** ("Time-sensitive Retrieval-Augmented Generation for Question Answering", doi 10.1145/3627673.3679800): đối chiếu qua README repo `suzhou-22/TS-Retriever` [G] và danh sách bài [S]; **chưa đọc bản gốc**.
- **Dữ liệu TNP (Temporal Nobel Prize)** (số liệu lấy từ Phụ lục E của TMRL): test 989 doc, 3.244 câu positive, 13.110 qrels; train 8.060 doc, 23.388 query positive + 23.388 negative; dev 165 doc, 468 positive + 468 negative. TMRL thêm bản augmented do Qwen3-4B-Thinking-2507 sinh (train 5.922 doc, 64.564 positive; dev 306 doc); chưa rõ bản này có được phát hành không.
- **Nơi lấy:** `evaluation/data/nobel_prize/` trong `suzhou-22/TS-Retriever` (`doc.json` 325 KB, `query.json` 4,8 MB; train ở `train/dataset/sft/`). Repo không có license.
- **Mốc T:** có và rõ. Ví dụ: "Who won the Nobel Prize in Chemistry between 1910 and 1911?" (đáp án Otto Wallach, Marie Curie).
- **TMRL:** thêm subspace thời gian vào embedding Matryoshka. 6 encoder (contriever, gte-base, nomic-embed-text-v1.5, gte-base-en-v1.5, bge-base-en-v1.5, bge-m3); LLM RAG Qwen3-8B (thử thêm Qwen3-32B, DeepSeek-R1-Distill-Qwen-32B, Llama-3.3-70B-Instruct). Metric nDCG@10, Recall@100 (truy xuất), F1 (RAG). Số: TNP, contriever, zero-shot nDCG@10 21,50 lên 68,4 với TMRL; TimeQA contriever 768 chiều nDCG@10 49,0. Kho TimeQA của TMRL: 4.926 doc, 109.182 passage (suy từ bảng bị lệch cột), dựng từ enwiki-20211220. Code: `LouisDo2108/TMRL` (chưa kiểm).
- **Hạn chế:** một miền (Nobel); tập trung truy xuất, không phải RAG đầy đủ; license không nêu.

## 5. TEMPS (arXiv 2609.28048) [G một phần]

- **Phương pháp:** thêm nhánh thời gian vào retriever ngữ nghĩa đông lạnh. Biểu thức thời gian quy về khoảng, khớp moment thành Gaussian, huấn luyện encoder có điều kiện ngày neo, không cần nhãn thời gian thủ công. Điểm cuối hợp nhất điểm thời gian và ngữ nghĩa, α chọn trên validation. Code MIT `aldebaran-care/TEMPS`; trọng số HF `aldebaran-research/temps`.
- **Dữ liệu:** README ghi **benchmark không được phát hành lại**; phải tải bản gốc (TimeQA, TempReason, TS-Retriever) về `data/evaluation/` rồi chạy script dựng. Split ngẫu nhiên 20% val / 80% test, seed 42, danh sách trong `splits/`. TimeQA 887 query (177 val, 710 test); TS-Retriever 3.244 query (649 / 2.595); TempReason 9.397 query (1.879 / 7.518; bảng bị cắt).
- **Mốc T:** có. Ví dụ: "Who was the Director-General of the World Health Organization between 2006 and 2017?".
- **Model:** all-MiniLM-L6-v2, all-mpnet-base-v2, e5-base-v2, bge-large-en-v1.5, SFR-Embedding-Mistral, TSContriever; generator Qwen2.5-7B-Instruct. Metric truy xuất MRR, NDCG@5, Recall@5, Precision@5; RAG: EM, F1, containment.
- **Số chính:** TimeQA, E5: MRR 0,3334 lên 0,5339; RAG TimeQA: EM 0,2915 lên 0,3845, F1 0,3644 lên 0,4665.
- **Hạn chế:** trên TempReason, TEMPS **làm giảm** Recall@5 ở cả 4 backbone; kho TimeQA ở đây chỉ gồm 72–127 passage ứng viên của một bài Wikipedia cho mỗi câu, không phải kho chung.

## 6. Temporal Wiki + Unified Clark (arXiv 2506.07270) [G]

- **Dữ liệu:** `atahanoezer/TQA` (MIT, 878 file json). Temporal Wiki dựa trên TempLAMA và snapshot Wikipedia qua Wikidata API. Unified Clark mở rộng ERASE (Li et al., 2024a), lấy qua bài đó. Mẫu: câu cloze "_X_ is the head of the government of Molenbeek-Saint-Jean." kèm `date` và đáp án Wikidata. Mốc T có (vd "What team did LeBron James play for in 2014?").
- **Model:** Llama 3.1 70B, Llama 3 8B, Mistral 7B Instruct v2, Qwen-2 72B, GPT-4o, GPT-4o Mini. Embedding không nêu tên (chỉ nói 512 chiều). Metric: accuracy do LLM chấm (đồng thuận Llama 3.1 70B và Qwen-2 72B); RAG baseline chunk 500 ký tự, overlap 50, top-12.
- **Số chính:** Unified Clark, GPT-4o Mini: ICL 0,47, RAG 0,48, KO (đề xuất) 0,69; Llama 3.1 70B: ICL 0,43, RAG 0,68, KO 0,76.
- **Thiếu:** số câu, số tài liệu, token, split đều không nêu; bảng 2 có cột mơ hồ nên không trích số; bài tự mâu thuẫn "Qwen 3.1 70B" so với Qwen-2 72B. Unified Clark đầu vào thường trên 8.000 token.

## 7. TA-RAG / ADQAB (arXiv 2507.22917) [G]

- **Câu hỏi:** 525 câu trắc nghiệm 4 lựa chọn, 7 loại × 75: một năm, trước/sau một năm, trước/sau một tháng, khoảng năm, khoảng tháng. **Chỉ hỏi xu hướng giá cổ phiếu** của 25 mã. Ví dụ: "What was the predominant stock price trend for GAMMA Innovations before 2020?". Có mốc/khoảng T nhưng không có kiểu "tại T giá trị là gì". Câu thật nằm trong `DQABench/dqabench_MCQA.json` (khoảng 940 KB), chưa đọc.
- **Kho `C_final`:** 27.037 tài liệu (khoảng 20M từ, tôi tự tính 27.037 × 761), 77.965 chunk ≤ 2.048 token, không chồng. 23.737 tin thật từ FNSPID (Nasdaq 2012–2022), lọc bằng SpaCy NER + Llama-3.1-7B-Instruct; 3.300 bài tổng hợp do Llama-3.3-70B viết từ dữ liệu giá. Repo chỉ có metadata CSV cho phần tin thật, nên có thể phải tự dựng từ FNSPID.
- **Tải:** `C_final.jsonl` là Git LFS pointer (chưa xác nhận kích thước thật). Paper CC BY-NC-SA 4.0 (phi thương mại); LICENSE repo chưa đọc; FNSPID có thể có ràng buộc riêng.
- **Chia tập:** không có train/dev/test; 525 câu chỉ để đánh giá. 20% mẫu được người duyệt, 94% đạt.
- **Model:** Llama-3.1-**7B**-Instruct (trích thời gian; Llama 3.1 không có bản 7B, có thể là 8B), Llama-3.3-70B-Instruct (tách câu hỏi, trả lời, tạo distractor), InternVL3-78B (sinh câu từ đồ thị giá), nomic-embed-text-v1.5, bge-reranker-v2-m3. Không nêu nhiệt độ, API hay local.
- **Phương pháp:** LLM gán khoảng sự kiện cho chunk; tách câu hỏi thành lõi trung tính + khoảng thời gian; embedding giả định theo các mốc; interval tree lọc chunk giao khoảng; xếp hạng; sắp lại theo thời gian.
- **Số chính (accuracy %, k = 5 / 10 / 20 / 50):** BM25 36,72 / 55,09 / 65,79 / 79,39; Naive RAG 44,27 / 56,72 / 67,50 / 74,82; Naive RAG + Reranker 48,30 / 59,39 / 72,42 / 82,10; TA-RAG đầy đủ 71,73 / 84,84 / 88,23 / 88,00.
- **Cảnh báo:** ablation ở k = 50 cho thấy bỏ các thành phần thời gian vẫn đạt bằng hoặc cao hơn bản đầy đủ; lợi thế chủ yếu ở k nhỏ. Reranker làm TA-RAG kém đi khoảng 13 điểm ở k = 10. Cách parse đáp án không công bố. Mỗi cấu hình chạy 5 lần (khác quy tắc một lần của đồ án).

## 8. Bị loại (một dòng, lý do đã kiểm)

| Bài | Lý do |
|---|---|
| **HoH** (2503.04800) | Câu hỏi không có mốc T ("Who is the current Master of the Horse?"; metadata thời gian chỉ ở snapshot). Kho 219.463 tài liệu không được xác nhận phát hành (HF chỉ có QA + evidence, 1 file parquet 29 MB, 1 split `train`). Số lượng không nhất quán: 96.124 (bài), 111.972 (HF), 101.253 (cộng Table 8). Judge Llama-3.1-70B không công bố prompt hay cỡ mẫu kiểm định. Không có train/test cho bộ QA |
| **ChronoQA** (2508.12282) | Tiếng Trung; kho hơn 300.000 bài; bài không nêu tên embedding (người dùng bỏ) |
| **FRESCO** (2604.14227) | Benchmark rerank; dữ liệu phải tự sinh; CC-BY-NC; không có truy vấn "as-of" (người dùng bỏ) |
| **TG-RAG / ECT-QA** (2510.13590) | Đã dùng cho Cơ chế 2; kho tài chính 1,58M token (người dùng thấy lớn) |
| **IA-RAG** (2606.06044) | Phương pháp và số rõ, nhưng repo ghi "Code will be released soon" và không có link dữ liệu; dữ liệu lấy từ DyG-RAG. Giữ làm nguồn số đối chiếu, không phải đối thủ chạy lại |
| **MRAG / TempRAGEval** (2412.15540) | Rất sát Cơ chế 1 nhưng kho là cả dump Wikipedia 12/2021 (33,1M chunk), link dữ liệu trong bài là placeholder. Đã bỏ từ 2026-11-30 |
| **VersionRAG / VersionQA** (2510.08109) | Dữ liệu đầy đủ (HF `VersionRAG/VersionQA-Software`: 882 phiên bản, khoảng 5,29M token, 869 câu; Legal: 355 phiên bản, 547 câu) nhưng bài nói "time is not modeled": truy vấn theo mã phiên bản, không theo ngày. Chỉ cân nhắc nếu chấp nhận phiên bản thay cho mốc T |
| **TIDE** (2608.08512) | Kho là PDF hải quan Bangladesh trộn Bangla và Anh (37,9% từ tiếng Anh); HF chỉ có 3.050 câu, không kèm kho; license mâu thuẫn; chấm bằng hội đồng 3 judge |
| **TimelyRAG** (2609.11572) | TimelyQABench 12.000 câu tiếng Hàn; split không rõ |
| **T-GRAG / Time-LongQA** (2508.01680) | 2.292 câu từ báo cáo thường niên Audi 2012–2023; repo chỉ có file QA, không đóng gói kho; không nêu embedding; ví dụ không phải một mốc T |
| **Evaluating Answer Reranking** (2503.04972) | Kho NYT Annotated Corpus 1,19M passage (cần license riêng); reader "BERT" không nêu bản; không code, không split |
| **TempRetriever** (2502.21024) | 19,85M passage NYT; code và dữ liệu "sau khi bài được nhận", không có link |
| **Chronofy** (2607.20560) | Không có link code/dữ liệu; chỉ nêu Gemini 2.5 Flash; dùng 897 câu TimE-Lite News của bài khác |
| **OKBench** (2511.08598) | Chỉ đọc abstract; tin tức tự sinh hằng ngày; không có link dữ liệu, không có mốc T |
| **TCAR-Gen** (2606.00029) | 160 câu; kho Victorian Crime Diaries không công bố; không mốc T rõ |
| **STAR-RAG** (2510.16715) | Dữ liệu là đồ thị tri thức thời gian (CronQuestion, ICEWS), không phải văn bản; không code |
| **TimeR4** (EMNLP 2024) [S] | Dữ liệu TKGQA (MultiTQ), không phải kho văn bản |
| **E2RAG / ChronoQA bản truyện** (2506.05939) | Nhất quán nhân quả trong truyện, không phải mốc thời gian; không có mã |
| **DeFuzzRAG / TempFuzz-QA** (AAAI 2026) [S] | Trang toàn văn bị chặn; không tìm thấy số câu, link tải hay model |
| **LiveSearchBench, DailyQA** | Dùng web sống, không có kho cố định, không tái hiện được |
| **Temporal Misgrounding in Legal RAG** (2608.09393) [S] | Tiếng Pháp; số câu mâu thuẫn (209 so với 35) |
| **"Asking For An Old Friend"** (2605.23497) | Luật Đức; kho lấy từ buzer.de nhưng không đóng gói |
| **Survey 2505.20243, "Time-sensitive RAG" CIKM** | Survey không chạy lại được; bài CIKM chuyển sang mục 4 |

## 9. Điều chưa kiểm

- Drive của DyG-RAG chưa mở (xem file `TimeQA`, đối chiếu ID với `dataset/full_dataset/C/test.hard.jsonl`, đếm 3.159 tài liệu).
- Chronos: chưa đọc `utils.py`, `chronos.py`, `llm_api.py` nguyên văn (mẫu số điểm một phần, `max_tokens`); chưa đếm C1 và CS.
- Bài CIKM gốc (TS-Retriever), TMRL repo, PDF AAAI của DeFuzzRAG.
- License dữ liệu của TimeQA, TempReason, ComplexTR, TNP (bộ gốc).
- Chưa tìm riêng FreshQA, StreamingQA, SituatedQA độc lập.

## 10. Nguồn

- DyG-RAG: https://arxiv.org/abs/2507.13396, https://github.com/RingBDStack/DyG-RAG (issue #10, #12, #13, #14, #15), `reproduce/README.md`.
- IA-RAG: https://arxiv.org/abs/2606.06044. Chronos: https://arxiv.org/abs/2604.05096, https://github.com/hbing-l/chronos, https://huggingface.co/datasets/windszzlang/Chronos.
- TMRL: https://arxiv.org/abs/2601.05549. TS-Retriever: https://github.com/suzhou-22/TS-Retriever. TEMPS: https://arxiv.org/abs/2609.28048, https://github.com/aldebaran-care/TEMPS.
- Temporal Wiki + Unified Clark: https://arxiv.org/abs/2506.07270, https://github.com/atahanoezer/TQA. TA-RAG: https://arxiv.org/abs/2507.22917, https://github.com/kwunhang/TA-RAG.
- HoH: https://arxiv.org/abs/2503.04800, https://huggingface.co/datasets/russwest404/HoH-QAs. VersionRAG: https://arxiv.org/abs/2510.08109.

---

## 11. Cập nhật 2026-12-01 (sau khi người dùng nới tiêu chí: không cần code)

**Chuyển IA-RAG lên mục đạt.** Tiêu chí mới không cần code; IA-RAG có phương pháp rõ, model rõ (Qwen2.5-14B-Instruct, BGE-M3), metric (Accuracy/Recall theo token), dùng chung dữ liệu của DyG-RAG. Dòng "IA-RAG" ở mục 8 (loại vì repo) **không còn hiệu lực**. Hạn chế còn lại: bài không nêu top-k và prompt cho baseline, số Vanilla RAG lệch với DyG-RAG (bảng 11.2), ComplexTR 329 câu (IA-RAG) so với 312 (DyG-RAG), không giải thích.

### 11.1. Vanilla RAG là gì
Baseline đơn giản nhất của cả hai bài: cắt kho thành chunk 1.200 token (chồng 64), embed bằng BGE-M3, lấy top-k chunk giống câu hỏi nhất rồi đưa LLM trả lời. Không đồ thị, không xử lý thời gian. Cả DyG-RAG lẫn IA-RAG dùng nó làm mốc so sánh.

### 11.2. Bảng IA-RAG (Table 2, Accuracy / Recall %, in đậm số lớn nhất mỗi cột)

Nguồn: https://arxiv.org/html/2606.06044 [G, qua công cụ tóm tắt]. "Trùng" = số giống từng chữ số với DyG-RAG nên gần như chắc chắn copy (bài không nói rõ). Cột cơ chế: các dòng đánh dấu † là **từ kiến thức chung, chưa kiểm theo bài**.

| Hệ | Cơ chế (một dòng) | TimeQA | TempReason | ComplexTR | Nguồn số |
|---|---|---|---|---|---|
| Vanilla RAG | Dense retrieval trên chunk, top-k vào LLM (bài IA-RAG: "Dense retrieval over vectorized document chunks") | 56,33 / 64,98 | 70,96 / 82,53 | 55,01 / 68,68 | **Khác** DyG-RAG (37,58 / 44,14; 52,01 / 64,38; 42,55 / 51,46), không giải thích |
| GraphRAG-L † | Đồ thị thực thể từ LLM; chế độ local: tìm theo thực thể và hàng xóm | 40,26 / 46,28 | 56,11 / 67,55 | 43,16 / 54,29 | Trùng |
| GraphRAG-G † | Cùng đồ thị; chế độ global: tóm tắt theo cộng đồng | 10,10 / 13,83 | 8,81 / 11,34 | 20,97 / 30,81 | Trùng |
| LightRAG-L † | Đồ thị thực thể-quan hệ nhẹ; local: tìm theo thực thể | 34,94 / 39,89 | 54,23 / 66,82 | 41,03 / 49,46 | Trùng |
| LightRAG-G † | global: tìm theo quan hệ/chủ đề | 6,66 / 8,12 | 13,54 / 15,27 | 12,46 / 13,56 | Trùng |
| LightRAG-H † | hybrid: kết hợp local và global | 36,36 / 43,06 | 50,01 / 62,95 | 42,68 / 53,59 | Trùng |
| HippoRAG † | Đồ thị tri thức + Personalized PageRank để lan truyền từ thực thể trong câu hỏi | 39,99 / 45,39 | 69,80 / 80,54 | 44,68 / 55,28 | Trùng |
| E2GraphRAG † | GraphRAG nhẹ: đồ thị thực thể-chunk, ít lệnh gọi LLM lúc index | 40,48 / 50,19 | 61,29 / 73,58 | 38,29 / 54,99 | Trùng |
| T-GRAG † | RAG đồ thị có yếu tố thời gian (bài Time-LongQA, 2508.01680) | 29,89 / 34,21 | 55,42 / 65,32 | 27,66 / 34,78 | Mới |
| TG-RAG | Đồ thị hai tầng: quan hệ gắn mốc + cây thời gian phân cấp có tóm tắt (đã đọc, mục Cơ chế 2) | 47,80 / 56,09 | 30,91 / 38,47 | 50,15 / 63,54 | Mới, **tác giả IA-RAG tự chạy lại** (Phụ lục G; loại node timestamp UNKNOWN ở TempReason; họ cho rằng TG-RAG yếu do "limited robustness of its graph construction strategy") |
| TA-RAG | LLM gán khoảng thời gian cho chunk; lọc chunk theo giao khoảng bằng interval tree; embedding giả định theo mốc (mục 7) | 42,25 / 48,92 | 58,66 / 67,97 | 29,26 / 37,22 | Mới |
| DyG-RAG | Viết lại chunk thành sự kiện có mốc, dựng đồ thị sự kiện, tìm trên sự kiện rồi quay về chunk (mục 11.4) | 58,78 / 67,02 | **84,75 / 91,47** | 55,62 / 69,88 | Trùng |
| IA-RAG | Sự kiện có khoảng [start, end] + cờ mờ, nối bằng quan hệ khoảng Allen, siết biên, rừng chủ đề (mục 11.5) | **61,72 / 69,25** | 80,21 / 89,64 | **65,95 / 77,42** | Của họ |

Hơn nhất so với baseline tốt nhất khác: TimeQA +2,94 Acc / +2,23 Recall; ComplexTR +10,33 / +7,54; TempReason **thua** DyG-RAG (80,21 so với 84,75).
Top-k của các baseline: bài không nêu cho baseline nào (K1 = 10 cho TimeQA/ComplexTR, 20 cho TempReason, K2 = 20 chỉ là của IA-RAG).

**Ablation IA-RAG** (Accuracy trên TimeQA / TempReason / ComplexTR; đầy đủ 61,72 / 80,21 / 65,95): bỏ đại số khoảng 57,90 / 77,41 / 61,70; bỏ siết biên 60,81 / 79,66 / 63,52; bỏ phân cấp 60,47 / 78,98 / 62,31; duyệt đồ thị với tất cả 60,54 / 77,49 / 62,91; chỉ top-5 61,50 / 78,30 / 63,22.

### 11.3. Metric của hai bài
Chỉ **Accuracy** và **Recall**, tính bằng độ trùng token giữa câu trả lời dự đoán và đáp án chuẩn ("computed based on the overlap between the predicted answers and the gold-standard answer", theo giao thức token-level của Zhou et al. 2025). Không có công thức, không F1, không EM, không LLM judge, không đo thời gian chạy (IA-RAG chỉ có Hình 3 vẽ Accuracy theo token đầu vào và độ phức tạp tiệm cận ở Phụ lục C).

### 11.4. DyG-RAG: vector hay đồ thị? Cả hai
- **Index:** LLM viết lại mỗi chunk thành các sự kiện (`sentence`, `context`, `time`), mỗi sự kiện **một mốc**; NER (`dslim/bert-base-NER`) lấy thực thể; dựng đồ thị sự kiện (NetworkX) với cạnh nối sự kiện cùng thực thể và gần nhau về thời gian; vector (NanoVectorDB) cho sự kiện.
- **Truy vấn:** tìm các sự kiện giống câu hỏi bằng vector, mở rộng qua đồ thị, rerank bằng TinyBERT, rồi quay về chunk gốc qua `source_id`; đầu vào LLM cắt ở 16.384 token. Không lọc cứng theo thời gian (chỉ chấm điểm).
- (Theo ghi chú đọc bài ở `01_DyG_RAG_TimeQA.md` mục 4 và `02_REPRODUCIBLE_METHODS.md` mục 1.2.)

### 11.5. IA-RAG: vector hay đồ thị? Cả hai
- **Vector:** cosine dùng khi khử trùng sự kiện (ngưỡng 0,8), khi quyết định nối cạnh (cosine > 0,8), và khi truy vấn (top-K1 nút tóm tắt + top-20 sự kiện theo độ giống).
- **Đồ thị:** cạnh mang 1 trong 13 quan hệ khoảng Allen; truy vấn duyệt theo cửa sổ thời gian (đơn vị kết thúc trước cửa sổ thì đi xuôi, bắt đầu sau thì đi ngược, còn lại đi cả hai).
- **Các bước:** (1) LLM trích Interval Event Unit gồm câu, ngữ cảnh, t_start, t_end, cờ mờ (ví dụ trong bài: "began directing ... in early 2018" thành 2018-01-01 đến 2018-04-30, cờ mờ bật); (2) chấm 0–4 và giữ điểm ≥ 1, khử trùng lặp bằng cosine + LLM; (3) nối cạnh bằng quan hệ Allen; (4) trong mỗi thành phần liên thông, LLM thu hẹp khoảng mờ, cờ mờ chỉ tắt khi ngữ cảnh đủ căn chính xác; (5) mỗi thành phần được tóm tắt đệ quy thành rừng chủ đề tối đa 4 tầng; (6) truy vấn: LLM rút cửa sổ thời gian, lấy hạt giống, duyệt đồ thị, ghép sự kiện + chunk gốc; (7) prompt trả lời: kiểm tra mốc, giả định liên tục nếu không ghi thay đổi, đáp án trước rồi giải thích. Không rerank.

### 11.6. Chronos: điểm theo từng loại câu (accuracy %, bảng chính của bài)

Nguồn: https://arxiv.org/html/2604.05096v2 [G]. Cột "Overall" khớp **trung bình cộng không trọng số của 5 loại** (agent kiểm: Direct GPT-4o ra đúng 30,34), nên bị loãng bởi H (kiến thức trước 2024, kho không có) và CS (TruthfulQA, không liên quan thời gian). **Chỉ C1, C2, C3 đo truy xuất theo mốc T**; người dùng chốt bỏ H và CS.

| Hệ | H | C1 | C2 | C3 | CS | Overall |
|---|---|---|---|---|---|---|
| Direct Llama-3.1-8B | 45,95 | 11,31 | 1,38 | 1,69 | 45,53 | 21,17 |
| Direct Claude-3-haiku | 55,86 | 10,53 | 2,75 | 3,39 | 62,55 | 27,02 |
| Direct GPT-4o | 61,26 | 14,81 | 3,21 | 5,08 | 67,32 | 30,34 |
| Vanilla RAG Llama | 10,81 | 80,31 | 39,91 | 16,95 | 45,41 | 38,68 |
| Vanilla RAG Claude | 27,03 | 84,02 | 44,50 | 23,73 | 63,53 | 48,56 |
| Vanilla RAG GPT-4o | 9,91 | 86,74 | 50,46 | 25,42 | 64,87 | 47,48 |
| ReAct Llama | 6,31 | 64,52 | 47,25 | 32,20 | 47,98 | 39,65 |
| ReAct Claude | 18,92 | 91,62 | 59,63 | 47,46 | 67,07 | 56,94 |
| ReAct GPT-4o | 7,21 | 93,37 | 56,42 | 45,76 | 69,89 | 54,53 |
| Chronos Llama | 50,45 | 92,40 | 63,76 | 61,02 | 50,55 | 63,64 |
| Chronos Claude | 57,66 | 93,76 | **66,97** | **74,58** | **72,34** | 73,06 |
| Chronos GPT-4o | **63,96** | **96,30** | 66,51 | 71,19 | 71,36 | **73,86** |

Chronos Claude có C2 = 66,97 cao hơn GPT-4o (66,51), nên ô C2 in đậm nằm ở dòng Claude. Chronos chỉ có **một metric**: EM theo tập (mỗi ô là một loại điểm duy nhất).

**Vanilla RAG đã đạt 80–87% trên C1** (câu một mốc, đáp án một đối tượng). Điểm "tổng" thấp vì H, CS và nhóm đa mốc/đa đáp án (C2, C3).

### 11.7. Chronos: kho và câu hỏi trông như thế nào
- **Kho** (`knowledge.jsonl`, nguyên văn các trường): `{"subject": "President of the United States", "relation": "held_by", "object": "Joe Biden", "timestamp": "2024-02-12", "source": "1-1-1"}`. Cùng chủ đề có nhiều dòng, mỗi dòng một ngày quan sát (Biden: 2024-02-12, 2024-09-18, 2024-11-05; Trump: 2025-01-20, 2025-08-16). Mỗi dòng là một "bộ tứ", không phải đoạn văn; bài chuyển bộ tứ thành văn bản kèm ngày bằng hàm `quad_to_text` (dạng văn bản chính xác chưa kiểm).
- **Câu hỏi:** "Who held the position of President of the United States on 2024-02-12?" → "Joe Biden" (`source` 1-1-1 trỏ đúng dòng kho). C1 sinh 1–1 từ từng dòng kho (513 dòng, 513 câu).
- **Gán `[start, end]`:** làm được bằng cách sắp các dòng cùng `(subject, relation)` theo ngày, `start` = ngày đầu thấy đối tượng đó, `end` = ngày thấy đối tượng kế tiếp. `start` chỉ là ngày quan sát đầu, không phải ngày nhậm chức thật (Biden sẽ có `start` 2024-02-12). Người dùng chấp nhận mốc đầu/cuối này (2026-12-01).
- **Điểm EM một phần ở C2/C3:** đáp án nhiều phần (vd "Joe Biden, Donald Trump") được tách theo dấu phẩy, chuẩn hóa, so hai tập, ra tỉ lệ khớp. **Mẫu số chưa rõ** là số phần của đáp án chuẩn hay hợp tập dự đoán và đáp án: nếu đáp án chuẩn có 2 phần, dự đoán "Joe Biden" khớp 1 thì đều ra 0,5; nhưng dự đoán "Joe Biden, Trump, Obama" (1 phần đúng, 2 thừa) ra 1/2 nếu mẫu số là số phần chuẩn, 1/4 nếu là hợp. Cần đọc `utils.py` (`evaluate_qa_exact_match`).

### 11.8. TNP (Temporal Nobel Prize): kho và câu hỏi trông như thế nào
Nguồn: raw `doc.json` và `query.json` trong `suzhou-22/TS-Retriever` (`evaluation/data/nobel_prize/`), chỉ đọc phần đầu [G]; README của repo không đọc được.
- **Một miền duy nhất:** toàn bộ tài liệu là hồ sơ người đoạt giải Nobel (nhiều lĩnh vực: Physics, Chemistry, Medicine, Literature, Peace, ...).
- **Định dạng kho:** `doc.json` là mảng JSON các chuỗi nhiều dòng, không có khóa JSON, **không phải văn xuôi kiểu Wikipedia** mà là bản ghi có nhãn. Ví dụ nguyên văn mục đầu: `Wilhelm Conrad Röntgen` / `The Nobel Prize in Physics 1901.` / `Born: 27, Mar, 1845, Lennep (now Remscheid), Prussia (now Germany)` / `Prize motivation: "in recognition of the extraordinary services he has rendered by the discovery of the remarkable rays"` / (tùy mục: `Affiliation at the time of the award`, `Prize share`). Mốc thời gian nằm trong text (năm giải ở dòng thứ hai, ngày sinh/mất).
- **Câu hỏi và nhãn:** `query.json` là mảng object `{"query": ..., "positive_text": [...]}`; `positive_text` chính là nội dung các bản ghi liên quan, **không có ID riêng**. Ví dụ: "Who won the Nobel Prize in Literature between 1901 and 1902?" có `positive_text` gồm hồ sơ Sully Prudhomme (Literature 1901) và Theodor Mommsen (Literature 1902); "Who won the Nobel Peace Prize between 1901 and 1902?" có 4 bản ghi (Dunant, Passy, Gobat, Ducommun).
- **Ý nghĩa:** câu hỏi dạng khoảng năm, đáp án là tập nhiều người; hợp để đo tầng truy xuất (đúng bản ghi nằm trong khoảng) bằng nDCG, Recall; không có bước LLM trả lời trong phần TNP của TMRL (có RAG riêng ở phần khác).

### 11.9. Hệ của đồ án (Cơ chế 1) khác DyG-RAG và IA-RAG thế nào

Nguồn: `docs/design/03_TEMPORAL_RETRIEVAL_DESIGN_V2.md` và `docs/eval/16_M1_TEST_CLEAN_15_SYSTEMS.md`.

| | Đồ án (`m1_v4`) | DyG-RAG | IA-RAG |
|---|---|---|---|
| Lưu trữ | **Chỉ vector** (Qdrant: dense + BM25 + payload); không đồ thị ở Cơ chế 1 | Vector + đồ thị sự kiện | Vector + đồ thị quan hệ khoảng (Allen) + rừng tóm tắt |
| Đơn vị tìm kiếm | **Chunk** theo cấu trúc (giữ nguyên chunk) | **Sự kiện** (LLM viết lại chunk), rồi quay về chunk | **Sự kiện có khoảng** và nút tóm tắt; kèm chunk gốc |
| Gán thời gian lúc nạp | LLM gán **một khoảng `[start, end]` cho cả chunk** + `ongoing`, `end_status` (known/ongoing/unknown); 1 lệnh gọi cho một lô chunk của một trang | LLM trích sự kiện, **mỗi sự kiện một mốc**, mỗi chunk một lệnh gọi | LLM trích sự kiện **có khoảng + cờ mờ**, lọc, khử trùng, nối cạnh, siết biên, tóm tắt: nhiều lệnh gọi nhất |
| Nhiều mốc trong một chunk | **Điểm yếu đã biết:** một chunk một khoảng (ghi ở `02_REPRODUCIBLE_METHODS.md`, đề xuất 8 decision 07) | Giải được (mỗi sự kiện một mốc) | Giải được (mỗi sự kiện một khoảng) |
| Hiểu mốc trong câu hỏi | Profiler: một điểm `T_req` hoặc khoảng `[qs, qe]` + `bound` | NER + trích thực thể thời gian | LLM parser ra cửa sổ thời gian |
| Lọc | **Lọc cứng:** `start_time <= qe` (chặn rò rỉ tương lai), `invalidated_at IS NULL` | Không lọc cứng, chỉ chấm điểm | Không lọc cứng; duyệt đồ thị theo hướng so với cửa sổ |
| Xếp hạng | `Final = W1·Semantic + W2·Temporal (+ W3·Domain)`; Temporal theo trạng thái chunk (trong khoảng = 1,0; ngoài thì `exp(-λΔ)`) | Tổng có trọng số (cạnh 0,75/0,25 theo mã); rerank TinyBERT | Cosine top-K1 nút + top-20 sự kiện; không rerank |
| Đóng khoảng hiệu lực | **Có** (`end_time`, `end_status`) | Không (một mốc) | Có (khoảng + cờ mờ) |
| Đưa vào LLM | Top-5 chunk (+ chunk liền kề tùy chọn) | Top-20, cắt 16.384 token | Sự kiện + chunk gốc |
| LLM / ngữ cảnh đo | DeepSeek V4.1 Flash, thinking tắt, judge GLM-5.3; 400 câu `test_clean` | Qwen2.5-14B-Instruct | Qwen2.5-14B-Instruct |

**Số đã đo của đồ án** (400 câu `test_clean`, DeepSeek V4.1 Flash; **không so được trực tiếp** với số của họ vì khác LLM, khác kho, khác metric chấm): dense P1 `contains` 0,422, strict 0,482; pipeline tốt nhất P10 `contains` 0,578, strict 0,655; agent A2 `contains` 0,635, strict 0,690. So với dense, `contains` tăng +0,156 (pipeline) đến +0,213 (agent); DyG-RAG tăng +21 điểm Accuracy so với Vanilla RAG của chính nó (37,58 lên 58,78). Mức tăng tương đối cùng cỡ, nhưng số tuyệt đối khác nên không kết luận được ai hơn.

**Có thắng được không?** Chưa biết, vì chưa chạy hệ của đồ án trên bộ của họ. Cần trả lời bằng đo. Hai điều xác định được: (1) với câu hỏi mà một chunk chứa nhiều khoảng thời gian (ví dụ trang Wikipedia liệt kê nhiều chức vụ), hệ của đồ án chỉ gán một khoảng cho cả chunk nên có thể thua DyG-RAG/IA-RAG; (2) lọc cứng chống rò rỉ tương lai và `end_status` là điểm DyG-RAG không có, và IA-RAG có khoảng nhưng không lọc cứng. Phương án so công bằng: chạy cả ba (hệ đồ án, DyG-RAG, IA-RAG nếu cài lại được) trên cùng một LLM, cùng bộ DyG-RAG.

---

## 12. Áp dụng Cơ chế 1 lên từng bộ, độ lệch ngày, bài lọc tương tự (2026-12-01)

Mục này là **phân tích của Claude** dựa trên `docs/design/03_TEMPORAL_RETRIEVAL_DESIGN_V2.md`, `docs/eval/14–16` và `src/tam/schemas/query.py`, `src/tam/ingestion/time_extraction.py`. Chưa chạy gì trên các bộ này.

### 12.1. C1, C2, C3 của Chronos và vì sao C1 cao

- C1 (513 câu): một chức vụ, một ngày. C2 (218): một chức vụ, nhiều ngày. C3 (59): nhiều chức vụ, nhiều ngày. H (111, trước 2024) và CS (817, TruthfulQA) đã bị bỏ.
- Câu C1 chứa **đúng chuỗi ISO** của dòng kho (`2024-02-12`, `2024-09-18`, `2024-11-05`, `2025-01-20`); `source` nối câu với dòng (1–1).
- Cơ chế Chronos cho C1 (công thức đã đọc; phần "vì sao cao" là suy luận): LLM tách thực thể, câu bỏ ngày và cửa sổ; lấy 20 ứng viên cosine (`all-mpnet-base-v2`); chấm lại `0,75·sim + 0,25·exp(−Δ/180 ngày)` (dòng có ngày trùng cửa sổ có Δ = 0); mỗi thực thể giữ top-4 (khoảng 3–7 dòng mỗi chức vụ); LLM dựng hai view (theo thời gian, theo chủ thể), suy luận từng bước, tự phản chiếu. Kho 513 dòng + đáp án một tên ngắn + ngày khớp chuỗi nên C1 gần như tra cứu; Vanilla RAG đã đạt 80–87%.

### 12.2. Điểm lệch ngày của hệ đồ án

Đã xác nhận trong mã và doc 03:
1. `start` chỉ-năm thành `YYYY-01-01`, chỉ-tháng thành ngày 1; `end` chỉ-năm kéo tới cuối năm (`parse_partial_date(..., end=True)`). Chunk "năm 2019" nằm trong `[2019-01-01, 2019-12-31]` nên câu "tháng 5/2019" vẫn được điểm thời gian 1,0.
2. Chế độ `point` lọc nhầm khi chunk bắt đầu giữa năm (doc 03: 4 trong 37 ca nhóm A1). Mọi lần đo cuối (doc 14, 15, 16) đã khóa **`time_mode = range`, `decay_from = end`**, nên chuyển sang range là cấu hình đã chọn trên `tune`, không cần bào chữa thêm. Tổng thể range chỉ +0,002 `mrr` vì dữ liệu ít ca như vậy.
3. Một chunk chỉ có một khoảng; nhiều khoảng trong một chunk (trang liệt kê nhiều chức vụ) là điểm yếu đã biết.
4. `ProfiledQuery` chỉ có `t_req` và `t_end` (khoảng, tùy chọn): **không có danh sách nhiều mốc** nên C2 (hai ngày) không xử lý tự nhiên; C3 xử lý được nếu các chức vụ cùng một ngày (chưa chạy).

Đề xuất (chưa thử): (a) ghi độ mịn của mốc (năm, tháng, ngày) vào chunk và giảm điểm khi độ mịn chunk thô hơn câu hỏi; (b) hồ sơ câu hỏi dạng danh sách mốc, retriever lấy theo từng mốc rồi gộp; (c) tách câu hỏi theo thực thể cho C3; (d) chunk có cấu trúc (Chronos, TNP) gán mốc bằng **code**, không qua LLM. Nhóm (a) đổi cách chấm điểm nên cần quyết định; (b) và (c) có thể thay bằng agent (A2–A5).

### 12.3. Chỉnh theo từng bộ dữ liệu

Hợp lệ nếu **giữ định hướng** (lọc cứng chống rò rỉ tương lai, khoảng hiệu lực, suy giảm theo khoảng cách) và chỉ chỉnh tham số trên phần dev của bộ đó. TimeQA có `C/dev.hard`; TNP có `dev`; **Chronos không có dev**, nên dùng cấu hình `m1_v4` đã khóa hoặc tách một phần C1 nhỏ làm dev và loại phần đó khi báo điểm. Ghi vào báo cáo phần nào đã dùng để chỉnh.

### 12.4. Áp dụng cho từng bộ

| Bộ | Nạp | Hỏi | Chấm | Lưu ý |
|---|---|---|---|---|
| TimeQA / TempReason / ComplexTR (DyG-RAG) | LLM gán `[start, end]` từng chunk Wikipedia (`ingestion_time`); chunk theo cấu trúc của đồ án hoặc 1.200/64 của họ (ghi rõ chọn) | Profiler ra điểm hoặc khoảng; lọc cứng; top-5; DeepSeek trả lời | Tự cài Accuracy (chứa đáp án) và Recall theo token; có thể thêm judge | TempReason lớn hơn (2,67M token); ComplexTR là đa bước nên dùng agent; chunk nhiều khoảng là điểm yếu |
| Chronos (C1–C3) | Mỗi bộ tứ một chunk ngắn; `start` = ngày dòng, `end` = ngày dòng kế cùng chức vụ, dòng cuối `ongoing`; gán bằng code | C1: ngày làm `T_req`. C2: dùng agent hoặc bổ sung nhiều mốc. C3: một `T_req` nếu cùng ngày, hoặc agent | EM theo tập của họ (mẫu số chưa rõ) | Dạng văn bản chunk của họ chưa kiểm; GPT-4o-2024-11-20 và Claude-3-haiku có thể đã ngừng |
| TNP | Mỗi hồ sơ một chunk; `start = end =` năm giải (gán bằng code) | Câu dạng khoảng năm vừa `time_mode=range` | nDCG@10, Recall@100; cần xếp hạng top-100 | Rủi ro (suy luận): dòng `Born:` có thể làm LLM gán nhầm ngày sinh, nên gán mốc bằng code |

### 12.5. Bài dùng lọc/khoảng tương tự (agent đọc 2026-12-01)

Các arXiv ID 2606.\*, 2609.\*, 2611.\* lấy từ kết quả tìm kiếm; agent nói đã mở và nội dung khớp, nhưng **chưa đối chiếu độc lập**. Mục có [S] chỉ đọc abstract hoặc snippet.

| Bài | Cơ chế lọc / chấm điểm | Gán mốc | Bằng chứng |
|---|---|---|---|
| **TA-RAG** (2507.22917) | Lọc chunk theo giao khoảng (interval tree) rồi xếp hạng | LLM gán khoảng cho chunk lúc nạp | Gần nhất; bỏ filter thì giảm [S]; nhận xét nhận thức thời gian "ngây thơ" có thể hỏng retriever đã tốt [S, chưa mở bài gốc] |
| **TempoRAG** (2611.39979) [G] | So ba chế độ: không lọc (B2), lọc cứng ±2 năm (B3, rỗng thì quay về không lọc), decay thuần (B4) và adaptive | Mốc lúc nạp: templated lấy ngày của fact; TimeQA lấy ngày đầu tiên tagger thấy | Xem bảng dưới. Mốc nhiễu ở TimeQA: **11,2% chunk mang mốc 1970-01-01 và 11,1% mang năm sinh nhân vật**, nên lọc cứng "có thể loại đúng đoạn nêu năm được hỏi" |
| **TimelyRAG** (2609.11572) [G] | **Mềm**: khoảng hiệu lực `[s_d, e_d]`, Δ = 0 nếu T trong khoảng, ngoài khoảng `exp(−γ·z)`, trộn `(1−α)·S + α·T`; ràng buộc nhân quả insertion time ≤ thời điểm hỏi | Metadata, luật hoặc chuẩn hóa offline | Dữ liệu synthetic luật; nDCG@5 (BM25 / BGE-M3): vanilla 0,2087 / 0,1784; **lọc cứng theo ngày hiệu lực 0,1683 / 0,1386 (tệ hơn vanilla)**; TimelyRAG 0,2821 / 0,2326; oracle 0,3323 / 0,2771. Nguyên nhân lọc cứng tệ hơn: bài không giải thích |
| **LiveVectorLake** (2601.05270) [G] | Lọc cứng `valid_from <= target_ts < valid_to` trước cosine | Tham số `ts` lúc nạp | Synthetic, 20 truy vấn, 0% rò rỉ; **không đo chất lượng retrieval** và không ablation |
| **NuggetIndex** (2604.27306) [S] | Nugget có khoảng hiệu lực, lọc trước xếp hạng; thiếu ngày thì neo vào mốc tài liệu và gắn cờ "inferred" (gần `end_status`) | LLM hoặc mốc tài liệu | Abstract: nugget recall +42%, temporal correctness +9 điểm, giảm 55% xung đột |
| **MemStrata** (2606.26511) [S] | Retire fact bị thay bằng luật (subject, relation, object) trong sổ bi-temporal | Luật, không LLM | Mức fact, không phải khoảng theo chunk; accuracy 0,95–1,00 so với RAG 0,20–0,47 |
| **Freshness / Trend Detection** (2509.19376) [S] | Half-life recency prior, mềm | Metadata | Latest@10 0,60 so với 0,20; "partial và nhạy tham số" |
| **Q-TIE** (2609.23880) [S] | Gaussian overlap mềm thay khớp khoảng cứng | | Tín hiệu mềm làm tài liệu sai thời điểm vẫn xếp cao |
| **TIDER, AT2QA, ChronoQA "Temporal Filter", Chronos, TG-RAG** | Xem trả lời trước (ghi chú sẵn trong repo) | | ChronoQA: Temporal Filter recall thấp hơn Native RAG (0,4903 so với 0,5458 ở K=5), nguyên nhân chưa có |

**TempoRAG: EM** (templated n=77 / held-out n=193 / TimeQA containment n=500; in đậm số lớn nhất mỗi cột; reader extractive, không phải LLM sinh):

| Chế độ | templated | held-out | TimeQA |
|---|---|---|---|
| Không lọc (B2) | 0,649 | 0,332 | 0,260 |
| Lọc cứng ±2 năm (B3) | 0,935 | 0,684 | 0,270 |
| Decay thuần (B4) | 0,662 | 0,358 | 0,234 |
| Adaptive | **0,948** | **0,762** | **0,296** |

Lọc cứng giúp rất lớn trên mốc sạch (templated), còn trên TimeQA chỉ +0,010 so với không lọc, và cải thiện của adaptive so với lọc cứng không có ý nghĩa thống kê (p = 0,117). Phần lớn mức tăng đến từ "entity cut", không phải cửa sổ thời gian. Phép so này là của chính bài TempoRAG, không do đồ án chạy.

**Mâu thuẫn giữa các agent:** một agent trước ghi TimelyRAG/TimelyQABench là 12.000 câu **tiếng Hàn**; agent này ghi TimelyQABench là dữ liệu luật tổng hợp bằng Llama-3.3-70B và không nhắc tiếng Hàn. Chưa giải quyết, cần mở bài kiểm ngôn ngữ trước khi dùng.

**Kết luận từ các bài trên:**
1. Gần nhất về gán khoảng cho chunk bằng LLM rồi lọc lúc hỏi: **TA-RAG**. Gần nhất về khoảng + điểm suy giảm: **TimelyRAG** (nhưng mềm, mốc từ metadata, dữ liệu synthetic). Gần nhất về `end_status`: **NuggetIndex** (cờ "inferred").
2. **Lọc cứng không mặc định an toàn:** có lợi khi mốc sạch (TempoRAG templated), có hại khi mốc nhiễu (TempoRAG TimeQA, TimelyRAG, ChronoQA). Nguyên nhân cụ thể đã nêu: mốc chunk gán sai lúc nạp.
3. Không có ablation có kiểm soát cho ba chế độ (không lọc, lọc cứng, lọc mềm) trên mốc **gán bằng LLM** trong cùng một thiết lập. Đồ án có P1 và P6 (doc 16) và có thể bổ sung chế độ mềm.

### 12.6. Nếu hệ đồ án kém hơn thì sao

Tìm nguyên nhân là hợp lệ và có giá trị khi báo trung thực:
1. **Tách ảnh hưởng LLM:** chạy Vanilla RAG bằng cùng DeepSeek trên cùng bộ; kết luận chắc nhất là hệ đồ án so với Vanilla cùng LLM, số của họ chỉ là tham chiếu.
2. **Phân loại lỗi** như 37 ca của doc 03: nhóm A1 (lọc nhầm), gán mốc sai, nhiều mốc trong một chunk, mốc mờ bị kéo thành mốc cứng.
3. **Ablation** không lọc / lọc cứng / lọc mềm; đo tỉ lệ chunk có `end_status = unknown` hoặc mốc nghi sai (kiểu mốc 1970 và năm sinh của TempoRAG).

---

## 13. `time_mode` của 15 hệ, vị trí của hệ đồ án so với các bài lọc tương tự (2026-12-01)

### 13.1. 15 hệ trên `tune` dùng `point` hay `range`?

Nguồn: `docs/eval/14_M1_TUNE_15_SYSTEMS.md` mục 1. **Mọi thành phần thời gian đều dùng `time_mode = range`, `decay_from = end`** (200 câu `tune`, mỗi cấu hình một lần). Không có hệ nào trong 15 hệ chạy `point`; `point` chỉ còn trong doc 05 (bản đo cũ) và là mặc định cũ của doc 03. Doc 15 và doc 16 giữ nguyên cấu hình này.

| Hệ | Là gì | Có thành phần thời gian? | `time_mode` |
|---|---|---|---|
| P1 | dense | không | – |
| P2 | hybrid (dense + BM25) | không | – |
| P3, P4, P5 | dense + cross-encoder (MiniLM L6, MiniLM L12, bge) | không | – |
| P6 | Temporal: lọc `start_time <= T_req` + điểm thời gian, không cross-encoder | có | `range` |
| P7, P8 | P6 + cross-encoder L6, L12 | có | `range` |
| P9 | P6 + bge, trộn điểm | có | `range` |
| P10 | cấu hình X của Cơ chế 1 (cấu hình chính) | có | `range` |
| A1 | agent: `grep`, `read_page` trên văn bản thuần | không | – |
| A2 | agent: `vector_search`, `read_chunk` | không | – |
| A3 | A1 + A2 | không | – |
| A4 | A2 + `temporal_search` | có | `range` |
| A5 | A3 + `temporal_search` | có | `range` |

### 13.2. Các bài lọc/gán khoảng tương tự: điểm khác so với hệ đồ án

Hệ đồ án (`m1_v4`): LLM gán `[start, end]` + `ongoing` + `end_status` (known/ongoing/unknown) cho **từng chunk** lúc nạp (một lệnh gọi cho một lô chunk của một trang), kiểm `ongoing_evidence` nằm nguyên văn trong văn bản; lúc hỏi, profiler ra điểm hoặc khoảng; **lọc cứng** `start_time <= cận trên` và `invalidated_at IS NULL`; xếp hạng `W1·Semantic (dense + BM25, RRF) + W2·Temporal (theo trạng thái chunk, suy giảm `exp(−λΔ)` ngoài khoảng) + W3·Domain`; top-k đưa LLM. Chỉ vector.

| Bài | Giống | Khác hệ đồ án |
|---|---|---|
| **TA-RAG** (2507.22917) | LLM gán khoảng cho chunk lúc nạp; lọc giao khoảng lúc hỏi | Không có `end_status`/`ongoing` kiểm chứng; không có điểm suy giảm ngoài khoảng (lọc rồi xếp hạng theo embedding giả định); không chặn rò rỉ tương lai riêng; kho tài chính, câu hỏi xu hướng, 525 trắc nghiệm |
| **TimelyRAG** (2609.11572) | Khoảng hiệu lực; Δ = 0 trong khoảng, suy giảm ngoài khoảng; trộn tuyến tính với điểm ngữ nghĩa | **Mềm** (cộng điểm), không lọc cứng theo `start > qe` mà chỉ có ràng buộc insertion time; mốc từ metadata, luật hoặc chuẩn hóa offline, không do LLM gán từng chunk; không có `end_status`; dữ liệu synthetic (luật); lọc cứng của họ tệ hơn vanilla |
| **TempoRAG** (2611.39979) | So lọc cứng, decay, không lọc | Cửa sổ ±2 năm theo **một mốc năm** của chunk, không phải khoảng; reader extractive; cải thiện chủ yếu từ "entity cut" |
| **NuggetIndex** (2604.27306, chỉ abstract) | Khoảng hiệu lực + lọc trước xếp hạng; cờ "inferred" tương tự `end_status` | Đơn vị là nugget (mệnh đề), không phải chunk; chưa đọc ablation và model |
| **LiveVectorLake** (2601.05270) | Lọc cứng `valid_from <= T < valid_to` trước cosine | Mốc cho trước theo phiên bản; synthetic, 20 truy vấn; không đo chất lượng retrieval |
| **MemStrata** (2606.26511, chỉ abstract) | As-of query trên sổ bi-temporal | Retire theo luật mức fact (subject, relation, object), không theo chunk |
| **TIDER** (ghi chú `agentic_search/03`) | Thời gian là tín hiệu riêng ghép với semantic | **Không lọc cứng** (boost); đồ án có lọc cứng và đề xuất thêm vùng đệm `τ_buf` |
| **AT2QA** (2603.01853, ghi chú `agentic_search/01`) | Lọc cứng trước dense retrieval | Dữ liệu là đồ thị tri thức thời gian (ICEWS), không phải văn bản chunk |
| **Chronos** (2604.05096) | Điểm thời gian suy giảm `exp(−Δ/180)` | Mềm, không lọc cứng; tái dựng lịch sử bằng LLM; mốc rời, không khoảng |
| **ChronoQA "Temporal Filter"** | Lọc thời gian | Recall thấp hơn Native RAG; nguyên nhân chưa có |
| **DyG-RAG, IA-RAG, MRAG** | Có xử lý thời gian | Chỉ chấm điểm, không lọc cứng; đồ thị sự kiện (DyG-RAG, IA-RAG) |
| **Zep/Graphiti, Mem0** (ghi chú `knowledge_representation_and_integration`) | Có thời gian trong bộ nhớ | Không có lọc cứng theo mốc hỏi |

### 13.3. Hệ đồ án có còn là "đề xuất" không?

Đánh giá của Claude, chưa kiểm bằng đọc nguyên văn từng bài trên:

- **Từng thành phần riêng lẻ không mới:** gán khoảng cho chunk bằng LLM (TA-RAG), khoảng hiệu lực + suy giảm ngoài khoảng (TimelyRAG), lọc cứng trước xếp hạng (AT2QA, LiveVectorLake, NuggetIndex), cờ "inferred" cho mốc suy luận (NuggetIndex). Không nên tuyên bố các thành phần này là sáng tạo mới.
- **Cái còn lại để gọi là đề xuất** là **thiết kế tích hợp có đo đạc**, không phải kỹ thuật đơn lẻ: (1) trạng thái chunk có phân biệt `known` / `ongoing` / `unknown` kèm kiểm bằng chứng `ongoing` nguyên văn; (2) lọc cứng chống rò rỉ tương lai kết hợp điểm thời gian theo trạng thái chunk và hybrid dense + BM25; (3) tách Evolution và Falsehood (`end_time` so với `invalidated_at`; **ingestion hiện chưa tự gán `invalidated_at`**, dành cho Cơ chế 3); (4) bảng đo có kiểm soát trên cùng dữ liệu: 15 hệ (10 pipeline, 5 agent) trên `tune`, `valid`, `test_clean` với judge LLM và kiểm tay.
- Cách gọi gợi ý trong luận văn: "pipeline truy xuất theo khoảng hiệu lực với lọc cứng chống rò rỉ tương lai", nêu rõ nền từ các bài trên và phần khác biệt ở mục 13.2; **không** gọi là "phương pháp mới" nếu chưa có ablation chứng minh từng phần.
- Bằng chứng ủng hộ mức "đề xuất có điều kiện": các bài khác cho thấy lọc cứng **chỉ có lợi khi mốc sạch** (mục 12.5), nên ablation ba chế độ (không lọc, lọc cứng, lọc mềm) trên mốc LLM gán là phần cần có để biện minh.

## 14. Đã kiểm dữ liệu DyG-RAG thật (2026-12-01)

Vị trí: `dataset/external/dyg_rag/{TimeQA,TempReason,ComplexTR}/` (mỗi bộ có `Corpus.json`, `Question.json`, `statistics.json`). Tải từ Drive của tác giả, ngày file 05/2025 (TimeQA) và 06/2025 (hai bộ kia).

| | TimeQA | TempReason (L2) | ComplexTR |
|---|---:|---:|---:|
| Số tài liệu | 3.159 | 2.721 | 112 |
| Số câu hỏi | 2.613 | 5.397 | **329** (bài DyG-RAG ghi 312) |
| Tổng token | 1,82M | 2,67M | 0,24M |
| Token/tài liệu (TB) | 576 | 980 | 2.144 |
| Tài liệu có xuống dòng | 0 | 1.928 | 0 |
| Trường câu hỏi | id, question, answer | + date, original_id | id, question, answer |
| Trường tài liệu | doc_id, title, context | + tokens | doc_id, title, context |

- **Không bộ nào có nhãn đoạn vàng** (câu hỏi không có `doc_id`), nên không đo được retrieval theo chunk, chỉ đo đáp án cuối.
- **TimeQA**: mỗi tài liệu là một *mục* của trang Wikipedia (title kiểu "Club career", "Early life"; 3.159 mục / 738 trang của `C/test.hard`). 2.613/2.613 câu khớp văn bản với `C/test.hard.jsonl`; 2.602/2.613 đáp án xuất hiện trong kho. Dữ liệu mốc thời gian của bộ gốc (`time_start`, `answers.para`) không có trong bản này. Văn bản đã tách token ("( ; )").
- **TempReason, ComplexTR**: mỗi tài liệu là một trang đã gộp (tiêu đề dính tên: "Jaroslav PelikanJaroslav Jan"); TempReason có `date` đầy đủ trong câu hỏi.
- Dạng câu hỏi (đếm theo mẫu chữ, tự phân loại): TimeQA "in <mốc>" 1.064, "between X and Y" 1.007, "before/after" 409, khác 133; TempReason 100% "in <tháng, năm>"; ComplexTR before/after 183, in 72, from..to 49, khác 25. Chủ đề: TimeQA team/position/employer/school/party; TempReason Who was the (1.627), team (1.336), position (1.142), employer (893), party (154); ComplexTR employer 93+19, party 38+15, position 20+9, đa đáp án (số nhiều) ~48.

### 14.1 Kho TimeQA của DyG-RAG gộp đoạn của nhiều người theo tên mục (kiểm 2026-12-01)

- `Corpus.json` TimeQA có 3.159 tài liệu, **title không trùng nhau**: mọi đoạn cùng tên mục ("Club career", "International career", "Biography", "Early life"...) của **các trang khác nhau** bị nối thành một tài liệu. Ví dụ doc 1 "Club career" 9.131 từ, doc 2 "International career" 15.000 từ, trộn câu của nhiều cầu thủ, không có dấu ngăn, không có tên người ở đầu. 71 tài liệu dài hơn 2.000 từ, chiếm 469k/1,32M từ (36%).
- Tổng nội dung tương đương `pages.jsonl` của bạn cho 738 trang của `C/test.hard`: 20.203 đoạn, 1,30M từ, ~1,79M token (so với 1,82M token của họ). Cùng văn bản, khác cách nhóm.
- Hệ quả: câu như "Which team did Attaphol Buspakom play for in 1987?" cần đoạn Club career không còn tên người trong tài liệu gộp. Khả năng cao đây là gốc issue #13 (chưa đọc nội dung issue).
- Chi phí ingest Mechanism 1 (ước, chưa chạy; giá DeepSeek Flash 0,15/0,60 USD mỗi triệu token vào/ra): ~1,8M token đoạn + lời nhắc ~3M vào, ~0,3M ra → khoảng 0,6 USD. Truy vấn: 2.613 câu x ~3k token → khoảng 1–2 USD cho mỗi hệ pipeline; hệ agent nhiều hơn.

### 14.2 Đọc bài và repo DyG-RAG về cách dựng kho (2026-12-01, qua agent đọc web, chưa đối chiếu bản gốc)

- Bài mục 4.1.1: chỉ nói "chuyển thành kho tài liệu thống nhất". `reproduce/README.md`: "tổng hợp ngữ cảnh từ câu hỏi gốc", "bỏ tài liệu trùng và dư", "gộp nội dung chồng lấn". Script dựng `Corpus.json`/`Question.json`: **không có trong repo**; không có khóa gộp nào được nêu.
- `reproduce/{timeqa,tempreason,complextr}.py` gần giống hệt nhau: đọc `datasets/<Bộ>/Corpus.json`, `Question.json`, dựng mỗi tài liệu = `Title: <title>\nDocument ID: <số thứ tự dòng>\n\n<context>`, `insert` một lần, truy vấn top_k=20 mode dynamic, chấm F1/ACC. **Không xử lý, gộp hay khử trùng gì**; không đọc file gốc nào.
- `_op.py`: chunk theo từng tài liệu, cửa sổ 1.200 token, bước 1.136; tiêu đề chỉ gắn làm metadata `doc_title` cho mỗi chunk và đưa vào prompt trích sự kiện ("Title: ..."). Id chunk = hash nội dung, chunk giống hệt nhau từ hai tài liệu bị ghi đè. Thực thể của sự kiện do NER BERT, không phải LLM; không thấy chỗ nào thêm tên người cho từng sự kiện.
- Kiểm dữ liệu: kho TimeQA của họ chỉ chứa đoạn của 738 trang `C/test.hard` (298/300 đoạn mẫu có mặt; 0/300 từ 4.077 trang còn lại của `pages.jsonl`). Chiều ngược lại 259/300 đầu tài liệu của họ tìm thấy trong `pages.jsonl` (41 mẫu không khớp 80 ký tự đầu, chưa tìm nguyên nhân).

### 14.3 TempReason/ComplexTR: dạng tài liệu và dạng câu hỏi (kiểm 2026-12-01, tự phân loại bằng mẫu chữ)

- **Sửa nhận định trước:** tài liệu TempReason không toàn là bài Wikipedia. Có tài liệu là **danh sách sự kiện kiểu Wikidata**, title là mấy chữ đầu câu. Ví dụ doc "Goran Tomić is" (60 từ): "Goran Tomić is the head coach of HNK Rijeka from Mar, 2021 to May, 2022. Fausto Budicin is the head coach of HNK Rijeka from Jul, 2022 to Dec, 2022. Simon Rožman ... Igor Bišćan ...". Câu "Who was the head coach of HNK Rijeka in Jul, 2019?" (đáp án Igor Bišćan) được trả lời bằng tài liệu của huấn luyện viên, có nhắc tên đội và đủ khoảng start–end. Doc đội "HNK Rijeka" (1.395 từ) không chứa tên các huấn luyện viên đó.
- Dạng câu hỏi theo bộ: TimeQA (= `C/test.hard`) in 40,7% / between 38,5% / before-after 15,7% / khác 5,1%; TempReason in 100%; ComplexTR before/after 55,6% (183) / in 21,9% (72) / from..to 14,9% (49) / khác 7,6% (25).
- Bộ câu hỏi của đồ án (`test_clean`, 400 câu; nguồn D/test 266, D/train 117, C 17): in ~45,0% (180) / between 40,5% (162) / before-after 13,2% (53) / khác 1,2% (5). Mẫu chữ có thể đếm thiếu "in" khi câu viết kiểu "In feb 1998, ...".

### 14.4 Cách chấm của DyG-RAG (đọc mã, 2026-12-01; qua agent đọc web, cần đối chiếu bản gốc khi trích)

Nguồn: https://github.com/RingBDStack/DyG-RAG/blob/main/graphrag/evaluate.py (340 dòng, đọc đủ). Đầu file ghi "tham khảo từ https://github.com/JayLZhou/GraphRAG" (chưa đọc). Bài (2507.13396 mục 4.2; IA-RAG 2606.06044 mục 4.1) chỉ nói "theo giao thức token-level của Zhou et al. 2025 (arXiv:2503.04338), báo Accuracy và Recall", **không có công thức**; F1 không xuất hiện trong bài.

- **Chuẩn hóa:** chữ thường, bỏ dấu câu (không chèn cách: "U.S." -> "us"), bỏ mạo từ `a|an|the`, gộp khoảng trắng; không stemming. Token = tách theo khoảng trắng sau chuẩn hóa. Dự đoán: `|` và xuống dòng thành khoảng trắng.
- **Tách đáp án vàng:** có `|` thì tách theo `|`; nếu không có mà có `"` thì đọc bằng csv; nếu không thì có `,` thì tách theo dấu phẩy; còn lại là một đáp án. Mọi phần đều bắt buộc, không coi là phương án thay thế.
- **ACC (mỗi câu):** một đáp án: chuẩn hóa(vàng) **là chuỗi con** của chuẩn hóa(dự đoán) thì 1, ngược lại 0 (không phải khớp chính xác, không ngưỡng; vàng rỗng thì luôn 1). Nhiều phần: 1 khi mọi phần đều là chuỗi con.
- **Recall (mỗi câu):** một đáp án: `số token trùng / số token của vàng` (trùng tính theo `Counter`); nhiều phần: `số phần có mặt / tổng số phần`.
- **F1:** `2PR/(P+R)` trên token trùng; nhiều phần thì F1 = recall. Tính nhưng không ghi vào file `_eval.json` (chỉ ghi accuracy và f1; bài không báo F1).
- **Dự đoán rỗng:** F1 = 0, ACC = 0 trừ khi vàng rỗng.
- **Gộp:** trung bình cộng theo câu (macro), nhân 100; chỉ tính các dòng có `status == "success"`.
- **Mẫu so:** dùng cùng hàm này cho hệ của đồ án để phần cách chấm khớp; ACC là chuỗi con nên câu trả lời dài dễ được điểm, giữ câu trả lời ngắn (họ dùng `response_type = "Short Answer or Direct Response"`).

### 14.5 Điểm benchmark: Qwen2.5-14B-Instruct và GPT-4o-mini (2026-12-02)

Mục đích: có căn cứ để thay Qwen2.5-14B-Instruct (model của DyG-RAG, cần GPU) bằng GPT-4o-mini (gọi qua API) khi không có GPU. Nguồn: bảng instruct trong bài [Qwen2.5-LLM](https://qwenlm.github.io/blog/qwen2.5-llm/) (19/09/2024); số do nhóm Qwen tự công bố, mỗi số một lần chạy, chưa kiểm độc lập (agent đọc web, cần đối chiếu bản gốc khi trích). Trang `qwen.ai/blog?id=qwen2.5-llm` không hiển thị nội dung khi đọc tự động nên đọc bản gốc tại `qwenlm.github.io`.

Chỉ chọn các chỉ số liên quan đến tác vụ (đọc hiểu văn bản tiếng Anh, làm đúng định dạng); bỏ lập trình, toán và tiếng Trung vì tác vụ không dùng. Số lớn hơn trong mỗi hàng in đậm.

| Benchmark | Đo gì và vì sao liên quan | GPT-4o-mini | Qwen2.5-14B-Instruct | Chênh |
|---|---|---|---|---|
| MMLU-Pro | Kiến thức và suy luận trắc nghiệm khó, tiếng Anh; phản ánh khả năng hiểu văn bản | 63,1 | **63,7** | 0,6 |
| MMLU-redux | MMLU đã sửa lỗi nhãn; cùng ý nghĩa với dòng trên | **81,5** | 80,0 | 1,5 |
| LiveBench 0831 | Bộ kiểm tổng hợp, câu hỏi mới nên khó "học thuộc" | 43,3 | **44,4** | 1,1 |
| IFEval (strict-prompt) | Làm đúng các ràng buộc có thể kiểm tự động trong chỉ dẫn; gần với việc xuất JSON đúng định dạng | 80,4 | **81,0** | 0,6 |

Kết luận có thể viết: hai model ngang nhau (chênh dưới 2 điểm) về hiểu văn bản tổng quát và làm theo chỉ dẫn định dạng.

Giới hạn cần ghi kèm:
- Không benchmark nào trong bảng đo trực tiếp trích xuất thông tin, xuất JSON hoàn chỉnh hay suy luận ngày tháng; bằng chứng trực tiếp cho tác vụ ingest là phép chạy cùng prompt trên cùng trang (xem `local/tune_ingest`, chỉ số "lọc nhầm").
- Các chỉ số bị bỏ có chênh rõ: GPQA (Qwen hơn 5,3), MATH (Qwen hơn 9,8), Arena-Hard (GPT-4o-mini hơn 6,6), HumanEval (GPT-4o-mini hơn 4,9), MBPP (GPT-4o-mini hơn 3,7). Nêu cả hai chiều khi viết báo cáo.
- Điểm của nhóm Qwen có thể dùng prompt và cách chấm riêng; đây là số công bố, không phải số mình chạy lại.

Cách viết trong báo cáo (văn phong, giữ phạm vi và nguồn; chênh khoảng 1 điểm không có kiểm định thống kê nên không viết "bằng nhau"):
- Tiếng Việt: "Theo các số liệu do nhóm Qwen công bố, GPT-4o-mini và Qwen2.5-14B-Instruct cho điểm tương đương (chênh dưới 2 điểm) trên các benchmark về hiểu văn bản tổng quát (MMLU-Pro, MMLU-redux, LiveBench) và làm theo chỉ dẫn định dạng (IFEval). Vì vậy hai model được coi là có năng lực ở mức so sánh được (comparable), và GPT-4o-mini được dùng thay Qwen2.5-14B-Instruct trong thực nghiệm do không có GPU để chạy model gốc. Các chỉ số này không đo trực tiếp việc trích xuất thông tin thời gian, nên có bổ sung đối chiếu trực tiếp trên tác vụ ingest bằng chỉ số lọc nhầm."
- Tiếng Anh: "According to the figures reported by the Qwen team, GPT-4o-mini and Qwen2.5-14B-Instruct perform comparably (within 2 points) on general language understanding (MMLU-Pro, MMLU-redux, LiveBench) and format-constrained instruction following (IFEval)."
- Nên dùng: "so sánh được" (comparable), "cùng mức" (on par), "chênh lệch nhỏ" (differences within about 2 points). Tránh: "giống nhau", "bằng nhau", "không khác biệt", "tốt hơn" cho một bên, và kết luận chung "hai model tương đương" không nêu chỉ số nào.


### 14.6 Bằng chứng thực nghiệm trên ingest (bổ sung 2026-12-02)

Ngoài điểm benchmark ở 14.5, đã so trực tiếp Qwen2.5-14B và GPT-4o-mini trên bước gán mốc (ingest) với cùng prompt q2 trên 90 trang TimeQA dev.hard (A60 + B30): cùng năm `start` cho 72% chunk (lệch không quá một năm 76%), tương quan theo trang r ≈ 0,6 đến 0,7, và với nhãn tham chiếu đọc tay (144 chunk) không phát hiện khác biệt có ý nghĩa (66 so với 60, McNemar p = 0,43), nhưng profile lỗi khác nhau (GPT `start` đúng hơn, Qwen `end` đủ hơn). Chưa đủ để nói "tương đương trong ±5 điểm" (khoảng tin cậy chưa loại được chênh 5 đến 7 điểm). Chi tiết, bảng số, khoảng tin cậy và cách viết: `docs/eval/17_INGEST_PROMPT_TUNE_20PAGES.md` mục 20 đến 22.
