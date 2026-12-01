# Ba bài chọn để so sánh (mỗi cơ chế một bài), giải thích dễ hiểu

> Ghi 2026-11-30. Tổng hợp từ các ghi chú trong thư mục này (`temporal_retrieval/02`, `timeline_summarization/01`, `conflict_resolution/01`, `conflict_resolution/02`, `02_REPRODUCIBLE_METHODS.md`, `03_EVALUATION_PLAN_BY_MECHANISM.md`) và `docs/decisions/11`. **Các số của bài lấy từ ghi chú viết từ bản HTML, chưa đối chiếu PDF.** Ví dụ có ghi "tự dựng" là minh họa, không phải dữ liệu thật. Chưa tải dữ liệu mới nào, chưa chạy gì.

## 0. Chọn gì, vì sao hai, vì sao một

| Cơ chế | Hai ứng viên | Bài chọn làm trước | Vì sao chọn bài đó |
|---|---|---|---|
| **1. Temporal Retrieval** | **MRAG** (bộ TempRAGEval) và **TA-RAG** (chạy trên bộ của mình) | **MRAG** | Dữ liệu đã tải (`local/external/temprageval/test.csv`, 470 KB), có gold evidence, và cách làm **ngược** với mình (chấm điểm thời gian mềm, mình lọc cứng) nên so ra được điều mới |
| **2. Timeline Summarization** | **TG-RAG** (bộ ECT-QA) và **DyG-RAG** (bộ TimeQA) | **TG-RAG** | ECT-QA có kho văn bản kèm sẵn và nhỏ (khoảng 10 MB), đáp án dạng văn bản, câu liệt kê qua nhiều mốc. DyG-RAG chưa xác nhận được bộ con dùng trong bài |
| **3. Conflict Resolution** | **MemoryAgentBench / FactConsolidation** và **LongMemEval** (phần `knowledge-update`) | **FactConsolidation** | Nhỏ (100 + 100 câu), giấy phép MIT, có bảng baseline 10 hệ thống, chấm tự động không cần LLM judge |

**Vì sao mỗi cơ chế liệt kê hai.** (1) Một bài **gần nhất** với mình (cho thấy mình khác ở đâu) và một bài **ngược** với mình (cho thấy lựa chọn thiết kế của mình có đáng không). (2) Dự phòng: nếu một bài không cài lại đủ logic hoặc dữ liệu không dùng được thì còn bài kia. (3) `03_EVALUATION_PLAN_BY_MECHANISM.md` mục 4.2 cũng xếp hạng và chọn hai bài mỗi cơ chế theo bốn tiêu chí: đúng cơ chế, chạy được trên dữ liệu của mình, rẻ, cho kết luận có ý nghĩa.

**Vì sao chỉ làm một trước.** Mỗi bài phải cài lại đủ logic theo mã chính thức (không rút gọn), tốn công và lời gọi LLM. Làm một bài mỗi cơ chế trước, bài thứ hai chỉ làm khi còn quota. Cặp hai bài ở cột thứ hai của `03` mục 4.2 hơi khác (Cơ chế 3 ở đó là LongMemEval + VersionRAG); trong file này mình thay VersionRAG bằng FactConsolidation vì bộ này đã kiểm tải được và nhỏ hơn.

**Nguyên tắc so sánh** (đã chốt ở `03` mục 0): không chép số của bài sang đặt cạnh số của mình (khác LLM, khác kho, khác cách chấm). Phải **cài lại phương pháp của họ trên cùng dữ liệu, cùng LLM** rồi so khoảng cách giữa các hệ.

---

## 1. Cơ chế 1: MRAG và bộ TempRAGEval

### 1.1. Bộ dữ liệu có gì

- **TempRAGEval** là bộ câu hỏi thời gian do nhóm MRAG dựng từ phần **test** của hai bộ có sẵn:
  - **TimeQA** (Wikipedia, câu hỏi dạng "ai/cái gì ở thời điểm X"): đây là bộ mình **đang dùng** (`real`: tune 595 / valid 399 / test_clean 400).
  - **SituatedQA**: bộ câu hỏi lấy từ Natural Questions của Google, đáp án phụ thuộc thời gian hoặc nơi chốn (ví dụ "who is the prime minister of australia?" kèm `date: 2012` → Julia Gillard). Bộ này **chỉ có câu hỏi và đáp án, không có văn bản đi kèm**, nên muốn dùng phải tự có cả Wikipedia. Mình **bỏ nửa này** vì chỉ 4/500 hàng có câu gold nằm trong trang của mình (`decisions/11` mục 1.4).
- **Kho văn bản của họ:** Wikipedia dump tháng 12/2021, **33,1 triệu chunk**, không có nhãn thời gian.
- **Câu hỏi:** 1.000 câu = TimeQA 500 (123 câu gốc + 377 câu biến thể) + SituatedQA 500 (120 + 380). Biến thể = người viết lại câu, đổi cách nêu thời gian, **đáp án giữ nguyên**. Mỗi câu có 1–2 câu văn gold evidence (không có id chunk).
- **File thật** đã tải: 1.244 hàng (TimeQA 624 + SituatedQA 620); 244 hàng `time_relation` rỗng là câu gốc chưa biến đổi; 12 cột: `id`, `original_dataset`, `original_id`, `original_question`, `original_answer`, `key_time`, `question`, `exact_time`, `time_relation`, `answer`, `gold_evidence_1`, `gold_evidence_2`.

**Ví dụ thật** (từ `test.csv`): cùng một sự kiện, ba cách nêu thời gian.

| Câu gốc | Biến thể `in` | Biến thể `between` |
|---|---|---|
| Who owned the Newton D. Baker House in Washington DC **in Dec 1986**? | …**in 1976**? | …**between 1980 and 1990**? |
| → Yolande Bebeze Fox | → Yolande Bebeze Fox | → Yolande Bebeze Fox |

Gold evidence (chung): *"In 1976, Yolande Bebeze Fox, the former Miss America 1951, bought the home from Straight…"*

Ví dụ loại `before`: *Who was the chief executive officer of Open Knowledge Foundation before April 2017?* → Pavel Richter; gold: *"Pavel Richter took on the role of CEO of Open Knowledge Foundation…"*

### 1.2. Bao nhiêu câu, bài test trên bộ nào, có chia train/test không

- Bài **dùng cả 1.000 câu để đo**; đây chính là **phần test** của TimeQA và SituatedQA gốc. Không có tập huấn luyện nào trong bài này, vì MRAG **không huấn luyện** (xem 1.6).
- Ghi chú chưa nói rõ số công bố nào tính trên cả 1.000 câu hay trên từng nửa 500 câu.
- **Mình dùng:** nửa TimeQA, bỏ câu `as of` / `by` / `around` / `from X` đứng một mình và câu có `first/last/earliest/latest`: còn **260 câu, 121 câu gốc, 117 trang**; dùng lại `dataset/full_dataset/pages.jsonl`. Phân bố: in 100, between 67, from…to 40, on 29, before 10, since 7, after 6, until 1.

### 1.3. Bài có nói kết quả không

Có (do tác giả tự báo cáo). Truy xuất, TimeQA, trên kho 33,1M:

| Phương pháp | AR@5 | ER@5 |
|---|---:|---:|
| Contriever | 49,9 | 28,7 |
| Contriever + reranker Gemma | 82,5 | 66,6 |
| **MRAG (tóm tắt top-5)** | **90,0** | **74,3** |

AR@k = có đáp án gold trong top-k; ER@k = có đoạn gold evidence trong top-k. QA (EM/F1 trên TimeQA, Llama3.1-8B, đọc 5 đoạn): RAG thường 44,0/52,8; MRAG 54,2/65,6.

### 1.4. Cơ chế của họ khác mình thế nào

```
MRAG: chấm điểm thời gian MỀM                 Mình: LỌC CỨNG rồi mới xếp hạng
------------------------------------------   -----------------------------------------
1. LLM tách câu hỏi: nội dung | ràng buộc TG  1. Query Profiler (LLM): T_req, bound
2. Contriever lấy 1.000 đoạn / 33,1M          2. Hybrid dense + BM25
3. Lọc từ khóa còn 100                        3. Loại chunk có start_time > T_req   <- chặn tương lai
4. Reranker đổi thứ tự (không bỏ đoạn nào)    4. Trong khoảng: Temporal_Score = 1.0
5. LLM viết 1 câu tóm tắt cho 5 đoạn đầu         ngoài khoảng: exp(-λ·Δnăm)
6. Điểm câu = ngữ nghĩa × hệ số thời gian     5. Final = W1·Semantic + W2·Temporal
   (hệ số 0,5..1 theo năm; không có năm = 0,5)
=> chunk của tương lai vẫn có thể lọt top-k   => chunk của tương lai không lọt (theo thiết kế)
```

Điểm khác cốt lõi: MRAG **nhân điểm** theo thời gian (đoạn sai thời điểm chỉ bị trừ điểm), mình **loại hẳn** đoạn bắt đầu sau mốc hỏi. Mình có thể đo thêm `leakage_rate` (tỉ lệ chunk của tương lai lọt vào kết quả), MRAG thì không có chỉ số này.

### 1.5. Dữ liệu của họ chứng minh cơ chế thế nào

- Cùng đáp án, nhưng **cách nêu thời gian bị đổi** (in / between / before…), nên hệ phải hiểu phần ràng buộc thời gian mới lấy đúng chứng cứ.
- Gold evidence là đúng câu văn đúng với mốc đó, nên đo được **ER@k** (lấy đúng bằng chứng, không chỉ khớp chuỗi đáp án).
- **Chưa đủ:** không có chunk "đúng chủ đề nhưng sai thời điểm" được đánh dấu, nên không đo rò rỉ tương lai; gold chọn từ top-20 của chính Contriever + Gemma, có thể thiên về họ retriever này (khoảng 12,7% bổ sung tay).

### 1.6. Hỏi đáp thêm

**"Mình đang dùng TimeQA à?"** Có. `real` là TimeQA; TempRAGEval lấy phần test của TimeQA cho nửa đầu, nên nửa TimeQA chồng với trang mình đã có.

**33,1 triệu chunk thì load sao?** Không load. Họ dựng sẵn chỉ mục (vector tính một lần, tìm gần nhất khi hỏi) và cần nhiều GPU (4×L40S). Mình **thu hẹp kho** về đúng các trang của 260 câu (117 trang, dùng lại `pages.jsonl`). Hệ quả: nhiệm vụ dễ hơn nhiều (ít nhiễu hơn), nên **số tuyệt đối của mình sẽ cao giả tạo so với bảng của họ**; chỉ so công bằng khi chạy cả baseline của họ (BM25, Contriever, reranker, MRAG) trên cùng kho nhỏ đó.

**Hiện tại của mình là bao nhiêu?** 556 trang (203 tune + 167 valid + 186 test_clean), khoảng **16.740 chunk** (5.995 / 5.063 / 5.682), 1.394 câu hỏi (595 / 399 / 400). Gấp khoảng 2.000 lần nhỏ hơn kho của họ.

**MRAG "không huấn luyện" là sao, đầu ra là top-chunk thì không cần LLM à?** Không phải vậy. "Không huấn luyện" (training-free) nghĩa là **không tinh chỉnh (fine-tune) trọng số mô hình nào**: Contriever, reranker Gemma, Llama3.1 đều dùng nguyên bản có sẵn. MRAG **có dùng LLM**: tách câu hỏi thành nội dung và ràng buộc thời gian, rút từ khóa, viết câu tóm tắt cho 5 đoạn đầu; sau đó LLM đọc top đoạn để trả lời (EM/F1). Phần "luyện" duy nhất trong bảng là **TIMO** (LLaMA2-13B tinh chỉnh thời gian), dùng làm đối chứng. Hệ của mình cũng không huấn luyện gì.

**Mấy quan hệ in, between, before… hệ của mình có xử lý được không?** Có phần lớn. Prompt Query Profiler v2 (`profiler_m1.md`) xử lý:
- `in`, `on`, `between X and Y`, `from X to Y` → `bound = exact` (một mốc hoặc `t_start`–`t_end`);
- `after`, `since`, `following` → `bound = after`;
- `before`, `until`, `prior to` → `bound = before`;
- thời gian tương đối ("last week", "now") → đổi sang ngày tuyệt đối từ `T_now`.

**Chưa xử lý:** `as of`, `by`, `around`, `from X` đứng một mình và thứ tự `first/last/earliest/latest` (hệ chưa có trường thứ tự), nên 260 câu đã loại những câu này. Mình **chưa đo riêng kết quả theo từng quan hệ** (chưa có bảng này); đo trên TempRAGEval sẽ cho bảng đó.

---

## 2. Cơ chế 2: TG-RAG và bộ ECT-QA

### 2.1. Bộ dữ liệu có gì

- **Phải, là dữ liệu tài chính.** Nhưng **không phải bài báo**: là **bản ghi lời (transcript) các cuộc gọi báo cáo thu nhập** (earnings call), nơi ban lãnh đạo công ty đại chúng trình bày kết quả kinh doanh theo quý, cào từ Motley Fool. Chỉ giữ phần phát biểu chuẩn bị sẵn (prepared remarks), bỏ phần hỏi đáp với nhà phân tích. Văn phong khuôn mẫu, nhiều con số.
- **Quy mô:** 480 transcript của 24 công ty thuộc 5 ngành, giai đoạn 2020–2024, khoảng 1,58 triệu token. Dữ liệu thật: `base.jsonl.gz` 7,9 MB + `new.jsonl.gz` 1,9 MB (đã kiểm 2026-11-01).
- **Chia thành hai phần:** corpus gốc 2020–2023 (384 tài liệu) và phần thêm 2024 (96 tài liệu). Dùng để thử cập nhật tăng dần.
- **Ví dụ thật** (từ dữ liệu, ghi ở `02_REPRODUCIBLE_METHODS.md`):

  | Trường | Giá trị |
  |---|---|
  | Câu hỏi | *What was EOG Resources, Inc.'s free cash flow in each quarter for 2021-Q4, 2022-Q1, and 2022-Q2?* |
  | Đáp án (văn bản) | `"$2 billion, $2.3 billion, and nearly $1.3 billion."` |
  | Kiểu | liệt kê, 3 bước suy luận, mỗi quý một bằng chứng lấy từ transcript của đúng quý đó |
  | Bằng chứng | danh sách `evidence_list` trỏ về các transcript |

  Các ví dụ khác trong bài: *Which quarter saw the highest deferred revenue growth for Autodesk from Q3 2022 to Q3 2023?*; *What was Western Digital's revenue in each quarter from 2023 Q1 to Q3?*; câu trừu tượng: *How did energy companies navigate cost pressures and enhance profitability across 2024?*
- Chưa có đoạn trích transcript thật trong ghi chú (chưa tải ra xem); chỉ biết định dạng chung.

### 2.2. Bao nhiêu câu, test trên bộ nào, có chia train/test không

- **1.005 câu cụ thể** (`local_base` 656 + `local_new` 349) và **100 câu trừu tượng** (`global_base` 72 + `global_new` 28); tổng 1.105. Bài ghi 1.005 ở chỗ này và 1.105 ở chỗ khác; kiểm file thật thì đều đúng (1.105 là tổng hai nhóm).
- Phân loại câu cụ thể: một mốc 483, nhiều mốc 321, thời gian tương đối 201; so sánh 282, liệt kê 462, **không có đáp án 261** (hệ đúng phải từ chối).
- **Không chia train/test**: các hệ đều không huấn luyện, dùng cả bộ để đo. Chạy ba tổ hợp: câu gốc trên corpus gốc; câu gốc trên corpus đã thêm 2024 (kiểm có bị nhiễu không); câu mới (về 2024) trên corpus đã thêm.

### 2.3. Bài có nói kết quả không

Có (tự báo cáo). Câu cụ thể, câu gốc trên corpus gốc, tỉ lệ **Correct**:

| Hệ | Correct | Refusal | Incorrect |
|---|---:|---:|---:|
| LLM-GT (đưa thẳng gold evidence, cận trên) | 0,902 | 0,023 | 0,075 |
| NaiveRAG | 0,385 | 0,325 | 0,290 |
| HippoRAG2 | 0,410 | 0,345 | 0,245 |
| GraphRAG | 0,405 | 0,280 | 0,315 |
| **TG-RAG** | **0,599** | 0,191 | 0,210 |

Câu trừu tượng: TG-RAG thắng GraphRAG / HippoRAG / LightRAG với win rate 0,83 / 0,82 / 0,99. Có thêm bảng chi phí index (token) và kết quả trên corpus đã cập nhật. Bài tự mâu thuẫn ở vài chỗ (0,599 với 0,587; chi phí index của GraphRAG).

### 2.4. "Correct" của họ là gì, ground truth ra sao

- **Ground truth:** mỗi câu có một **đáp án văn bản** (một chuỗi, ví dụ `"$2 billion, $2.3 billion, and nearly $1.3 billion."`) và danh sách bằng chứng; câu `unanswerable` có đáp án là chữ `unanswerable`.
- **Cách chấm:** một LLM làm judge (**đã xác nhận trong bài, §V-C:** GPT-4o-mini; xem mục 5) **tách đáp án dự đoán thành từng ý (fact)**, so từng ý với đáp án chuẩn rồi gán một trong ba nhãn:
  - **Correct**: các ý khớp đáp án chuẩn (prompt yêu cầu khớp chính xác trừ khi nghĩa tương đương rõ ràng);
  - **Refusal**: hệ từ chối ("không đủ thông tin");
  - **Incorrect**: có đáp án nhưng sai.
  Ba nhãn cộng lại bằng 1. Có thêm ROUGE-L và token F1 (tính bằng mã, không cần LLM).
- Chưa rõ trong ghi chú: trả đúng một phần (3 mốc đúng 2) tính thế nào. Cần đọc prompt chấm trong repo trước khi cài.
- Khác của mình: mình chấm sự kiện theo `exact`, F1 tập hợp, thứ tự (bằng luật), chặt hơn "Correct" của họ. Số Correct của họ **không** so trực tiếp với EM/F1 của mình.

### 2.5. Cơ chế của họ khác mình thế nào

```
TG-RAG (đồ thị 2 tầng + báo cáo theo nút thời gian)    Mình (timeline v9, Boomerang)
-----------------------------------------------------   ----------------------------------------
1. LLM trích (thực thể, quan hệ, mốc) từ mỗi chunk      1. Vector tìm NÚT VÀO (sự kiện liên quan)
2. Cây thời gian: năm > quý > tháng > tuần > ngày       2. GraphDB đi theo thời gian từ nút vào
3. LLM viết BÁO CÁO cho MỖI nút thời gian               3. Trả bộ ba gọn (< ~1K token)
   (5–10 finding, ~800–1.500 token ra mỗi báo cáo)      4. Con trỏ Chunk_ID quay về VectorDB
4. Truy vấn: Personalized PageRank (damping 0,85,          lấy văn bản gốc khi cần
   top_k 50) -> đọc báo cáo + chunk                      (không viết báo cáo cho từng nút)
=> nặng lúc nạp; dữ liệu mới thì viết lại mọi nút tổ tiên  => nhẹ lúc nạp; đồ thị là chỉ mục, không là văn bản
```

### 2.6. Dữ liệu của họ chứng minh cơ chế thế nào

- Cùng **một chỉ số lặp qua nhiều quý** (free cash flow 2021-Q4, 2022-Q1, 2022-Q2), nên đáp án là cả một chuỗi theo thứ tự thời gian, đúng bản chất "diễn biến".
- Có **kịch bản cập nhật tăng dần** (thêm 2024 rồi hỏi lại câu cũ lẫn câu mới) và cận trên LLM-GT.
- **Chưa đủ:** không có gold timeline từng sự kiện; chấm bằng LLM judge theo từng ý, nên không đo trực tiếp độ phủ và thứ tự của chuỗi. Muốn đo như mình thì phải dựng oracle từ `evidence_list`.

### 2.7. Khác dữ liệu của mình

| | ECT-QA | Mình (`timeline_gold`) |
|---|---|---|
| Miền | Tài chính (transcript earnings call) | Wikipedia: tiểu sử, đội bóng, chức vụ |
| Đơn vị thời gian | Quý, năm; lặp đều giữa các công ty | Sự kiện bất quy tắc, năm/tháng/ngày |
| Câu hỏi | GPT-4o-mini sinh, mức người duyệt chưa rõ | Dựng từ TimeQA, đối chiếu lịch sử sửa đổi |
| Đáp án | Văn bản, chấm LLM (Correct/Refusal/Incorrect) | Danh sách sự kiện có thứ tự, chấm luật (exact, F1, thứ tự) |
| Quy mô | 480 tài liệu, 1.105 câu | 556 trang, 1.241 câu (1.019 reliable) |
| Giấy phép | Chưa rõ (nguồn Motley Fool) | Wikipedia CC BY-SA, TimeQA BSD-3 |

Ý nghĩa: ECT-QA cho biết hệ **có sang miền khác được không**; số của mình trên Wikipedia là bộ chính.

---

## 3. Cơ chế 3: MemoryAgentBench (FactConsolidation) và LongMemEval

### 3.1. MemoryAgentBench và FactConsolidation là gì

**MemoryAgentBench** (arXiv 2507.05257) là bộ đo trí nhớ của agent LLM theo kiểu **nạp dần từng đoạn rồi mới hỏi** (giống nhiều lượt hội thoại). Có bốn năng lực: truy xuất chính xác, học lúc chạy, hiểu tầm dài, và **giải quyết xung đột (Conflict Resolution)**. Phần xung đột là **FactConsolidation**: nhiều fact, **fact đến sau ghi đè fact đến trước**, hỏi lại giá trị mới.

- **Cách dựng:** lấy các cặp chỉnh sửa phản thực (counterfactual) của bộ **MQuAKE**: một fact thật cộng một bản viết lại cố ý mâu thuẫn, đặt sau để mô phỏng một lần cập nhật. Nhiều cặp được nối thành ngữ cảnh dài; **mỗi fact có số thứ tự** (số lớn = mới hơn).
- **Ngữ cảnh:** 6K / 32K / 64K / 262K token. Trên Hugging Face (`ai-hyz/MemoryAgentBench`, MIT, Parquet, khoảng 76,6 MB cả bộ) split `Conflict_Resolution` có 8 dòng; mỗi dòng có `context` (chuỗi rất dài), `questions`, `answers`, `metadata`. 8 dòng = 2 biến thể (SH/MH) × 4 độ dài, **đã xác nhận** qua 8 file cấu hình YAML của repo (mục 5.3).
- **Ví dụ thật:** bài không in mẫu fact, nhưng đã xem được dòng 0 của split qua Hugging Face datasets-server: xem mục 5.3 (có ví dụ thật). Minh họa rút gọn **tự dựng** dưới đây chỉ để thấy hình dạng:
  ```
  [12]  The head of government of Country R is Person A.
  ...
  [847] The head of government of Country R is Person D.     <- số lớn hơn, ghi đè [12]
  Q: Who is the head of government of Country R?   ->  Person D
  ```

### 3.2. "1 bước" và "nhiều bước"

- **Một bước (SH, single-hop):** trả lời chỉ cần **một fact** (giá trị hiện tại của một quan hệ), ví dụ "ai là người đứng đầu chính phủ của nước R?".
- **Nhiều bước (MH, multi-hop):** phải **nối ít nhất hai fact**, và có thể một mắt xích đã bị ghi đè. Ví dụ thật trong dữ liệu (mục 5.3): *"What is the country of citizenship of the spouse of the author of Our Mutual Friend?"* cần 3 mắt xích (tác giả → người phối ngẫu → quốc tịch), và **mỗi mắt xích đều có một fact bị ghi đè**. Câu hỏi lấy từ MQuAKE, vốn là bộ câu hỏi đa bước.
- Mỗi loại **100 câu**, tổng 200 câu.

### 3.3. Bao nhiêu câu, kết quả, train/test

- 100 + 100 câu. **Không chia train/test**; các hệ chạy cả 200 câu (không huấn luyện). Đo bằng **SubEM** (câu trả lời chứa đáp án chuẩn như một chuỗi con thì được 1 điểm).
- Kết quả (tự báo cáo): SH: GPT-4o 60,0; BM25 56,0; HippoRAG-v2 54,0; Mem0 18,0. MH: mọi hệ ≤ 6,0 (gần chạm sàn), nên MH khó dùng để xếp hạng. Chưa rõ mỗi số ứng với mức độ dài nào.

### 3.4. Cơ chế của họ khác mình thế nào

```
FactConsolidation                                   Mình (Evolution ≠ Falsehood)
------------------------------------------------   --------------------------------------------------
chỉ có THỨ TỰ số (không có ngày)                    có mốc thời gian
"fact sau ghi đè fact trước"                        Evolution: đóng end_time (vẫn trả lời câu lịch sử)
prompt dặn: ưu tiên fact mới                        Falsehood: invalidated_at (lọc cứng, cảnh báo)
chỉ hỏi giá trị CUỐI                                hỏi cả "tại thời điểm X trước đây"
không có "sai từ đầu"                               phân biệt tiến hóa với sai từ đầu
```

### 3.5. Dữ liệu của họ chứng minh cơ chế thế nào

- Có **cả fact cũ lẫn fact mới trong cùng ngữ cảnh**, phân biệt bằng số thứ tự; câu hỏi buộc trả giá trị mới.
- **Chỉ chạm một nửa cơ chế của mình** (Evolution, giá trị mới nhất). Không có câu hỏi lịch sử, không có Falsehood, không có mốc thời gian thật (muốn dùng phải gán `start_time` giả theo thứ tự, nên các thành phần thời gian của mình hầu như không kích hoạt). Điểm số chủ yếu đo bước phát hiện hai fact cùng (chủ thể, quan hệ).

### 3.6. Chỉnh sửa trong bộ này có "sửa một phần" như Wikipedia không?

**Không.** Đây là điểm khác lớn nhất với dữ liệu của mình:
- Mỗi fact là **một câu ngắn**; cập nhật = **thay nguyên fact** bằng bản viết lại. Không có chuyện sửa một phần của một đoạn văn dài.
- **Không có trang (page)**: các fact nối thành một chuỗi dài phẳng rồi được cắt thành chunk 512 token khi nạp, cắt theo độ dài chứ không theo trang hay đoạn như Wikipedia.
- Dữ liệu của mình: thay đổi thật trên từng trang Wikipedia (S0 → S1), có chỉnh sửa một phần chunk, giữ lại phần không đổi, chia theo trang. Đó là chỗ đo được "98% chunk giữ nguyên sau một lần sửa nhỏ" mà bộ của họ không có.
- (Điểm này suy từ mô tả trong bài, **chưa xác nhận trên dữ liệu thật** vì chưa tải split `Conflict_Resolution`.)

### 3.7. LongMemEval là gì, vì sao là ứng viên thứ hai

- **LongMemEval** (arXiv 2410.10813, ICLR 2025, MIT): **500 câu** hỏi về **lịch sử chat dài giữa người dùng và trợ lý AI** (không phải Wikipedia). Năm năng lực: trích thông tin, suy luận nhiều phiên, **cập nhật tri thức (`knowledge-update`, khoảng 16% ≈ 80 câu)**, suy luận thời gian (`temporal-reasoning`, khoảng 27%), từ chối. Mỗi câu kèm lịch sử khoảng 115K token (bản S), có `haystack_dates` (ngày mỗi phiên) và `question_date`, đáp án chấm bằng GPT-4o.
- **Phần `knowledge-update`:** thông tin cá nhân của người dùng đổi theo thời gian (người dùng nói một điều ở phiên trước, đổi ở phiên sau), hỏi giá trị hiện tại. **Có ngày thật của phiên**, nên gần mốc thời gian hơn FactConsolidation.
- Vì sao chưa chọn làm trước: là **hội thoại**, không phải văn bản dài như Wikipedia; tải nặng hơn (lớn); số câu từng loại chỉ xấp xỉ, phải đếm từ JSON.
- Vì sao vẫn nên có: đo được cả cập nhật lẫn thời gian, và khung của họ (mở rộng khóa bằng fact, `infer_time_range` suy ra khoảng thời gian rồi lọc) cài được cho cả Cơ chế 1 và 3.

### 3.8. Khác dữ liệu của mình

| | FactConsolidation | Mình (Cơ chế 3) |
|---|---|---|
| Bản chất thay đổi | Phản thực tổng hợp (fact thật bị viết lại thành sai) | Thay đổi thật trên Wikipedia (S0 → S1) |
| Mốc thời gian | Số thứ tự | Có ngày; `end_time`, `invalidated_at` |
| Đơn vị | Câu đơn, nối thành chuỗi phẳng | Chunk trong từng trang, sửa một phần |
| Evolution vs Falsehood | Không phân biệt | Có cả hai |
| Câu hỏi | 100 một bước + 100 nhiều bước, chỉ hỏi giá trị cuối | 147–160 câu mỗi tập, hỏi cả cũ lẫn mới |
| So với hệ khác | Có bảng sẵn (Mem0, HippoRAG-v2…) | Phải tự chạy baseline (Plain RAG, replace-all, keep-all) |
| Tri thức tham số | Đảo ngược (fact mới là bịa, LLM dễ trả fact thật cũ) | LLM đã biết nhiều Wikipedia nên freshness có thể cao giả |

Hai nguồn **bổ sung nhau**: FactConsolidation là cổng so với văn liệu (có số công bố); dữ liệu Wikipedia của mình đo được các luận điểm riêng (Evolution ≠ Falsehood, giữ lịch sử, truy vấn lịch sử, chi phí nạp).

---

## 4. Việc kế tiếp (chưa làm, chờ bạn)

| # | Việc | Cần |
|---|---|---|
| 1 | Cơ chế 1: cài MRAG theo `02_REPRODUCIBLE_METHODS.md` mục 1.1, chạy trên 260 câu / 117 trang; đo tỉ lệ gold chứa đáp án trước khi báo `hit@k` | Dữ liệu đã có; cần lệnh chạy |
| 2 | Cơ chế 2: tải repo `hanjiale/Temporal-GraphRAG` (chưa xác nhận còn tải được và đủ dữ liệu), đọc prompt chấm "Correct" | Lệnh tải |
| 3 | Cơ chế 3: tải split `Conflict_Resolution` của `ai-hyz/MemoryAgentBench` (MIT, công khai) để in ví dụ thật và xem cách tách fact | Lệnh tải |
| 4 | Kiểm giấy phép trước khi đưa dữ liệu của họ vào `tam-bench`: TempRAGEval (ba nguồn mâu thuẫn), ECT-QA (chưa rõ; nguồn Motley Fool) | Quyết định của bạn |

**Chưa kiểm, đừng trích như sự thật:** xem mục 5.6 (danh sách đã cập nhật sau khi đọc trực tiếp bài và mã).

---

## 5. Đọc trực tiếp bài và mã: bộ nào vừa đủ làm, chấm thế nào, muốn công bằng cần gì

> Ghi 2026-11-30. Phần này **đọc trực tiếp** bản HTML của bài, mã chấm trên GitHub và dữ liệu trên Hugging Face (không dựa ghi chú cũ). Mỗi khẳng định kèm nguồn; chỗ không tìm thấy ghi rõ "không tìm thấy". Chưa chạy gì. Chỗ nào mâu thuẫn với các mục 1–4 phía trên thì **mục 5 đúng hơn**.

### 5.1. Bộ nào vừa đủ để làm

| Bài / bộ | Kích thước phải xử lý | Chấm cần gì | Làm công bằng được đến đâu | Kết luận |
|---|---|---|---|---|
| **MRAG / TempRAGEval** | 260 câu, 117 trang (mình tự có); file câu hỏi 572 kB (HF). Kho gốc 33,1M chunk **không** có hướng dẫn tải trong repo, không có kích thước GB, không có bản nhỏ | EM, F1 (luật, không cần LLM); AR@k, ER@k (luật, cần kho + xếp hạng); LLM chỉ để sinh đáp án | Phải **chạy lại baseline và MRAG trên cùng kho thu nhỏ**. AR/ER trên kho nhỏ bị thổi phồng, không so được với bảng 33,1M. Chưa thấy prompt (`prompts.py`), `metriever.py`, `reader.py` (chưa đọc) | **Làm được ngay**, nhưng chỉ so khoảng cách giữa các hệ cùng kho |
| **TG-RAG / ECT-QA** | Câu hỏi: `local_base` ~0,9 MB; corpus 2 tệp `.jsonl.gz` (kích thước chưa đo; ghi chú cũ nói khoảng 10 MB). Chi phí index base 384 tài liệu của TG-RAG: 6,3M token vào / 7,1M token ra (Bảng III) | Correct/Refusal/Incorrect (cần **GPT-4o-mini làm judge**, prompt cho nhãn Correct **không công bố**); ROUGE-L, token F1 (luật) | Số Correct của họ **không tái lập y hệt** được vì thiếu prompt judge cho câu có đáp án. Có thể so ROUGE-L / token F1 và tự định nghĩa judge, ghi rõ khác biệt | **Làm được**, chấm bằng token F1 / ROUGE-L là chính; câu trừu tượng không có đáp án gold |
| **MemoryAgentBench / FactConsolidation** | 8 dòng × 100 câu = 800 câu (SH/MH × 6K/32K/64K/262K); cả bộ MemoryAgentBench 76,6 MB, split này chưa có dung lượng riêng | **SubEM (luật, không LLM, không judge)** | Điều kiện nạp và chấm đều có trong repo (mục 5.3, 5.5); công bằng nhất trong ba bộ | **Dễ nhất và công bằng nhất**; nên dùng 32K/64K/262K có số ở Bảng 10 |
| LongMemEval (`knowledge-update`) | `oracle` 15,4 MB, `S` 277 MB, `M` 2,74 GB (tổng 3,03 GB) | GPT-4o-2024-08-06 yes/no, temperature 0 | Phải dùng cùng judge GPT-4o mới so được; số câu KU phải đếm từ JSON | Làm sau; dùng bản `oracle` hoặc `S` |

### 5.2. Giải thích ý nghĩa từng chỉ số

**Nhóm truy xuất (bài MRAG)** — đo "lấy đúng đoạn văn không", chưa nói đến đáp án:
- **AR@k (Answer Recall)** — tỉ lệ câu hỏi mà **trong top-k đoạn lấy về có chứa đáp án gold**. Ví dụ AR@5 = 90 nghĩa là 90% câu có ít nhất một đoạn trong 5 đoạn đầu chứa chuỗi đáp án. Nhược điểm: đoạn chứa đáp án vẫn có thể là đoạn sai thời điểm (cùng một cái tên xuất hiện ở năm khác).
- **ER@k (Evidence Recall)** — tỉ lệ câu có ít nhất một **đoạn gold evidence** (đoạn do người gán nhãn xác nhận là bằng chứng đúng) trong top-k. Chặt hơn AR@k vì đòi đúng đoạn. Mình tương đương **`hit@k`**.
- Cách tính trong mã: một đoạn được coi là gold nếu **chứa bất kỳ câu gold nào**; khớp qua hàm `has_answer` (token hóa, chưa đọc chi tiết). Cả hai chỉ xét tối đa 1.000 đoạn truy xuất, k ∈ {1, 5, 10, 20, 50, 100}.

**Nhóm đáp án ngắn (MRAG, FactConsolidation)** — đo đáp án cuối do LLM sinh ra:
- **EM (Exact Match)** — đúng khi đáp án sinh ra **giống hệt** một đáp án gold sau khi chuẩn hóa (hạ chữ thường, bỏ dấu câu, bỏ mạo từ a/an/the, gộp khoảng trắng). Rất chặt: "Boris Johnson" khác "Johnson".
- **F1 (token)** — độ trùng **từ** giữa đáp án sinh ra và gold: P = số từ trùng / số từ dự đoán, R = số từ trùng / số từ gold, F1 = 2PR/(P+R); lấy giá trị lớn nhất theo các gold. Mềm hơn EM: đúng một phần vẫn được điểm.
- **SubEM (Substring EM)** — đúng nếu **đáp án gold nằm trong câu trả lời** như một chuỗi con (sau chuẩn hóa). Lỏng hơn EM: trả lời dài vẫn đúng nếu có chứa đáp án; cũng vì vậy có thể "đúng" khi liệt kê cả giá trị cũ lẫn mới, hoặc "no" khớp trong "not" (không có ranh giới từ). Tương đương **`contains`** của mình.

**Nhóm chấm bằng LLM (ECT-QA, LongMemEval)**:
- **Correct / Refusal / Incorrect (ECT-QA)** — judge GPT-4o-mini tách đáp án thành từng ý (số, sự kiện…) rồi so với đáp án gold và evidence: **Correct** = ý đúng và đúng phạm vi thời gian; **Refusal** = hệ nói rõ không đủ bằng chứng để trả lời; **Incorrect** = sai, không có căn cứ hoặc bịa. Ba tỉ lệ cộng lại bằng 1. Ngưỡng đúng một phần: **không tìm thấy**. Tương đương `matches_gold`/`verdict` + `refusal_quality` của judge mình, nhưng định nghĩa khác nên **không so số trực tiếp**.
- **ROUGE-L** — độ trùng chuỗi con chung dài nhất giữa đáp án sinh ra và đáp án gold (chấm bằng luật, không LLM).
- **Token F1** — như F1 phía trên, tính theo token (chi tiết chuẩn hóa: không tìm thấy).
- **Win rate (câu trừu tượng)** — hai hệ trả lời cùng câu, judge chọn bên thắng theo Comprehensiveness (đầy đủ), Diversity (đa dạng góc nhìn), Temporal Coverage (phủ trục thời gian) rồi Overall. Win rate = tỉ lệ câu hệ này thắng. Cách tránh thiên vị thứ tự (đảo A/B): **không tìm thấy**.
- **Accuracy của LongMemEval** — GPT-4o đọc câu hỏi, đáp án gold và câu trả lời, trả "yes/no"; accuracy = tỉ lệ "yes". Với `knowledge-update` prompt dặn: coi là đúng khi **đáp án đã cập nhật** là đáp án yêu cầu.
- **Index token cost** — tổng token LLM tiêu tốn khi dựng chỉ mục (Bảng III) và khi thêm dữ liệu mới (Bảng IV), tách riêng prompt và completion.

### 5.3. Dữ liệu thật của FactConsolidation (xem qua Hugging Face datasets-server, dòng 0 `factconsolidation_mh_6k`)

- **Định dạng `context`:** dòng đầu `Here is a list of facts:`, sau đó mỗi dòng một fact dạng `N. <câu>.` với N từ 0 (dòng 0 có 455 fact). Fact cũ số nhỏ, fact mới số lớn. Trường: `context`, `questions` (100 câu), `answers` (danh sách danh sách), `metadata` (có `qa_pair_ids`, `question_types`, `source`...).
- **Ví dụ 1 (nhiều bước, 3 mắt xích, mỗi mắt xích có một cặp mâu thuẫn):** *What is the country of citizenship of the spouse of the author of Our Mutual Friend?* → `Belgium`.
  - `107. The author of Our Mutual Friend is Charles Dickens.` và `146. … is Charles Darwin.` → lấy Darwin (số lớn hơn)
  - `164. Charles Darwin is married to Emma Darwin.` và `335. … is married to Amala Paul.` → Amala Paul
  - `294. Amala Paul is a citizen of India.` và `322. … is a citizen of Belgium.` → Belgium
- **Ví dụ 2:** *In which location did the spouse of Igor of Kiev pass away?* → `Rodez` (`125. Olga of Kiev died in the city of Kyiv.` bị `450. … died in the city of Rodez.` ghi đè).
- **Ví dụ 3:** *Which country is the birthplace of the sport associated with Steve Sax?* → `Italy`.
- **Nhận xét:** fact viết lại là **phản thực** (Charles Darwin bị gán làm tác giả Our Mutual Friend), và mỗi câu có 1–3 cặp mâu thuẫn. Đây là dữ liệu tổng hợp, không phải thay đổi thật trong thời gian.
- **Một bước / nhiều bước (xác nhận từ bài, Mục 3.1):** SH "requiring direct factual recall (e.g., Which country was tool AA created in?)"; MH "requiring inference over multiple facts (e.g., What is the location of death of the spouse of person BB?)".

### 5.4. Điều kiện để so công bằng với họ

**MRAG / TempRAGEval**
1. Cùng kho (kho nhỏ 117 trang) cho **mọi** hệ kể cả baseline của họ; không dùng số 33,1M của họ để đặt cạnh.
2. EM: hàm chuẩn hóa DrQA (NFD, bỏ dấu câu ASCII, hạ chữ, bỏ a/an/the) rồi so `in` danh sách gold (khớp hoàn toàn, không chuỗi con). F1: tách từ theo khoảng trắng, hạ chữ.
3. Loại hàng có `time_relation` rỗng (theo README của họ; mình đã loại).
4. Họ chọn **số đoạn đưa cho LLM theo kết quả tốt nhất trên chính tập đánh giá** (chú thích Bảng 3: "best number of passages for Llama models") và không có tập dev; nên mình cố định k trước, không chọn theo kết quả.
5. Cùng LLM đọc (GPT-4o-mini hoặc Llama3.1-8B), 10 ví dụ trong prompt ("We use 10 examples in prompts", §5.1), cùng sinh với nhiệt độ cố định (mã vLLM của họ dùng temperature 0,2, top_p 0,95).
6. Mình đo thêm `leakage_rate` và `hit@k` (ER@k); chỉ ER@k đặt cạnh được, và chỉ giữa các hệ cùng kho.

**TG-RAG / ECT-QA**
1. Dùng **cùng GPT-4o-mini** trả lời và chấm, **cùng Gemini-2.5-flash-lite** index nếu muốn so chi phí; embedding `text-embedding-3-small` (§V-D). Nếu đổi LLM thì ghi rõ chênh lệch có phần do LLM.
2. Chạy đúng tổ hợp: Bảng III là câu gốc (656 câu) trên corpus gốc (384 tài liệu); Bảng IV thêm 96 tài liệu 2024 và 349 câu mới. Chạy một công ty hay một ngành thì không so được với số công bố.
3. **Prompt judge cho nhãn Correct không công bố** (prompt công bố chỉ dành cho câu unanswerable: đếm `correctly refusal` / `incorrect`). Mình phải tự viết judge theo định nghĩa của họ ("factual claims accurately supported by the evidence and matching the required temporal scope"), nên số Correct của mình **không trùng định nghĩa**. Dùng ROUGE-L và token F1 làm số so chính, Correct làm số tham khảo.
4. Prompt trả lời trong repo (`prompts.yaml`, `local_rag_response`) **khác bài**: repo chỉ từ chối khi "truly have no relevant information"; bài yêu cầu từ chối khi bằng chứng không rõ. Chọn một bên và ghi lại.
5. Câu trừu tượng (100 câu) **không có đáp án gold**, chỉ có vai (`role`) và loại: chỉ so được win rate cặp đôi khi chạy lại cả đối thủ; công thức win rate và cách đảo thứ tự A/B không có trong bài.
6. Repo **không có script đánh giá**: toàn bộ phần chấm phải tự cài.

**FactConsolidation**
1. Dùng đủ 8 dòng, cùng 100 câu và thứ tự câu; **chunk bằng NLTK `sent_tokenize` + đếm token `tiktoken` (gpt-4o-mini)**, gom câu tới khi vượt `chunk_size`.
2. **Mâu thuẫn chưa giải quyết:** bài ghi chunk **512** cho FactConsolidation (Mục 4.1, Bảng 15) nhưng cả 8 file YAML ghi `chunk_size: 4096`. Phải báo cáo rõ mình dùng giá trị nào (hoặc chạy cả hai).
3. Giao thức: nạp hết chunk **rồi mới hỏi**, hệ không thấy câu hỏi khi nạp; LLM trả lời GPT-4o-mini; `max output tokens = 10`; SubEM.
4. Hệ time-aware **chỉ được dùng tín hiệu mà baseline cũng có** (số thứ tự fact): không thêm ngày thật hoặc ngày giả chỉ cho hệ của mình, không đổi luật ưu tiên trong prompt chỉ cho hệ mình (Phụ lục K.2: đổi luật làm điểm đổi).
5. Prompt của họ dặn: *"the newer fact has larger serial number"*, *"by finding the newest fact with larger serial number"*, *"only from the knowledge pool … rather than the real facts in real world"* (`utils/templates.py`).
6. Chưa kiểm: `sent_tokenize` có thể tách số thứ tự "N." khỏi câu fact; cần thử trước khi chạy.

### 5.5. Bảng kết quả của họ ứng với cấu hình nào

- **FactConsolidation (Phụ lục E.4, Bảng 10), SubEM %, SH → MH, theo độ dài 32K / 64K / 262K:**

  | Hệ | SH | MH |
  |---|---|---|
  | GPT-4o | 88 / 85 / 60 | 10 / 13 / 5 |
  | GPT-4o-mini | 63 / 58 / 45 | 10 / 5 / 5 |
  | GPT-4.1-mini | 82 / 72 / 36 | 7 / 9 / 5 |
  | Gemini-2.0-Flash | 49 / 62 / 30 | 7 / 9 / 3 |
  | Claude-3.7-Sonnet | 46 / 45 / 43 | 2 / 2 / 2 |
  | Mem0 | 22 / 8 / 18 | 3 / 2 / 2 |
  | Cognee | 39 / 31 / 28 | 4 / 5 / 3 |

  Bảng 3 (số tôi từng ghi ở mục 3.3: GPT-4o 60,0 / 5,0, Mem0 18,0 / 2,0, …) **trùng với cột 262K của Bảng 10**, nên Bảng 3 có nhiều khả năng là 262K (suy luận, bài không nói rõ). Bảng 5: o4-mini SH 100,0 / 61,0 và MH 80,0 / 14,0 ở 6K / 32K.
- **ECT-QA:** Bảng III câu gốc / corpus gốc (Correct TG-RAG 0,599); Bảng IV sau khi thêm 2024 (Correct 0,587 câu gốc; 0,617 câu mới). **Hai số 0,599 và 0,587 không mâu thuẫn:** khác thiết lập (corpus gốc so với corpus đã cập nhật). **Chi phí index** (Bảng III, base, token vào / ra): GraphRAG 37,1M / 17,7M; LightRAG 17,1M / 9,0M; HippoRAG2 3,2M / 1,1M; TG-RAG 6,3M / 7,1M. **Chi phí cập nhật** (Bảng IV, thêm 96 tài liệu): GraphRAG 30,0M / 7,8M; LightRAG 4,6M / 2,6M; HippoRAG2 0,8M / 0,3M; TG-RAG 1,6M / 2,0M. Ghi chú cũ coi hai bảng là mâu thuẫn là **nhầm**: một bảng là index, một bảng là cập nhật.
- **MRAG:** Bảng 2 (truy xuất) và Bảng 3 (QA) tính trên hai tập con TimeQA và SituatedQA riêng, không có cột gộp 1.000 câu trong văn bản đọc được; Bảng 4 (Phụ lục D) ghi 500 câu mỗi tập, **chưa kiểm chứng** (chỉ qua tóm tắt).

### 5.6. Cập nhật điều đã sửa, và điều vẫn chưa kiểm

**Đã xác nhận / sửa so với các mục trước:**
- Judge ECT-QA = GPT-4o-mini (§V-C); GPT-4o-mini cũng trả lời (§V-D); index Gemini-2.5-flash-lite; embedding `text-embedding-3-small`.
- 8 dòng split `Conflict_Resolution` = 8 cấu hình SH/MH × 6K/32K/64K/262K, mỗi dòng 100 câu (800 câu tổng).
- EM của MRAG khớp hoàn toàn (không phải chuỗi con); SubEM của MemoryAgentBench là chuỗi con.
- MRAG "training-free": không có huấn luyện; số `# QFS` và số đoạn đọc được chọn trên cùng tập đánh giá, **không có tập dev riêng**.
- ECT-QA: 1.005 câu cụ thể (§V-A ghi nhầm 1.105 = 1.005 + 100); không có tập train/test.
- LongMemEval: số câu `knowledge-update` **không** có trong README/abstract; phải đếm từ JSON (tổng 500).

**Chưa kiểm, đừng trích như sự thật:**
- MRAG: chi tiết `has_answer` và tokenizer (nằm trong `contriever/src/evaluation.py`, chưa đọc); hàm nào sinh ra số F1 trong bảng; `prompts.py`, `metriever.py`, `reader.py`, tham số hàm thời gian (Phụ lục G); cột thật của `test.csv` (file gated trên HF; mình đọc được bản local nên xem ở mục 1.1).
- ECT-QA: tệp `.gz` và `local_new`, `global_new` (chưa đo kích thước); giấy phép dữ liệu và điều khoản Motley Fool (không tìm thấy); công thức win rate.
- FactConsolidation: dung lượng riêng của split; số fact bị ghi đè trung bình mỗi câu (mới thấy 1–3 trên 3 ví dụ); `initialization.py`, `agent.py`, `bash_files` (404); số `k1`, `b` của BM25 (Phụ lục C.2).
- Bản PDF của cả ba bài **không đọc được** (nén); mọi trích dẫn lấy từ bản HTML. Các chỗ trong HTML chỉ có tóm tắt công cụ (không phải nguyên văn) được đánh dấu "chưa kiểm chứng".

### 5.7. Nguồn (đã đọc)

- MRAG: https://arxiv.org/html/2412.15540v2 (§3.2, §3.3, §4, §5.1; phần sau §6.1 và phụ lục chỉ qua tóm tắt); mã: https://github.com/siyue-zhang/MRAG, `temp_eval.py` (EM, `normalize`), `utils.py` (`eval_recall`, `get_recall`, `_str_f1`, `max_token_f1`, `eval_reader`), `check_retrieved.py` (ER@k), `README.md` (định nghĩa gold evidence, loại `time_relation` rỗng); dữ liệu: https://huggingface.co/datasets/siyue/TempRAGEval (gated, 572 kB, CSV).
- TG-RAG / ECT-QA: https://arxiv.org/html/2510.13590 (§IV-B, §V-A, §V-C, §V-D, Bảng II–V, Phụ lục: "Local Query Prediction Evaluation Prompt", "Global Query Prediction Evaluation Prompt"); mã và dữ liệu: https://github.com/hanjiale/Temporal-GraphRAG (`ect-qa/corpus/{base,new}.jsonl.gz`, `ect-qa/questions/{local,global}_{base,new}.jsonl`, `tgrag/configs/prompts.yaml`); bản Hugging Face (README nhắc, chưa mở): https://huggingface.co/datasets/austinmyc/ECT-QA.
- MemoryAgentBench: https://arxiv.org/html/2507.05257 (Mục 3.1, 3.3, 4.1, Bảng 3, 5, 10, 14, 15; Phụ lục B.1.2, E.4, K); mã: https://github.com/HUST-AI-HYZ/MemoryAgentBench (`utils/eval_other_utils.py` SubEM, `utils/templates.py` prompt, `conversation_creator.py` chunk, `main.py`, `configs/data_conf/Conflict_Resolution/Factconsolidation_*.yaml`); dữ liệu: https://huggingface.co/datasets/ai-hyz/MemoryAgentBench (xem dòng qua `datasets-server.huggingface.co/rows?...split=Conflict_Resolution`).
- LongMemEval: https://arxiv.org/abs/2410.10813, https://github.com/xiaowu0162/LongMemEval (`src/evaluation/evaluate_qa.py`), https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned (kích thước file).

### 5.8. Hỏi đáp bổ sung (2026-11-30)

**Vì sao số "Correct" của ECT-QA không làm y hệt được?** Để chấm Correct phải có đúng prompt của LLM judge cho câu **có đáp án**. Bản HTML của bài (Phụ lục, "Local Query Prediction Evaluation Prompt") chỉ in prompt cho gold = `unanswerable` (đếm `correctly refusal` và `incorrect`), không có prompt nào cho nhãn Correct; repo `hanjiale/Temporal-GraphRAG` không có script đánh giá (nguồn: mục 5.4, 5.7). Cái bài công bố chỉ là **định nghĩa** (Correct = ý đúng, có bằng chứng, đúng phạm vi thời gian; judge GPT-4o-mini; khớp chính xác trừ khi nghĩa tương đương rõ ràng). Hệ quả:
- Không đặt số Correct của mình cạnh số trong bài (0,599…) được, vì judge của mình khác.
- **Vẫn công bằng được** bằng cách tự viết judge theo định nghĩa của họ, rồi chạy **tất cả hệ trong cùng điều kiện** (hệ mình, NaiveRAG, TG-RAG cài lại) với cùng judge. Khi đó so được khoảng cách giữa các hệ, không so số tuyệt đối với bài.
- ROUGE-L và token F1 là chấm bằng luật, nên đặt cạnh số bài được (chuẩn hóa chuỗi của họ không tìm thấy, nên ghi rõ chuẩn hóa mình dùng).
- Chưa kiểm: bản Hugging Face `austinmyc/ECT-QA` (README repo nhắc, chưa mở) có thể có file chấm; có thể hỏi tác giả.

**Cơ chế 1: có bài nào mà kho nhỏ, load hết được, không cần thu hẹp?** Có, và vì "thổi phồng" làm số kém ý nghĩa nên đây là lựa chọn tốt hơn TempRAGEval. Từ ghi chú `temporal_retrieval/` (chưa tải dữ liệu, chưa đọc lại PDF):

| Bài / bộ | Kho đầy đủ | Câu hỏi | Chỉ số | Số baseline | Vấn đề |
|---|---|---|---|---|---|
| **DyG-RAG / TimeQA hard** (arXiv 2507.13396) | **3.159 tài liệu, khoảng 1,82M token** (bằng cỡ kho của mình; 556 trang, 16.740 chunk) | 2.613 | Accuracy, Recall (mức token) | 8 baseline + Vanilla RAG (Vanilla 37,58 / 44,14; DyG-RAG 58,78 / 67,02) | Công thức Accuracy/Recall không có trong bài; cần đọc `reproduce/` của repo `RingBDStack/DyG-RAG`; chưa rõ 2.613 câu thuộc split nào; bài là đồ thị sự kiện (kỹ thuật thuộc Cơ chế 2) nhưng đánh giá trên câu hỏi tại một mốc; cùng miền TimeQA như bộ của mình, nên không đo được sang miền khác. Chồng khoảng 45% với bộ `real` |
| **TempRetriever / ChroniclingAmericaQA** (arXiv 2502.21024) | **151.485 passage** (nạp hết được, MIT) | test 1.268 | Top-k accuracy (có chứa đáp án), nDCG, MAP | 9 hệ (không có BM25) | Chỉ 5,3% câu hỏi có năm (khoảng 95% không có mốc `T_req`), repo trống, phải huấn luyện: **không hợp làm bộ chính** |
| **TEMPO** (arXiv 2601.09523), từng domain | Cả bộ 1,65M tài liệu (quá lớn), nhưng từng domain nhỏ (ví dụ Quant. Finance 28.785 tài liệu / 34 câu; Workplace 64.659 / 36 câu; IOTA 10.372 / 10 câu) | 1.730 tổng | NDCG@10, TC@k, TP@k (LLM judge) | 12 hệ | Câu hỏi dài (~300 từ), không có `T_req` rõ, chấm thời gian bằng LLM judge; chỉ nên làm phụ |

Kết luận: nếu muốn **không thu hẹp kho**, bộ phù hợp nhất cho Cơ chế 1 là **DyG-RAG / TimeQA hard** (kho 3.159 tài liệu nạp hết được). Cần làm trước: lấy `datasets/` và `reproduce/` của repo, xác nhận công thức Accuracy/Recall, và chạy lại Vanilla RAG trong hạ tầng của mình cùng LLM (Qwen2.5-14B + BGE-M3 nếu muốn khớp bài, ghi rõ nếu dùng LLM khác). TempRAGEval giữ làm bộ phụ để đo ER@k (có gold evidence), chỉ so khoảng cách giữa các hệ cùng kho.

### 5.9. DyG-RAG trên TimeQA hard (Cơ chế 1): đọc trực tiếp bài và mã

> Nguồn: https://arxiv.org/html/2507.13396 (đọc nguyên văn bản HTML, v1); repo https://github.com/RingBDStack/DyG-RAG (`README.md`, `LICENSE`, `requirements.txt`, `datasets/link.txt`, `graphrag/graphrag.py`, `_op.py`, `evaluate.py`, `_storage/vdb_timestamp.py`, `reproduce/{timeqa,tempreason,complextr}.py`). Chưa đọc: PDF, hình (Hình 4 ablation, Hình 5 hiệu năng), `graphrag/prompt.py` (prompt trích sự kiện và `dynamic_QA`), `base.py`, tệp trên Google Drive. Mô tả dưới là **những gì mã làm**; nhiều chỗ khác bài.

**Có dùng graph không? Có, nhưng là đồ thị sự kiện trong bộ nhớ, và không lọc cứng theo thời gian.**
- **Nút** = "Dynamic Event Unit": một câu sự kiện tự đủ nghĩa kèm mốc thời gian (`event_id` = băm(câu + mốc), `timestamp`, `sentence`, `context`, `source_id` = chunk gốc, `entities_involved`).
- **Cạnh** nối hai sự kiện có **ít nhất 1 thực thể chung**; trọng số trong mã = `0.75 × min(1, 0.3 × số thực thể chung) + 0.25 × exp(−0.02 × số ngày chênh)`, mỗi sự kiện giữ tối đa 6 ứng viên. **Bài ghi Jaccard × giảm theo thời gian (Eq. 4–5) và ngưỡng Δt; mã không có** (chọn theo mã, ghi lại).
- **Lưu trữ mặc định:** NetworkX trong bộ nhớ + NanoVectorDB (JSON); **không có GraphDB** (Neo4j chỉ là tùy chọn, hỗ trợ GraphDB khác còn là việc phải làm theo README).
- **Thời gian dùng ở đâu:** (a) mã hóa mốc thành vector 16 chiều (sin/cos nhiều tần số, `t = (năm − 1900)/200`) rồi **nối vào embedding BGE-M3**; (b) trọng số cạnh theo số ngày; (c) LLM trích `start_time`/`end_time` từ câu hỏi, phần thời gian của vector truy vấn nhân 0,1; (d) sắp xếp sự kiện theo thời gian trong prompt (Time-CoT). **Không có lọc cứng `start_time ≤ T_req`**; tham số `time_filter` có nhưng không được dùng; cross-encoder nhận ràng buộc thời gian nhưng không dùng. Chỉ có điểm mềm qua vector.

**Các bước (mã):**
- *Index:* chunk 1.200 token chồng 64 (tiktoken cl100k) → LLM trích sự kiện (2 lời gọi mỗi chunk: trích + 1 vòng gleaning) → NER `dslim/bert-base-NER` (GPU) → gộp nút, tính cạnh → ghi vector và đồ thị.
- *Truy vấn:* LLM #1 trích thời gian và thực thể → vector (`topk1`) → cross-encoder TinyBERT (0,8 × điểm CE + 0,2 × tỉ lệ khớp thực thể) lấy 20 hạt giống → đi bộ ngẫu nhiên (độ sâu 2, 3 lượt, 5 nút mỗi hạt, xác suất theo trọng số cạnh) → đếm `source_id` lấy ≤ 20 chunk (theo tần suất, không theo điểm) → dựng timeline "Event #i [thời gian]: câu" → LLM #2 trả lời.

**Chấm điểm (mã `graphrag/evaluate.py`; bài chỉ nói "token-level evaluation protocol", không có công thức; README ghi "exact match" nhưng mã không phải):**
- Chuẩn hóa: hạ chữ, bỏ dấu câu, bỏ a/an/the, gộp khoảng trắng; Yes/No → yes/no.
- **Accuracy = 1 nếu gold (đã chuẩn hóa) là chuỗi con ký tự của dự đoán (đã chuẩn hóa)**, không theo ranh giới từ (gold "2" khớp dự đoán "2013"). Nhiều đáp án (tách theo `|` hoặc dấu phẩy): Accuracy = 1 chỉ khi **tất cả** đáp án xuất hiện.
- **Recall** = số token trùng / số token gold (token F1 tính cùng chỗ).
- Trung bình trên các câu có `status == 'success'`; **câu lỗi bị bỏ khỏi mẫu số**.
- Tương ứng với mình: Accuracy của họ ≈ **`contains`** của mình (chuỗi con), không phải EM và không phải `strict` của judge. Chấm bằng luật, không cần LLM judge → **không có vấn đề prompt judge** như ECT-QA.

**Dữ liệu:**
- `datasets/` trong repo chỉ có `link.txt` trỏ tới Google Drive (chưa mở). Cần `datasets/TimeQA/Corpus.json` (trường `title`, `context`) và `Question.json` (`id`, `question`, `answer`).
- Số liệu (Bảng 2 của bài): TimeQA hard **3.159 tài liệu, 1.819.999 token, 2.613 câu**; TempReason 2.721 / 2.667.820 / 5.397; ComplexTR 112 / 240.165 / 312.
- **Một kho dùng chung** cho cả bộ (không phải tài liệu riêng từng câu); README ghi kho được "dựng bằng cách gộp ngữ cảnh gốc của các câu hỏi, bỏ tài liệu trùng". Vì vậy mức khó truy xuất khác kho TimeQA gốc.
- **Split của 2.613 câu: không tìm thấy** (bài chỉ ghi "hard mode"); không có danh sách ID. Ví dụ duy nhất trong bài: *"Which team did Bruno Pereirinha play for in May 2013?"* → S.S. Lazio.

**Kết quả của họ (Bảng 3, Accuracy / Recall %, TimeQA hard):** Vanilla RAG 37,58 / 44,14; GraphRAG-L 40,26 / 46,28; HippoRAG 39,99 / 45,39; E2GraphRAG 40,48 / 50,19; **DyG-RAG 58,78 / 67,02**. Cấu hình bài khẳng định dùng chung: Qwen2.5-14B, BGE-M3, chunk 1.200/64, top-20, đầu vào cắt 16.384 token; bài không nêu rõ mỗi bảng tính trên bao nhiêu câu (ngầm là cả 2.613). **Mã baseline không có trong repo**, nên không kiểm chứng được baseline chạy đúng cấu hình đó.

**Tái lập:** `pip install -r requirements.txt` (có `vllm==0.8.4`, `faiss-gpu`, `cupy-cuda12x`), `models/download.py` (cross-encoder ~67 MB, NER ~1,2 GB), cần server vLLM tương thích OpenAI (`VLLM_BASE_URL`, `QWEN_BEST`), BGE-M3 cục bộ (`LOCAL_BGE_PATH`), GPU (bài: 4 × V100). Giấy phép repo: MIT; giấy phép dữ liệu: không nêu. Lệnh `python timeqa.py` của README chỉ đúng khi chạy từ thư mục gốc theo đường dẫn tương đối trong mã (nên `python reproduce/timeqa.py`). Chi phí và thời gian index: bài không có con số dạng văn bản (chỉ trong hình).

**Điều kiện công bằng khi so trên TimeQA hard:** cùng kho (`Corpus.json`) và cùng 2.613 câu (cùng ID); cùng LLM, cùng embedding, cùng định dạng văn bản nạp (`"Title: …\nDocument ID: …\n\n…"`, tiền tố này vào embedding), cùng chunk và ngân sách (20 chunk, 16.384 token); cùng script chấm `evaluate.py`, báo cả số câu lỗi vì câu lỗi bị loại khỏi mẫu số; ghi rõ prompt trả lời (prompt `dynamic_QA` + Time-CoT của họ có thể đóng góp nhiều, bài không có ablation tách phần prompt); chạy trên thư mục làm việc sạch (có cache LLM theo băm prompt).

**Khác mình:** họ là đồ thị sự kiện + mã hóa thời gian mềm, đi bộ ngẫu nhiên, không lọc cứng; mình là hybrid vector (dense + BM25), lọc cứng `start_time ≤ T_req` kèm decay, Query Profiler (LLM) cho `T_req` và `bound`. Cùng đoạn tài liệu, mình **chặn được chunk của tương lai**, họ thì không. Nhưng Accuracy chuỗi con của họ lỏng, nên ngoài số của họ nên báo thêm `strict` của judge mình.

### 5.10. Judge cho ECT-QA: tự dùng judge của mình, đọc tay một mẫu

- **Không cần "đúng prompt của họ"**: vì số tuyệt đối của mình không đặt cạnh số bài (khác LLM, khác kho), điều quyết định là (1) **cùng một judge cho mọi hệ** trong cùng lượt so, (2) **rubric đúng định nghĩa** của họ (Correct / Refusal / Incorrect, chấm từng ý, khớp chính xác trừ khi nghĩa tương đương rõ ràng), (3) **đối chiếu đọc tay** trên một mẫu để biết judge có đúng không.
- Dùng cách mình đã làm cho Cơ chế 1 (judge GLM-5.3, `judge_m1`): viết rubric ECT-QA, chạy judge, đọc tay một mẫu (đã đọc 100 câu ở Cơ chế 1: `strict` 100/100, `verdict` 89/100), sửa rubric nếu lệch. Mô hình judge (GLM, DeepSeek hay GPT) ít quan trọng hơn rubric và việc kiểm bằng đọc tay; chỉ cần cố định mô hình và báo cáo.
- Ghi rõ trong báo cáo: "Correct" của mình **không cùng định nghĩa cài đặt** với "Correct" của bài; ROUGE-L và token F1 (chấm bằng luật) là số có thể đặt cạnh.

### 5.11. TempRAGEval khác TimeQA hard thế nào, kích thước, chạy DyG-RAG ở đâu (2026-11-30)

Số liệu tính trực tiếp từ dữ liệu đã tải (`dataset/full_dataset/`, `local/external/temprageval/test.csv`); chưa chạy LLM.

| | **TempRAGEval** (nửa TimeQA) | **TimeQA hard** (bộ DyG-RAG dùng) | **`real` của mình** |
|---|---|---|---|
| Nguồn | Phần test của TimeQA, người viết lại thêm quan hệ thời gian (in / between / before…) | `C/test.hard` của TimeQA (nhóm C: câu sinh từ mẫu). Số dòng **2.613 khớp** số câu của DyG-RAG (khớp số lượng; chưa đối chiếu ID) | `D` (nhóm D: câu người viết): 365 `D/test` + 35 `D/train`, rồi chia tune/valid/test_clean |
| Số câu | 624 hàng TimeQA (124 câu gốc + biến thể); sau lọc của mình 260 | 2.613 | 595 / 399 / 400 |
| Có gold evidence (câu văn)? | **Có** (1–2 câu) | Không, chỉ đáp án | Có gold chunk (mình dựng) |
| Kho | Wikipedia 12/2021, 33,1M chunk (không phát hành kèm) | Corpus.json 3.159 tài liệu, 1,82M token (Google Drive); chưa rõ dựng thế nào ngoài "gộp ngữ cảnh của câu hỏi" | `pages.jsonl` 4.815 trang (98 MB); mình dùng 556 trang |
| Chỉ số | AR@k, ER@k, EM, F1 | Accuracy (chuỗi con), Recall (token) | hit@k, mrr, EM, strict/lenient |

- Easy/hard trong TimeQA là hai chế độ của **cùng bộ câu hỏi** (cùng số dòng); hard dành cho câu cần suy luận thời gian ngầm định. Mình đã tải đủ cả hai (`C/{train,dev,test}.{easy,hard}`, `D/{train,test}.{easy,hard}`); **`real` của mình lấy từ nhóm D (câu người viết), còn TimeQA hard của DyG-RAG là nhóm C (câu sinh từ mẫu)**, nên không phải cùng bộ câu hỏi.
- `C/test.hard` có 2.613 câu nhưng chỉ **738 trang khác nhau** (7,5 MB, ~1,36M từ), trong khi `Corpus.json` của DyG-RAG ghi 3.159 tài liệu / 1,82M token. Hai con số khác nhau, nên kho của họ **không phải** đúng 738 trang này (có thể tách theo mục hoặc thêm trang khác; chưa xác nhận). Muốn đúng kho phải lấy file từ Google Drive của họ.
- **Kích thước TempRAGEval:** file câu hỏi 572 kB (bản local 470 KB). 120 trang TimeQA của bộ, 119 có trong `pages.jsonl`, chỉ khoảng 2,5 MB; 22 trang trùng với 556 trang của mình. Kho 33,1M chunk không có trong repo hay dataset card, kích thước không tìm thấy; nên chỉ dùng kho thu nhỏ.
- **GPU:** Kaggle chạy được nhưng cần điều chỉnh. Bài dùng 4 × V100 (32 GB), Qwen2.5-14B bản đầy đủ khoảng 28 GB; Kaggle có T4 hai card (16 GB mỗi card) hoặc P100 (16 GB), nên cần bản lượng tử hóa 4-bit (AWQ/GPTQ). Hạn mức giờ GPU và độ dài phiên của Kaggle: theo hiểu biết hiện có, **chưa kiểm lại**. Phương án gọn hơn: dùng **LLM API như các hệ của mình** (DeepSeek) cho cả index và trả lời, chỉ cần GPU cho BGE-M3, NER (`bert-base-NER`, 1,2 GB) và cross-encoder nhỏ, có thể chạy trên Kaggle hoặc CPU. Khi đó **mọi hệ** (Vanilla RAG, DyG-RAG cài lại, hệ mình) chạy cùng một LLM, nên so công bằng giữa các hệ, nhưng không so số tuyệt đối với Bảng 3 của họ.
- Ước lượng chi phí LLM khi index (số của mình, chưa đo): khoảng 1,82M token / 1.200 ≈ 1.500+ chunk, mỗi chunk 2 lời gọi (trích + gleaning) ⇒ ~3.000+ lời gọi, cộng 2 lời gọi mỗi câu hỏi lúc truy vấn (5.200+ cho 2.613 câu).

### 5.12. Kaggle cho Qwen2.5-14B, kho ATLAS, link dữ liệu DyG-RAG, đổi LLM (2026-11-30)

**Link dữ liệu DyG-RAG** (`datasets/link.txt`, nguyên văn): `https://drive.google.com/drive/folders/1S8l4YGyBy4hywR2ca32UL3WyiKf5WYJ3?usp=sharing`. Thư mục Drive mở được, gồm 3 thư mục con `ComplexTR`, `TempReason`, `TimeQA` (ngày 16/7/2025); không hiện kích thước; chưa mở thư mục con nên **chưa xác nhận** có `Corpus.json` và `Question.json`. `reproduce/README.md`: "Built unified corpus by aggregating context from original question" (kho do họ tự dựng và khử trùng lặp); nguồn gốc dữ liệu: `wenhuchen/Time-Sensitive-QA`, `DAMO-NLP-SG/TempReason`, `tonytan48/complex-tr`.

**Kaggle chạy Qwen2.5-14B?** (tìm kiếm web, chưa thử):
- Dung lượng trọng số: khoảng 28 GB (BF16) và khoảng 9,9 GB (GPTQ-Int4) theo [benchmark của Qwen](https://qwen.readthedocs.io/en/v2.5/benchmark/speed_benchmark.html); bản 4-bit nằm vừa trong tổng 32 GB của hai T4, còn dư chỗ cho KV cache.
- T4 (SM75) không có bf16, phải dùng `--dtype float16`. Một cấu hình Kaggle T4×2 đã kiểm với mô hình 3B: `--tensor-parallel-size 2 --dtype float16 --max-model-len 2048 --gpu-memory-utilization 0.70 --enforce-eager --disable-custom-all-reduce` ([nguồn](https://huggingface.co/waqasm86/vllm-kaggle-models)).
- **Chưa tìm thấy báo cáo chạy đúng 14B AWQ/GPTQ trên Kaggle T4×2.** DyG-RAG cần ngữ cảnh dài (chunk 1.200 token + prompt có ví dụ few-shot; bài cắt đầu vào ở 16.384 token), nên `--max-model-len 2048` không đủ; cần thử tăng và theo dõi bộ nhớ (suy luận của mình).
- Hạn mức: khoảng 30 giờ GPU/tuần, phiên 9–12 giờ (các nguồn mâu thuẫn); một nguồn 2026 nói P100 đã bị bỏ từ 15/9/2026 nhưng chưa có nguồn thứ hai xác nhận. Xem hạn mức thật trong tài khoản Kaggle.

**Mình có cần dựng đồ thị lúc index và trích ràng buộc lúc truy vấn không?** Chỉ khi **cài lại DyG-RAG làm đối thủ**. Cơ chế 1 của mình không có đồ thị: bước tương ứng là (1) gán nhãn thời gian cho chunk lúc nạp (`ingestion_time` v3), (2) Query Profiler lúc truy vấn. Hệ của mình **vẫn phải tự nạp 3.159 tài liệu** của họ (gán `start_time`/`end_time` cho chunk bằng LLM) vì bộ không có nhãn thời gian từng chunk.

**Có mô phỏng lại code của họ với LLM khác được không, có phải tune lại prompt không?** (từ `graphrag/prompt.py`, `_llm.py`, `_op.py`, `reproduce/timeqa.py`; phần đổi LLM là suy luận của agent đọc, chưa chạy)
- **Không cần cài lại.** Mã dùng client OpenAI tương thích (`AsyncOpenAI`) trỏ vào `VLLM_BASE_URL`, tên model lấy từ biến môi trường `QWEN_BEST`; không có tên Qwen cứng trong các file đã đọc. Đổi LLM = đổi endpoint và tên model, và sửa `api_key="EMPTY"` cứng trong `reproduce/timeqa.py`.
- **Prompt:** tiếng Anh, đầu ra JSON thuần (`dynamic_event_units`: `{"events":[{"event_id","sentence","context","time"}]}` kèm 2 ví dụ; `time_entity_extraction`: 7 ví dụ; `dynamic_QA`: văn bản tự do). Không thấy phụ thuộc hành vi riêng của Qwen. **Khuyến nghị: giữ nguyên prompt** (để công bằng), chỉ đo tỉ lệ lỗi parse.
- **Rủi ro parse:** mã không đặt `response_format` hay `guided_json`; thử `json.loads`, nếu lỗi thì cắt từ "{" đầu đến "}" cuối rồi thử lại, nếu vẫn lỗi thì chunk đó **không có sự kiện, không gọi lại LLM**. Biến `failed_chunks` không bao giờ được tăng (tỉ lệ thành công luôn in 100%), nên **phải tự thêm bộ đếm** lỗi parse. Vòng gleaning dừng sớm nếu LLM trả "Yes." có dấu chấm (chuỗi chỉ được so với "yes" sau khi bỏ nháy, không bỏ dấu chấm). Nhiệt độ, max_tokens, stop không được đặt (lấy mặc định của server): phải ghi lại giá trị dùng.
- Số vòng gleaning: `event_extract_max_gleaning = 3` là mặc định trong `_op.py`, còn lớp `GraphRAG` truyền cấu hình khác (báo cáo trước ghi 1): **cần xác nhận khi chạy**.
- Đổi LLM nghĩa là kết quả **không còn là kết quả của bài** (bài dùng Qwen2.5-14B). Công bằng hơn: chạy lại Vanilla RAG, DyG-RAG và hệ mình cùng LLM.
- Chưa đọc được `evaluate.py` lần này (nhưng đã đọc ở lượt trước, xem 5.9) và `_splitter.py`, `models/download.py`; raw `graphrag.py` ở gốc trả 404 do sai đường dẫn (file thật ở `graphrag/graphrag.py`).

**Kho ATLAS cho TempRAGEval (repo `facebookresearch/atlas`, README + `preprocessing/download_corpus.py`):**
- Tải được công khai: `python preprocessing/download_corpus.py --corpus corpora/wiki/enwiki-dec2021 --output_directory <thư mục>`; tệp `https://dl.fbaipublicfiles.com/atlas/corpora/wiki/enwiki-dec2021/text-list-100-sec.jsonl` (+ `infobox.jsonl`). Bảng README: dec2021 = 37,5M (**33,1M text**, 4,3M infobox). Mỗi dòng: `id`, `title`, `text`, (tùy chọn `section`). Khoảng 100 từ mỗi đoạn (suy từ tên tệp và README). **Dung lượng GB: không tìm thấy.**
- Chỉ mục dựng sẵn chỉ có cho **dec2018** (28,4M text), không có cho dec2021. Muốn dùng kho 33,1M phải tự embed bằng Contriever; phép tính của agent (không từ repo): 33,1M × 768 chiều × 2 byte ≈ 51 GB chỉ riêng vector fp16.
- **Repo MRAG không có bước dựng truy xuất từ kho:** `metriever.py` đọc `contriever_output` đã tính sẵn (jsonl, khóa `ctxs`); không có script tạo; một số đường dẫn trỏ máy của tác giả (`psgs_w100.json`). Phải tự viết bước Contriever top-1000.
- Giấy phép: dữ liệu wiki CC-BY-SA, mã ATLAS CC-BY-NC (theo tóm tắt README, **chưa đọc nguyên văn**); repo ATLAS ghi "no longer maintained".
- **Kết luận cho TempRAGEval:** tái lập đúng bài là có thể về nguyên tắc (kho công khai) nhưng rất nặng (embed 33,1M đoạn, tự viết bước truy xuất); dùng kho thu nhỏ thì không đặt số cạnh số bài. Vì vậy TempRAGEval chỉ làm bộ phụ cho so sánh giữa các hệ cùng kho nhỏ.

**Những gì MRAG thật sự làm (đọc `metriever.py`, `prompts.py`, khác một số điều ở mục 1.4):** phân loại quan hệ thời gian bằng **luật** (`before/as of/by/until`, `after`, `between`, `other`) chứ không có prompt tách MC/TC; LLM chỉ rút từ khóa (prompt 11 ví dụ), viết tóm tắt từng đoạn (`LLMGenerations`) và làm reader; `--ctx-topk 100`, `--QFS-topk 5`, `--snt-topk 200`, LLM Llama-3.1-8B, reranker NV-Embed-v2, hybrid 0,8/0,2 khi dùng BM25.

### 5.13. Quyết định (người dùng, 2026-11-30)

- **Bỏ hẳn kho 33,1M của TempRAGEval** (không tải, không thu nhỏ để so). Cơ chế 1 so với **DyG-RAG trên TimeQA hard** (kho 3.159 tài liệu, 2.613 câu từ Google Drive của họ). TempRAGEval chỉ còn là bộ phụ giữa các hệ cùng kho nhỏ, nếu còn cần; mục 0 và 1 ở trên đọc kèm quyết định này.
- Chạy DyG-RAG bằng **LLM của mình (DeepSeek)** với **prompt gốc giữ nguyên** (không tune lại); chỉ sửa endpoint, tên model, `api_key` (cứng `"EMPTY"` trong `reproduce/timeqa.py`) và thêm bộ đếm lỗi parse. Điều kiện chi tiết: mục 5.9 (công bằng) và 5.12 (đổi LLM).
- **Cơ chế 2 và 3 dùng GPT-4o-mini** (người dùng, 2026-11-30): các bài so sánh dùng nhiều model khác nhau (MemoryAgentBench đổi model theo từng dòng bảng: GPT-4o, GPT-4o-mini, GPT-4.1-mini, Gemini-2.0-Flash, Claude-3.7-Sonnet; ECT-QA dùng GPT-4o-mini trả lời và chấm), nên chọn GPT-4o-mini làm LLM trả lời, và làm judge cho ECT-QA với prompt tự thiết kế theo định nghĩa của họ (đọc tay một mẫu). Cơ chế 3 so với dòng GPT-4o-mini của Bảng 10 (SH 63 / 58 / 45 ở 32K / 64K / 262K). Chưa xác nhận backbone của nhóm RAG/bộ nhớ trong bài (mục 4.1, Phụ lục F). Mỗi cấu hình chạy một lần, không tune lặp. Câu `unanswerable` (261 câu ECT-QA): hệ từ chối là đúng, đưa đáp án cụ thể là sai (prompt đếm `correctly refusal` / `incorrect` trong phụ lục bài).
