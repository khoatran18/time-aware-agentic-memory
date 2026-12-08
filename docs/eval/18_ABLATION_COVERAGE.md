# 18. Ablation của sáu bộ đo (M1, M2, M3 và ba bản extra): đã có gì, còn thiếu gì, báo cáo nên ghi thế nào (2026-12-08)

Tổng hợp từ docs (đọc lại 2026-12-08); chưa chạy thêm gì ngoài hai ablation "bỏ Change" của M3 extra. Mọi số: một lần chạy mỗi cấu hình, không đo nhiễu.

## 1. Ma trận đã có

| Bộ | Thành phần đã bỏ/thêm để so | Kết quả chính | Nguồn |
|---|---|---|---|
| **M1** (TimeQA, 200 + 395 câu tune, valid, test_clean) | Thang 15 hệ: dense (P1), hybrid (P2), + cross-encoder (P3–P5), Temporal lọc + điểm (P6), + reranker (P7–P9), cấu hình chính (P10); agent: chỉ text (A1), chỉ vector (A2), text + vector (A3), + `temporal_search` (A4, A5). **Không có graph** (M1 chốt thuần vector). | Xem `eval/14` đến `16` | `eval/14_M1_TUNE_15_SYSTEMS.md` |
| **M1 extra** (DyG-RAG, `test.hard` 2.613 câu) | Pipeline, agent A2 (vector), agent A4 (A2 + `temporal_search`); tune prompt 90 câu | A4 71,07 / A2 66,44 / pipeline 56,91 (Acc) | `eval/17` §38 |
| **M2** (timeline v9, 600 câu tune, valid, test_clean) | Vector: a dense, b hybrid, d hybrid + sự kiện. Graph + vector: f, f′, f″. Agent: g (text), h (vector), i (vector + graph), C (text + vector + graph); e′ (chỉ graph). | tune 600: d 0,678, f 0,700; g 0,782, h 0,820, **i 0,853** | `eval/12_V9_TUNE600_RESULTS.md` |
| **M2 extra** (ECT-QA, Bảng III 656, Bảng IV 1.005) | Pipeline K=5/K=20, có/không graph; agent v3 có/không `timeline`; cách khớp công ty (mã so với LLM) | graph: K=5 +1,7 đến +2,5 điểm, K=20 ≈ 0; `timeline` ±1,7 (ngược chiều giữa hai bảng) | `07_SELECTION_CRITERIA.md` §4.1o–s |
| **M3** (Wikipedia quá khứ mô phỏng) | Window-replace, Diff-replace, Cơ chế 3; lọc trạng thái có/không; truy xuất `vec`, `graph`, `graph_tb`, `graph_tt`, agent e′ (chỉ graph), agent C | Cơ chế 3 ≈ hai baseline về điểm; đổi graph ít hơn nhiều (12/0 so với 173/189 và 24/9); lọc có 115, không 86 (mech3 valid) | `decisions/16` |
| **M3 extra** (VersionQA-Software, 869 câu) | **Bỏ Change = bỏ graph** (ở query time Neo4j chỉ dùng cho Change: tra `note` và chuỗi node; Content đi thẳng Qdrant, Listing đọc `registry.json`), K=5 và K=15 (mới); K=5 so với K=15 của pipeline; agent A (vector + graph) so với B (file thuần) | xem §2 | `06_NEW_TEMPORAL_CONFLICT_CANDIDATES.md` §9.4h, §9.4j, §9.5 |

## 1b. Thang ablation của agent theo từng bộ (ghi 2026-12-08, để kiểm lại sau)

Khung chung (người dùng chốt 2026-12-08): **chỉ text → + vector → + vector + graph**; bậc "text + vector + graph" **không cần** nữa. Công cụ thêm riêng của từng bộ (`temporal_search`, `timeline`, `compare_values`) là biến thể bên cạnh thang, không thuộc thang. Các ô lấy từ docs (`eval/12`, `eval/14`, `eval/17`, `decisions/16`, `07_SELECTION_CRITERIA`) và `scripts/ect_extra_m2/agent_tools.py`; chưa mở lại từng kết quả thô.

| Bộ | Agent chỉ text | Agent + vector | Agent + vector + graph | Agent text + vector + graph | Công cụ đã bỏ/thêm |
|---|---|---|---|---|---|
| M1 | Có (A1: `grep`, `read_page`) | Có (A2) | Không áp dụng (không graph) | Không áp dụng; có A3 (text + vector), A5 (+ `temporal_search`) | thêm `temporal_search` (A4, A5) |
| M1 extra | Thiếu | Có (A2) | Không áp dụng | Không áp dụng; A5 chỉ tune 100 câu, không chạy đủ | thêm `temporal_search` (A4) |
| M2 gốc | Có (g) | Có (h) | Có (i) | Có (C) | thêm graph (i), agent chỉ graph (e′) |
| M2 extra (ECT) | Thiếu (kho text có: 480 transcript, 1,58 triệu token; chưa dựng; xem ghi chú dưới) | Có (v3 không `timeline`: `search_events`, `compare_values`, `coverage`) | Có (v3 có `timeline`) | Thiếu | bỏ `timeline` |
| M3 gốc | Thiếu | Thiếu | Thiếu | Có (C) | chỉ có C và e′ (chỉ graph); ba hệ cập nhật là ablation chính |
| M3 extra | Có (B) | **Có (agent C, đã chạy 2026-12-08: 0,901)** (`--agent c`: `list_documents`, `list_versions`, `search_content`; bỏ `get_changes` và `section_history`) | Có (A: `get_changes`, `section_history`) | Thiếu | A đủ công cụ; B là bản text |

Ghi chú: ở M3 extra, Neo4j chỉ được dùng ở nhánh Change của `retrieve()` (bỏ Change = bỏ graph, đã đo cho pipeline: K=5 0,901, K=15 0,914). Agent C là bậc giữa của thang cho agent.

**Ghi chú về các ô "Thiếu" (2026-12-08):**
- **M2 extra, agent chỉ text:** (người dùng muốn đủ thang text / vector / vector + graph, nên nên làm; chưa làm) làm được (kho `dataset/external/ect_qa/data` còn nguyên 480 transcript), nhưng 1,58 triệu token, nhiều câu cần từ 2 transcript trở lên (83%; 53% cần từ 4), nên agent text đọc rất tốn và dễ chạm trần bước. Không bắt buộc: mốc "không chỉ mục" đã có từ paper (NaiveRAG 0,366, GraphRAG, LightRAG, HippoRAG2). Ghi là "chưa làm, kho có sẵn; số của paper làm mốc tham chiếu".
- **M3 gốc, agent chỉ text / + vector / + vector + graph: không cần.** Biến độc lập ở M3 gốc là **cách cập nhật kho** (Window-replace, Diff-replace, Cơ chế 3), không phải công cụ của agent. Vector của cả ba hệ đều ghi đè giống nhau (`decisions/16`), và agent chỉ text đọc trang, nên các agent này cho **cùng câu trả lời bất kể hệ cập nhật nào** và không phân biệt được ba hệ. Chỉ đọc graph (e′, C) mới thấy khác biệt, và hai cấu hình đó đã có. Ghi là "không áp dụng".

## 1c. Thang ablation của pipeline theo từng bộ (ghi 2026-12-08, để kiểm lại sau)

Các trục: (1) dense; (2) + hybrid BM25; (3) + lọc theo thời gian/metadata; (4) + điểm thời gian hoặc reranker; (5) + graph; (6) K. ✓ đã đo; ✗ chưa đo; N/A không áp dụng.

| Bộ | (1) dense | (2) hybrid | (3) lọc | (4) điểm/reranker | (5) graph | (6) K |
|---|---|---|---|---|---|---|
| M1 | ✓ P1 | ✓ P2 | ✓ P6 (lọc + điểm cùng lúc; **chỉ lọc cứng / chỉ xếp lại / bỏ λ ✗**, "chưa làm hết") | ✓ P3–P5 cross-encoder, P7–P9, P10 | N/A (chốt không graph) | ✗ (không thấy so K) |
| M1 extra | ✗ chỉ một cấu hình pipeline (56,91) | ✗ | ✗ | ✗ | N/A | ✗ |
| M2 gốc | ✓ a | ✓ b, d (hybrid + sự kiện) | ✗ (c bỏ: chỉ 78/600 câu có năm) | ✗ | ✓ f, f′, f″ (so với d) | ✗ (a dùng k = 15) |
| M2 extra (ECT) | ✗ (chưa rõ pipeline có hybrid) | ✗ | ✗ lọc công ty/quý; ✓ cách khớp công ty (mã so với LLM) | ✗ | ✓ có/không graph (K=5, K=20; Bảng III, IV) | ✓ K=5, K=20 |
| M3 gốc | N/A | N/A | ✓ lọc trạng thái có/không | N/A | ✓ `vec` so với `graph`, `graph_tb`, `graph_tt` | N/A |
| M3 extra | ✗ (một cấu hình dense bge_m3) | ✗ | ✗ lọc phiên bản (chốt không làm); ✗ lọc `document` | N/A | ✓ bỏ Change = bỏ graph (K=5: 0,901; K=15: 0,914) | ✓ K=5 so với K=15 (pipeline đầy đủ và bỏ Change) |

**Thiếu có ý nghĩa nhất:** (a) M1 chỉ lọc cứng, chỉ xếp lại, bỏ λ (khẳng định Temporal là đóng góp); (b) M2 extra lọc công ty/quý (lọc là thành phần cốt lõi; paper TG-RAG có số bỏ lọc thời gian: 0,599 → 0,382); (c) M1 extra không có thang pipeline nào, chỉ một điểm. Các ô còn lại hoặc không áp dụng, hoặc đã chốt không làm (M3 extra lọc phiên bản).

## 2. M3 extra: số vừa đo

| Cấu hình | Tổng | Change (e) | Change (i) | Token ngữ cảnh Change (i) |
|---|---|---|---|---|
| Pipeline (có Change: note + chuỗi graph) | 0,933 | 0,960 | 0,881 | 1.004 |
| Bỏ Change, K=15 (cùng `top_k` paper) | 0,914 | 0,953 | 0,706 | 6.444 |
| Bỏ Change, K=5 | 0,901 | 0,960 | 0,678 | 2.338 |
| Agent A (vector + graph) | 0,931 | 0,953 | 0,895 | |
| Agent C (chỉ vector, không graph) | 0,901 | 0,933 | 0,727 | |
| Agent B (file thuần) | 0,842 | 0,913 | 0,804 | |

Nhóm không qua Change (Content, Listing, Version-Specific) lệch pipeline 0 đến 0,014 khi bỏ Change, nên toàn bộ phần hụt nằm ở Change (i).

## 3. Đánh giá

**Graph có phải là ablation chủ yếu?** Ở M2 và M2 extra, đúng; M3 gốc cũng xoay quanh graph (e′, `graph`, lọc trạng thái). M1 không có graph, nên ablation của M1 là thành phần thời gian (lọc, điểm, reranker) và công cụ agent. M3 extra: bỏ Change chính là bỏ graph (không còn truy vấn Neo4j nào); nó gỡ cùng lúc `note` (nội dung LLM viết lúc nạp) và chuỗi node qua phiên bản, chưa tách hai thứ này (xem §3, mục 2). Paper VersionRAG cũng chỉ bỏ lớp này.

**Kết luận chung nhìn qua các bộ:** giá trị của graph nhỏ khi dữ liệu đã chuẩn hóa và mỗi mẩu tin đã mang mốc thời gian (M2 extra: +0 đến +2,5 điểm; M2 gốc: +2 đến +3 điểm), nhưng lớn khi câu hỏi cần quan hệ giữa nhiều phiên bản (M3 extra Change (i): −17 đến −20 điểm khi bỏ, và tăng K không bù được). Ở M3 gốc, giá trị của hệ nằm ở độ sạch graph chứ không ở điểm QA.

**Có cần ablation đủ hết (bỏ graph, bỏ vector, cho cả pipeline lẫn agent) không?** Không, vì:
- M2 gốc đã có thang agent đầy đủ nhất: text (g) → vector (h) → vector + graph (i) → text + vector + graph (C), và pipeline vector (d) → graph + vector (f). Đó là ablation "bỏ graph, bỏ vector" cho agent, ở bộ có graph quan trọng nhất.
- "Agent chỉ graph, không vector" không có nghĩa thực tế ở M3 extra (cần vector để vào đúng section); M3 gốc đã đo e′ (chỉ graph).
- Với agent M3 extra, `section_history` (công cụ graph rõ nhất) chỉ được gọi 2/869 lần, nên bỏ nó không đổi điểm; agent A và B đã là hai đầu của thang (có chỉ mục + graph; file thuần). Hai agent này khác nhau ở nhiều thứ cùng lúc nên hiệu 0,931 − 0,842 là "có chỉ mục và lọc" so với "không", không phải riêng graph.
- Tốn chi phí gọi LLM và đi ngược quy tắc "không ablation lan man" của đồ án; kết luận đã nhất quán ở ba bộ.

**Thiếu có thể bù (không bắt buộc):**
1. ~~M3 extra, bỏ lọc phiên bản~~: người dùng chốt **không làm** (2026-12-08). Paper cũng không có thí nghiệm bỏ riêng lọc phiên bản (Naive RAG 40,5 khác ở nhiều thứ: không lọc `document`, chunk 512 token, không định tuyến), nên khẳng định "khoảng cách đến từ lọc phiên bản" chỉ là cách đọc, không ghi như kết quả đo.
2. M3 extra, pipeline **bỏ chuỗi, giữ note** (tách `note` khỏi chuỗi graph, chỉ là tinh chỉnh vì ablation bỏ graph đã có): trả lời "giá trị ở note hay ở chuỗi"; paper không tách được. Ưu tiên thấp.
3. M1: bản "chỉ lọc cứng", "chỉ xếp lại có thời gian", "bỏ nửa đời λ" (kế hoạch `03_EVALUATION_PLAN` ghi "chưa làm hết"). Cần nếu báo cáo viết rằng Temporal của M1 là đóng góp.
4. M2 extra: bỏ lọc công ty/quý (paper TG-RAG: bỏ lọc thời gian 0,599 → 0,382). Chưa có số của mình.

## 4. Báo cáo nên ghi thế nào

- Gọi là **"ablation theo thành phần của từng cơ chế"** (mỗi cơ chế gỡ phần cốt lõi của nó), không hứa "ablation đủ hết"; bảng §1 là bảng độ phủ, ô trống ghi rõ "chưa làm" kèm lý do (chi phí, hoặc không áp dụng).
- Với graph: nêu theo hai tầng. (a) điểm cuối: nhỏ khi dữ liệu đã chuẩn hóa (M2, M2 extra), lớn ở câu cần quan hệ giữa nhiều phiên bản (M3 extra Change (i)); (b) chất lượng và chi phí: M3 đổi graph ít hơn, note nén ngữ cảnh (1.004 so với 2.338 đến 6.444 token ở Change (i)).
- Agent: nêu rõ trên VersionQA agent **không vượt pipeline** (A 0,931 so với 0,933; B 0,842), vì dữ liệu đã tổ chức và câu hỏi nêu rõ phiên bản và tài liệu; lợi thế của agent chỉ thấy ở M1 extra (A4 71,07 so với pipeline 56,91) và M2 gốc (i 0,853 so với f 0,700), nơi pipeline thiếu thông tin điều hướng. Đây là suy luận từ số đo, chưa kiểm bằng thí nghiệm riêng.
- Ghi giới hạn chung: một lần chạy mỗi cấu hình, chênh dưới ~1 đến 2 điểm không kết luận; judge là LLM, chưa kiểm bằng người (trừ M1 `eval/13`); điểm tune lạc quan vì sửa theo chính bộ tune; so với paper chỉ cùng chiều, không cùng nền (embedding, chunk, model khác).
- Khi so với paper: VersionRAG bỏ Change −8,3 điểm tổng (94,4 → 86,1); mình −1,9 đến −3,2 (K=15 / K=5), cùng chiều ở Change (i), khác ở Change (e).

## 5. Cách trình bày khi tổ hợp quá nhiều (2026-12-08)

Tổ hợp đầy đủ (dense/hybrid × lọc × reranker × graph × K × công cụ agent) bùng nổ nên không đo hết; M1 extra mà thêm cross-encoder thì thêm một chiều nữa. Cách trình bày:
- **Ablation một chiều quanh cấu hình chính** (one-factor-at-a-time): lấy cấu hình chính của mỗi bộ làm gốc, mỗi lần bỏ/đổi **một** thành phần (graph, lọc, reranker, K), không đo tích chéo. Số lần chạy tuyến tính theo số thành phần, không nhân.
- **Hai thang cố định làm khung** cho mọi bộ: agent (chỉ text → + vector → + vector + graph) và pipeline (vector → + graph). Thành phần riêng của từng bộ (cross-encoder, `temporal_search`, `timeline`, lọc phiên bản) là **cột phụ**, ghi ✓/✗/N/A, không thuộc thang.
- **Một bảng độ phủ** (mục 1b, 1c) trong báo cáo, kèm câu "mỗi ô chạy một lần; ô ✗ chưa làm, lý do: chi phí hoặc không áp dụng"; chỉ kể kết luận cho ô đã đo.
- Kết luận viết theo thành phần ("graph", "lọc", "reranker"), không theo tổ hợp; nêu rõ **tương tác chưa đo** (ví dụ graph + reranker cùng lúc) là giới hạn.

**Pipeline cần thêm gì?** Đủ cho khung hai thang (vector → + graph) ở 4/6 bộ (M1 và M1 extra không có graph). Cột phụ còn thiếu theo thứ tự quan trọng: (a) M2 extra lọc công ty/quý; (b) M1 các biến thể thời gian; (c) M1 extra thang pipeline (hiện một điểm). Không cần bù hết: (b) và (c) có thể ghi "chưa làm", vì M1 gốc đã có thang đầy đủ và M1 extra cùng cấu hình.

## 6. Agent chỉ text cho M2 extra: đã dựng, chưa chạy (2026-12-08)

- **Công cụ:** `scripts/ect_extra_m2/agent_text_tools.py` (`TextTools`: `list_files`, `grep`, `read_file`; `read_file` ≤ 200 dòng, ≤ 20.000 ký tự ≈ một transcript; `grep` mặc định 30, tối đa 100 dòng, cắt 300 ký tự; đường dẫn sai trả thư mục cha gần nhất). Kho dựng từ `cleaned_content` của transcript (cùng văn bản ingest), `local/ect_text/{t3,t4}/<MÃ>/<năm>-q<N>.txt`: t3 384 file (2020-Q1 đến 2023-Q4), t4 480 file (đến 2024-Q4); 24 thư mục công ty; dòng đầu mỗi file ghi công ty, kỳ gọi, nguồn. Mã công ty trong thư mục đã bỏ hậu tố ` US` (ADSK, BIDU) để khớp mã trong prompt.
- **Prompt (không tune, theo tiền lệ M2 extra):** `agent_extra_m2_text.md` (t3) và `agent_extra_m2_text_t4.md` (t4) chép **nguyên văn** `agent_extra_m2.md` / `agent_extra_m2_t4.md`, chỉ đổi 13 dòng phụ thuộc công cụ (mở đầu, mô tả kho, dòng "Tools:", các luật nhắc `search_events`, `timeline`, `compare_values`, `coverage`, `event_id`, `[MULTI-QUARTER]`). Mọi luật còn lại giữ y hệt: danh sách công ty, định dạng quý, từ chối, `Checks/Refusal/Answer`, ví dụ. Giống cách hai agent có/không `timeline` chỉ khác dòng "Tools:" và một luật. Vì vậy chạy thẳng, không tune 50 câu.
- **Chạy:** `agent_run.py --text --prompt extra_m2_text --tag text_t3 --idx all` (t3, 656 câu) và `ECT_PROFILE=t4 ... --prompt extra_m2_text_t4 --tag text_t4 --idx all` (t4, 1.005 câu). Giữ `max_steps` 8 và `max_total_tokens` 200.000 như agent v3 để so được; cache `data/llm_cache/agent_extra_m2_<tag>/`, judge chung `judge_extra_m2_elem`; `trace` giờ lưu đủ văn bản công cụ (trước cắt 600 ký tự).
- **Hai bộ và nhiễu:** t4 gồm 656 câu cũ + 349 câu mới trên kho 480 bài. Trả lời lại 656 câu cũ trên kho mới là một phần của chính lần chạy t4, nên so hai lần (t3 và t4) trên 656 câu cũ cho biết 96 bài 2024 có gây nhiễu không (pipeline: K=5 0,772 → 0,767, K=20 0,792 → 0,791).
- **Ước chi phí đủ 1.005 câu (chưa đo):** transcript trung bình 3.300 token (tối đa 5.900); câu cần 1 đến 4 transcript thì 3.000 đến 25.000 token đọc mỗi câu; ước 10 đến 40 triệu token vào, vài USD ở giá GPT-4o-mini. Rủi ro: câu cần ≥ 6 transcript có thể chạm trần 200.000 token hoặc 8 bước.

## 7. Số đo đầy đủ đã chạy ngày 2026-12-08 (token, thời gian, cache)

**M3 extra, ba agent và hai ablation pipeline (869 câu):** bảng đủ điểm theo nhóm, bước, công cụ, token vào/ra/cache, thời gian, công cụ lỗi, chạm trần: `06_NEW_TEMPORAL_CONFLICT_CANDIDATES.md` (sau §9.4j, "Kết quả ba agent trên đủ 869 câu") và §9.5 (ablation bỏ Change K=5 và K=15). Dữ liệu thô: `local/versionqa/agent_{a,b,c}_full/`, `ablate_nochange_k{5,15}/`.

**M2 extra, agent chỉ text (`agent_run.py --text`, GPT-4o-mini, `max_steps` 8, 20 luồng, một lần):**

| Bộ | Câu | Correct | Có đáp án | Unanswerable | Từ chối | Bước | Công cụ/câu | Token vào/câu | Token ra/câu | Thời gian/câu (giây) | Ước USD (giá niêm yết) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t3 (384 bài) | 656 | **0,7538** | 0,6986 | 0,925 | 61 | 3,23 | 7,82 (`grep` 3.558, `read_file` 1.535, `list_files` 14) | 20.382 | 354 | 8,93 (p50 8,18; p90 17,77) | 2,15 |
| t4 (480 bài) | 1.005 | **0,7630** | 0,7053 | 0,9272 | 143 | 3,19 | 7,67 (`grep` 5.375, `read_file` 2.321, `list_files` 64) | 20.741 | 343 | xem ghi chú | 3,33 |

So trên t3 cùng 656 câu: agent text 0,754; agent v3 không `timeline` 0,761; agent v3 có `timeline` 0,778; pipeline K=5 0,772; K=20 0,792. Thang agent M2 extra: text 0,754 → vector 0,761 → vector + graph 0,778 (chênh 0,7 và 1,7 điểm, nằm trong khoảng nhiễu một lần chạy). Agent text tốn token vào gấp ~1,5 lần v3 (~12.100) nhưng giá niêm yết tương đương (~2,15 USD cho 656 câu), cả 656 câu dừng bằng `answer`. Chạy t3 trong 340 giây; nhà cung cấp trả 404/429 (`minimum_discount_not_met`) nhiều lần, script thử lại có chờ. Dữ liệu: `local/ect_run/agent_text_t3/`, log `local/ect_text_t3.log`; cache `data/llm_cache/agent_extra_m2_text_t3`.

## 8. Cách trình bày khi bảo vệ (pipeline không đo chéo được)

1. **Nói thẳng thiết kế thí nghiệm:** "mỗi cơ chế có một cấu hình chính; ablation gỡ **một thành phần mỗi lần** (one-at-a-time), không đo tích chéo vì tổ hợp tăng theo cấp số nhân (dense/hybrid × lọc × reranker × graph × K × công cụ agent) và mỗi lần chạy tốn LLM." Đây là thông lệ ablation, không phải điểm yếu cần giấu.
2. **Chia theo trục, mỗi trục một câu hỏi nghiên cứu**: (i) graph có giúp không (có ở M2, M2 extra, M3, M3 extra); (ii) chỉ mục có giúp agent không (thang text → vector → vector + graph ở M1, M2, M2 extra, M3 extra); (iii) thành phần thời gian có giúp không (M1: lọc, điểm, reranker; M3: lọc trạng thái). Mỗi trục dùng đủ bộ nơi nó áp dụng được; ô không áp dụng ghi N/A (M1 không có graph).
3. **Đưa bảng độ phủ** (mục 1b, 1c) lên một slide: hàng = bộ, cột = thành phần, ô = ✓/✗/N/A. Hội đồng thấy ngay cái đã đo và cái chưa; ô ✗ có lý do (không áp dụng, chi phí, hoặc đã chốt không làm).
4. **Kết luận ở mức thành phần, kèm điều kiện:** "graph gần như không đổi điểm khi dữ liệu đã chuẩn hóa (M2: +0 đến +2,5); đáng kể ở câu cần quan hệ giữa nhiều phiên bản (M3 extra Change (i): bỏ thì mất 17 đến 20 điểm, tăng K không bù)". "Chỉ mục giúp agent khi kho lớn và không có tên file hữu ích (M3 extra B 0,842 → A 0,931), không giúp khi mỗi tài liệu nhỏ và tên file đủ định vị (M2 extra text 0,754 so với 0,778)". Không nói "graph luôn tốt hơn".
5. **Nêu giới hạn trước khi bị hỏi:** một lần chạy mỗi cấu hình, chênh dưới 1 đến 2 điểm không kết luận; judge LLM chưa kiểm bằng người (trừ M1); tune trên bộ nhỏ nên điểm tune lạc quan (A 0,955 → 0,931, B 0,932 → 0,842); không đo tương tác giữa các thành phần; so với paper chỉ cùng chiều vì nền khác.
6. **Nếu bị hỏi "sao không đo chéo":** trả lời bằng số thí nghiệm. Ví dụ M3 extra có 3 agent + 2 ablation pipeline = 5 cấu hình + pipeline gốc; đo chéo (graph × lọc phiên bản × K × agent) cần ≥ 24 cấu hình × 869 câu × 3 bước LLM; và kết quả đo từng trục đã nhất quán (graph chỉ quan trọng ở Change (i)), nên tương tác không đổi kết luận chính.

**Kết quả t4 (ghi 2026-12-08, 1.005 câu, GPT-4o-mini, `max_steps` 8, 20 luồng, một lần):** Correct 0,7630 (có đáp án 744: 0,7053; unanswerable 261: 0,9272); 656 câu cũ 0,7660, 349 câu mới 0,7572; từ chối 143 (63 unanswerable, 80 có đáp án); fully-correct 0,6119. Dừng: `answer` 1.000, `max_tokens` 4 (chạm trần 200.000 token), `llm_error` 1 (câu 956: 166.873 token vượt trần 128.000 của model, HTTP 400 `context_length_exceeded`); 5 câu không có điểm judge (343, 454, 483, 825, 956) và bị tính sai. Token: 20.844.816 vào (9.257.728 trúng cache nhà cung cấp, 44%), 344.286 ra; ước 3,33 USD giá niêm yết. Công cụ: `grep` 5.375, `read_file` 2.321, `list_files` 64.
- **So cùng 1.005 câu:** agent text 0,763; agent v3 0,767; v3 không `timeline` 0,779; pipeline K=5 0,777 (có graph) và 0,760 (không graph); K=20 0,801 (có graph) và 0,805 (không graph). Thang agent M2 extra t4: text 0,763 → vector 0,779 → vector + graph 0,767: không đơn điệu, các chênh lệch (≤ 1,6 điểm) nằm trong khoảng nhiễu một lần chạy.
- **Nhiễu giữa hai kho (656 câu cũ trả lời lại):** t3 0,7538, t4 0,7660 (+1,2 điểm); 118 trong 656 câu đổi điểm giữa hai lần chạy (t3 hơn 54, t4 hơn 64): đổi theo cả hai chiều, nên là nhiễu của lần chạy chứ không phải 96 bài 2024 làm hỏng câu cũ.
- **Sự cố:** t4 bị Surplus trả 404 `minimum_discount_not_met` từ 17:57:35 đến 18:17 (mức giảm tốt nhất 75% dưới ngưỡng 80% của tài khoản; đã xác nhận bằng gọi thử trực tiếp), 29 câu cạn lần thử; sau khi nhà cung cấp hoạt động trở lại, chạy lại cùng cấu hình với `--retries 1`: các câu đã xong trúng cache, 29 câu bị 404 chạy lại bình thường. **Lưu ý số đo (sửa 2026-12-08):** `summary.json` của lần chạy lại tính cả lượt phát lại từ cache (wall trung bình 0,77 giây không đại diện), nhưng **độ trễ thật của lần chạy đầu vẫn còn** trong `output/20261208_175657/llm_calls.jsonl` (các dòng `kind=llm_call`; `rows.jsonl` của lần đầu chưa được ghi vì tiến trình bị dừng). Từ đó: 3.651 lượt gọi thành công, `e2e` trung bình 3,77 giây (p50 2,74; p90 6,90; max 69,3; không tính thời gian chờ thử lại 3,68), 387 lượt gọi thất bại (404/400), token thật lần đầu 20.649.123 vào (9.029.376 cache nhà cung cấp, 44%) và 353.949 ra; thời gian LLM cộng theo câu (987 câu có đo) trung bình 13,0 giây, p50 10,19, p90 26,01. Các số này gồm giai đoạn Surplus chậm/kẹt nên là cận trên; t3 chạy một lần trọn, có `rows.jsonl` đủ (wall trung bình 8,93 giây mỗi câu), là số độ trễ sạch hơn.
- **Giới hạn riêng của agent text:** 5 câu (0,5%) không trả lời được do vượt trần ngữ cảnh (4 chạm 200.000 token, 1 vượt 128.000 của model); `max_total_tokens` 200.000 đặt cao hơn trần 128.000 của GPT-4o-mini nên một câu bị model từ chối trước khi tới trần của agent. Agent text đọc nguyên transcript nên tốn ngữ cảnh hơn đọc sự kiện đã trích.
