# Bài mới về conflict theo thời gian (Cơ chế 3): ứng viên thay hoặc bổ sung FactConsolidation

> Ghi 2026-11-30. Tìm bằng web rồi **đọc nguồn gốc** (arXiv HTML, repo GitHub, thẻ Hugging Face, datasets-server). Chưa tải dữ liệu, chưa chạy gì. Yêu cầu của người dùng: bài phải nêu rõ **prompt, model, bộ dữ liệu vừa đủ lớn, cấu trúc cũ/mới**, kèm chỉ số và mã. Bài nào thiếu thì xếp xuống dưới và ghi lý do.
>
> **Giới hạn đọc:** nội dung trang được đọc qua công cụ tóm tắt, nên trích dẫn nguyên văn chỉ là đoạn ngắn (khoảng 125 ký tự); toàn văn prompt nằm trong file nguồn, không chép lại ở đây. "không tìm thấy" = đã tìm trong các trang đọc được nhưng nguồn không nói. Các nhận định "hợp với đồ án" là của mình, không phải của bài.

## 0. Kết luận ngắn

| Hạng | Bài | Đủ yếu tố? | Nặng/nhẹ | Hợp Cơ chế 3 |
|---|---|---|---|---|
| 1 | **MEME** (arXiv 2605.12477) | **Đủ** (chỉ thiếu số câu từng loại) | **Nhẹ**: bản `nofiller` ~4,5K token mỗi episode, 51,6 MB cả bộ | Có Cascade, Absence, Deletion, Tracking; dữ liệu tổng hợp dạng hội thoại |
| 2 | **MINTEval** (arXiv 2605.18565) | **Gần đủ** (thiếu số câu chính xác, giấy phép mã, lệch nhiệt độ) | **Nặng**: 86K đến 195K token mỗi phiên | **Sát nhất** với dữ liệu của mình (lịch sử sửa đổi Wikipedia thật, có câu lịch sử) |
| 3 | STALE (arXiv 2605.06527) | Thiếu embedding, decoding; không có câu lịch sử | Nặng: ~151,8K token mỗi câu | Chỉ hỏi trạng thái hiện tại |
| 4 | MemConflict (arXiv 2605.20926) | Thiếu giấy phép, model trả lời, schema | Nặng: ~204K token mỗi episode | Có động/tĩnh/có điều kiện |
| 5 | Temporal Wiki + Unified Clark (arXiv 2506.07270) | Thiếu prompt, số bản ghi, tên embedding | Chưa biết | Có câu hỏi theo năm |

Chỉ **MEME** qua được mọi yếu tố mình đặt ra (còn thiếu số câu từng loại). **MINTEval** gần đủ và sát dữ liệu của mình nhất nhưng nặng. Ba bài còn lại thiếu yếu tố chính nên xếp sau.

### 0.1. Ba bộ khác nhau thế nào (FactConsolidation, MEME, MINTEval)

Cả ba đều là **benchmark**: ra đề rồi đem các hệ có sẵn đi thi, không bài nào đề xuất hệ mới. Khác nhau ở thiết kế đề:

| | FactConsolidation (cũ) | MEME | MINTEval |
|---|---|---|---|
| Dữ liệu | Câu fact phản thực, một dòng một fact | Hội thoại tổng hợp nhiều phiên | Lịch sử sửa Wikipedia và GitHub thật |
| Tín hiệu thời gian | Chỉ số thứ tự | `timestamp` từng phiên | `timestamp` từng bản chụp |
| Hỏi gì | Giá trị mới nhất | Trước/sau khi đổi; Cascade (fact phụ thuộc), Absence (không còn chắc), Deletion, Tracking | Mới nhất, trạng thái cũ, thứ tự, đếm, nhiều bước |
| Kích thước | 100 câu mỗi dòng, 6K–262K token | 684 câu, ~4,5K token/episode (bản nhẹ) | ~3,1K câu, 86K–195K token/phiên |
| Chấm | SubEM bằng luật | LLM judge (GPT-4o) | EM bằng luật |
| Đo phần nào của đồ án | Evolution, giá trị cuối | Evolution + xóa + lan truyền | Evolution trên dữ liệu thật, có truy vấn lịch sử |

Một phiên MINTEval = toàn bộ lịch sử sửa của một bài Wikipedia (trung bình 99 bản chụp, mỗi bản ~2K token, theo phép chia 195K ÷ 99 của mình) hoặc một repo GitHub (trung bình 61 commit). Phân bố số lần sửa mỗi bài: không tìm thấy.

---

## 1. MEME: Multi-entity & Evolving Memory Evaluation (bài đầy đủ nhất)

Nguồn: https://arxiv.org/html/2605.12477 ; repo https://github.com/SeokwonJung-Jay/MEME-public ; dữ liệu https://huggingface.co/datasets/meme-benchmark/MEME ; datasets-server `config=nofiller`.

**Bài làm gì.** Benchmark (không đề xuất hệ mới). Mỗi episode là một chuỗi phiên hội thoại theo thời gian; có thực thể được cập nhật nhiều lần. Đo 6 nhiệm vụ: Exact Recall, Aggregation, Tracking, Deletion, Cascade (giá trị phụ thuộc phải đổi theo khi nguồn đổi), Absence (đáp án cũ có thể không còn đáng tin, gold = "Uncertain").

| Yếu tố | Nội dung | Nguồn |
|---|---|---|
| **Prompt trả lời** | Có, hằng `UNIFIED_ANSWER_PROMPT` trong `code/agents/base.py`; một tin nhắn user, không có system prompt. Đại ý: "Answer the user's question based ONLY on the context provided below"; nếu không có trong ngữ cảnh thì nói không có; "Answer with ONLY the value" | repo `code/agents/base.py` |
| **Prompt judge** | Có, `code/eval/judge.py`, chọn theo loại nhiệm vụ (mặc định, Cascade, Absence, Deletion, Aggregation, Tracking). Exact Recall không dùng LLM, chỉ khớp chuỗi con không phân biệt hoa thường. Bài còn có Phụ lục D (verbalization, verification, ingestion, retrieval, answer, judge, lọc filler) | `judge.py`; paper App. D |
| **Model** | Trả lời: `gpt-4.1-mini` (bài còn thử Opus 4.7 làm LLM trong). Judge: `gpt-4o`, temperature 0, đầu ra JSON. Verbalization: gpt-4o; kiểm ngữ nghĩa: Gemini 2.5 Flash; lọc xung đột: gpt-4o-mini. Embedding: `text-embedding-3-small`. Temperature 0 (0,9 chỉ cho prompt SIMBA). Baseline in-context: `gpt-4.1-mini`, temperature 0, `max_tokens` 500 | paper; `in_context_baseline.py`; `judge.py` |
| **Dữ liệu** | Công khai, CC BY 4.0, 51,6 MB. v1.1 (2026-11-27): **684 câu sau thay đổi** (v1.0: 694; bỏ 10 câu Absence gold sai). 100 episode (50 đời sống cá nhân, 50 dự án phần mềm), ~35K token mỗi episode ở bản filler32k. Ba cấu hình: `nofiller` 100 episode, `filler32k` 100, `filler128k` 40 | HF card; datasets-server |
| **Bản ghi thật** | Episode `pl_001`: gốc đổi từ "lactose intolerance" sang "high blood pressure". 5 phiên, 4.508 token, 7 nhiệm vụ. Câu Tracking: *"List all vehicles I've had over time, from earliest to latest."* → `Zyvanta Sedan, Therwyn Compact, Xylorim Scooter`. Câu Cascade: *"What medication am I taking?"* → `multivitamin`. Mỗi phiên có `timestamp`, `evidence_type`, `gold_facts` | datasets-server row 0 |
| **Cấu trúc cũ/mới** | Phiên theo thời gian, mỗi thực thể bị cập nhật tối đa 3 lần có thứ tự. Có `before_questions` (trước đổi) và `after_questions` (sau đổi): có cả câu hỏi trước và sau. Gold ở mức phiên (`evidence_session_indices`) và `gold_facts` | HF; README dataset |
| **Chỉ số** | Độ chính xác theo từng nhiệm vụ bằng LLM judge (GPT-4o). Judge đồng ý với tác giả 142/144 mẫu (98,6%, κ = 0,965) | paper |
| **Kết quả baseline** (gpt-4.1-mini) | MD-flat tổng 0,42 (Cascade 0,05; Absence 0,06); in-context 0,41; sáu hệ bộ nhớ trung bình 0,24 (Cascade 0,03; Absence 0,02). Với Opus 4.7: MD-flat 0,55 (Cascade 0,32; Absence 0,60), chi phí gấp ~23 lần. Sáu hệ: BM25, Dense, Mem0, Graphiti, MD-flat, Karpathy Wiki | paper Table 2 |
| **Mã** | MIT (mã), CC BY 4.0 (dữ liệu). Có `code/eval/` (`run_agent.py`, `judge.py`, `golden_memory.py`, `in_context_baseline.py`, `budget_tracker.py`) | repo |

**Nhiệm vụ nào là cập nhật/xung đột:** Cascade, Absence, Deletion, Tracking. Không phải: Exact Recall, Aggregation.

**Chưa tìm thấy / chưa kiểm:** số câu từng loại nhiệm vụ (README chỉ ghi tổng); tổng token cả `nofiller` và chi phí chạy một hệ (chưa mở `budget_tracker.py`); văn bản prompt đầy đủ (chỉ có đoạn trích).

**So với dữ liệu của mình:** hội thoại tổng hợp, thực thể bịa (tên như "Zyvanta Sedan"), **không có trang Wikipedia, không có sửa một phần**; chỉ chạm một phần Evolution (có Deletion và Tracking, gần hơn FactConsolidation). Ưu điểm: có mốc thời gian từng phiên, có câu trước và sau thay đổi, có judge công khai.

---

## 2. MINTEval (gần đủ, sát dữ liệu của mình nhất, nhưng nặng)

Nguồn: https://arxiv.org/html/2605.18565 (NeurIPS 2026) ; repo https://github.com/amy-hyunji/MINTEval ; dữ liệu https://huggingface.co/datasets/dinobby/MINTEval.

**Bài làm gì.** Benchmark cập nhật qua nhiều phiên bản lịch sử: **lịch sử sửa đổi Wikipedia thật** (Featured/Good Articles, qua MediaWiki API) và **lịch sử commit GitHub** (repo Python từ 100 sao). Mỗi phiên bản là một bản chụp đầy đủ của bài, kèm thời gian. Loại câu: Simple (trạng thái mới nhất), History (trạng thái cũ, "lookback" = lùi bao nhiêu phiên bản), Ordering, Counting, Multihop.

| Yếu tố | Nội dung | Nguồn |
|---|---|---|
| **Prompt trả lời** | Có trong mã chạy (không có thư mục `prompts/` riêng). `src/fullcontext/run_fullcontext_unified.py`: một tin nhắn user, mở đầu "You are given the full context for a problem. Read the context carefully and put your final answer inside `\boxed{}`"; có `<context>`, `<problem>`, "Your answer:". Có biến thể chọn một trong các ứng viên và biến thể danh sách theo thứ tự. Mỗi mục ngữ cảnh có tiền tố `[timestamp: <ts>]`. `_common.py` có `SYSTEM_PROMPT` ("You answer questions based on the provided context"). Prompt theo từng bộ nằm ở `memagent/prompts/<dataset>.md` (không thấy trong cây thư mục) | repo |
| **Prompt judge** | **Không có** trong repo: `eval.py` chấm bằng chuỗi (không LLM). Bài nêu thang 5 mức và judge Gemini chỉ cho phân tích phụ (có mặt bằng chứng), không có prompt trong các file đọc được | paper; `eval.py` |
| **Model** | Trả lời: Qwen3.6-35B-A3B (ngữ cảnh 65K), thay thế Gemini-3.1-Flash-Lite. Sinh câu hỏi: Gemini-3.1-Pro. Embedding: Qwen3-Embedding-4B (thay thế Gemini-Embedding-001); RAG lấy top-5. Hệ bộ nhớ: SimpleMem (Gemini-3.1-Flash-Lite), Mem-α (Qwen3-4B), MemAgent (Qwen2.5-14B-Instruct), AtomMem (Qwen3-8B). Bài ghi temperature 0, nhưng **script mặc định 0,7** (top_p 0,95, max_tokens 1024): hai nơi lệch nhau, phải xem script chạy | paper; script |
| **Dữ liệu** | Công khai, CC BY 4.0 (thẻ HF), 595 phiên. Tách: `wiki_revisions` 196 phiên (155 MB), `github_commits` 200 (64 MB), `multi_turn_dialogue` 100 (153 MB), `state_tracking` 99 (0,2 MB). Wiki: ~1,5K câu, trung bình 195K token, 99 lần cập nhật mỗi phiên. Git: ~1,6K câu, 86K token, 61 lần cập nhật. Có phiên tới 1,8M token | HF card; datasets-server |
| **Bản ghi thật** (`wiki_revisions` dòng 0) | `id` = "The Bhoys from Seville"; `contexts[0]` mốc 2006-03-12T15:48:25Z, bản chụp đầy đủ bài về đội Celtic mùa 2002/03; `contexts[1]` mốc 2006-03-12T16:40:30Z, bản sửa thêm. ~100 bản chụp, cuối cùng 2007-06-13. 7 câu, ví dụ: *"In what year did the article first state that Henrik Larsson was named man of the match?"* → `2006` (`simple`); câu Ordering → `Campain Results, See also, References, Background` | datasets-server row 0 |
| **Cấu trúc cũ/mới** | Mỗi bản sửa là một chunk có mốc thời gian; **có câu về trạng thái cũ** (History, Ordering) và trạng thái mới nhất (Simple). Gold: câu hỏi sinh từ toàn bộ lịch sử; **không có gold ở mức câu/đoạn**. Kiểm tay: 95,6% câu tự nhiên và đúng (6 người, 20% số phiên) | paper |
| **Chỉ số** | Exact Match đã chuẩn hóa (chấm bằng luật). Chuẩn hóa: hạ chữ, bỏ dấu câu, bỏ a/an/the **và "and"**, gộp khoảng trắng; EM = 1 nếu khớp một gold; F1 theo token. Lấy đáp án từ `\boxed{}` cuối cùng | `_common.py` |
| **Kết quả baseline** (Qwen3.6-35B-A3B, EM %, Wiki) | Simple: Full 23,3; RAG 36,7; HippoRAG 37,9; AtomMem 16,9; Mem-α 49,9; MemAgent 54,2. History: 14,5 / 30,2 / 31,1 / 15,7 / 20,6 / 28,8. Git Simple: Full 82,0; RAG 81,5. Tổng bốn miền: Full 21,0; RAG 29,5; HippoRAG 32,3; MemAgent 33,4; SimpleMem 30,3 | paper Table 4 |
| **Mã** | `eval.py` (EM, F1), script chạy từng hệ. **Không có LICENSE ở gốc repo** (chỉ có LICENSE của HippoRAG nhúng trong `src/hipporag/`) | repo |

**Còn thiếu:** số câu chính xác của tập wiki và git (bài chỉ ghi tròn 1,5K và 1,6K); giấy phép mã; xung đột nhiệt độ 0 và 0,7; văn bản prompt `memagent/prompts/*.md`.

**Nặng:** mỗi phiên 86K đến 195K token nên lập chỉ mục cả bộ rất tốn. Mỗi phiên độc lập nhau, nên có thể lấy **tập con** (ví dụ vài chục phiên Wiki). Chưa ước chi phí cụ thể.

**So với dữ liệu của mình:** gần nhất vì dùng **lịch sử sửa đổi Wikipedia thật**, mỗi bản chụp là cả bài, và có câu hỏi trạng thái cũ. Khác: không có sửa một phần của chunk (mỗi bản chụp là nguyên bài), không có phân biệt Falsehood.

---

## 3. STALE (thiếu một phần, loại vì nặng và không có câu lịch sử)

Nguồn: https://arxiv.org/html/2605.06527 ; repo https://github.com/icedreamc/STALE (MIT) ; https://huggingface.co/datasets/STALEproj/STALE (CC BY 4.0).

- **Có:** prompt judge (`STALE/Evaluation/judge_prompts.py`, Phụ lục E.1; ba chiều chấm: nhận ra thông tin cũ có thể hết hiệu lực, tiền đề giả dựa trên M_old, tác vụ ngầm phải theo M_new); prompt trả lời (`run_target_model.py`, `build_prompts`); prompt dựng dữ liệu (`STALE/Generation/`).
- **Model:** dựng dữ liệu bằng Qwen3.5-Plus, GPT-5.2, Gemini-3.1-pro...; judge Gemini-3.1-flash-lite (đồng ý người 95,8%); đánh giá 9 LLM (GPT-4o-mini 8,7%; Gemini-3.1-pro 55,2%...) và các hệ bộ nhớ (Mem0 8,3%; Zep 6,0%; A-mem 5,1%; LightMem 17,8% với GPT-4o-mini). Phương pháp của họ CUPMem đạt 68,0%.
- **Dữ liệu:** 400 dòng, 306 MB, 1.200 câu (3 câu thăm dò mỗi dòng), **~151,8K token mỗi dòng** (50 phiên), tổng ~60M token. Ví dụ: `M_old` "I've been based in Seattle for the last few years." → `M_new` "…settling into my new place in Austin…"; gold ở mức phiên (`relevant_session_index` [13, 33]).
- **Lý do xếp sau:** (1) **Chỉ hỏi trạng thái hiện tại, không có câu lịch sử/as-of**; (2) mỗi câu kèm ngữ cảnh ~150K token; (3) không tìm thấy tên embedding và tham số decoding.

## 4. MemConflict (thiếu giấy phép, model trả lời, schema)

Nguồn: https://arxiv.org/html/2605.20926 ; repo https://github.com/TaoZhen1110/MemConflict (địa chỉ in trong bài là `TaoZhen1210`, trả 404; `TaoZhen1110` đúng).

- **Prompt:** có, thư mục `Prompt/` (Prompt1_1 … 4_4) và Phụ lục A (hình A1 đến A5; A5 là prompt khớp đáp án: chấm 0 hoặc 1 theo đáp án tham chiếu). Prompt trả lời từng hệ nằm trong `Evaluation/eval_*.py` (chưa đọc).
- **Model:** dựng dữ liệu và chấm đều `gpt-5.0-mini` (`OPENAI_MODEL` trong `.env.example`), tức judge trùng model dựng. Hệ đánh giá: A-Mem, LangMem, Letta, MemOS, Mem0, Memobase (không ghi phiên bản). **Embedding, decoding, model trả lời: không tìm thấy.**
- **Dữ liệu:** `Data/Step4_4.jsonl` (39,7 MB, 30 dòng); bài dùng 12 episode, trung bình 124 câu mỗi episode (~1.490 câu), ~52 phiên, 2.349 lượt, ~204K token mỗi episode. **Giấy phép: không tìm thấy.** Schema đầy đủ và một ví dụ QA hoàn chỉnh: không tìm thấy.
- **Cấu trúc:** timeline hằng tháng 01/2022 đến 12/2025; ba loại xung đột: **động** (cập nhật thay thế), **tĩnh** (mâu thuẫn sau là sai, **không** được ghi đè), **có điều kiện**. Gold ở mức mục bộ nhớ.
- **Chỉ số:** AA (độ chính xác đáp án), UOCS (thứ tự cập nhật), CRS (nhận ra mâu thuẫn), SEH@K, SRS. Khớp bằng LLM kèm kiểm tay. Bảng 3 (AA trung bình): MemOS 0,554; Letta 0,487; A-Mem 0,445; Mem0 0,361; Memobase 0,355; LangMem 0,282; AA động từ 0,12 (Mem0) đến 0,50 (LangMem).
- **Lý do xếp sau:** thiếu giấy phép, model trả lời và schema; nặng (~204K token mỗi episode). **Điểm đáng giá:** loại *tĩnh* đo đúng điều "Evolution ≠ Falsehood" của đồ án.

## 5. Temporal Wiki + Unified Clark (loại tạm vì thiếu prompt)

Nguồn: https://arxiv.org/html/2506.07270v1 ; repo https://github.com/atahanoezer/TQA (MIT, thư mục `full_data_filtered/`).

- **Có:** dữ liệu công khai; câu hỏi theo năm (ví dụ *"Which team did Luka Modrić play for in 2010?"* → Tottenham Hotspur); bản chụp Wikipedia theo năm; gold ở mức tài liệu; phương pháp KO (trích bộ bốn S, R, O, mốc thời gian rồi chỉ trả lời từ mục khớp). Kết quả Unified Clark (ICL / RAG / KO): GPT-4o Mini 0,47 / 0,48 / 0,69; Llama 3.1 70B 0,43 / 0,68 / 0,76.
- **Thiếu:** phụ lục không có prompt (chỉ có định dạng dữ liệu); không nêu số bản ghi; tên embedding (chỉ ghi 512 chiều) và decoding không rõ; tên judge không nhất quán (Qwen-2 72B hay "Qwen 3.1 70B"). Chưa mở thư mục dữ liệu. Có thể xét lại nếu đọc thẳng repo.

---

## 6. Bài bị loại và lý do

| Bài | Lý do loại |
|---|---|
| **evolveQA** (arXiv 2510.19172) | Thiết kế tốt (922 câu AWS/Azure/WHO; có prompt Phụ lục D; judge Claude Sonnet 4, temperature 0) nhưng bài ghi "Code and data coming soon", **chưa có dữ liệu công khai**; và đo tri thức trong tham số, không phải RAG. Xem lại sau |
| **WikiRecentChanges** (ACL Findings 2026) | Không thấy link mã/dữ liệu; PDF không đọc được; đo xung đột giữa tri thức tham số và ngữ cảnh |
| **driftbench / FreshStack drift** (arXiv 2603.04532) | Dữ liệu công khai (203 truy vấn; 43.558 và 39.165 tài liệu của hai bản chụp LangChain) nhưng **chỉ truy xuất**, không hỏi đáp; không có prompt; nhãn gold do Command A (111B) chấm; giấy phép không tìm thấy |
| **When Retrieval Is Not Enough** (arXiv 2610.36308) | Chỉ phân tích lại FactConsolidation (đã có); không thấy repo |
| **Temporal Fact Conflicts in LLMs** (arXiv 2603.15892) | Tái lập DynamicQA/MuLan; không thấy mã hoặc dữ liệu |
| **MemTrace** (arXiv 2606.17328) | Có câu Current/Historical/Trajectory trên HaluMem-Medium nhưng không có URL dữ liệu, giấy phép, prompt judge, decoding |
| **multisource-membench** (arXiv 2605.30087) | Không tập trung cập nhật; 34.560 mẫu quá lớn; không giấy phép |
| **ViAdminShift** (arXiv 2611.03171) | Không đọc được PDF, chưa xác minh gì |
| **DRAGOn** (arXiv 2507.05713, https://github.com/RussianNLP/DRAGON, MIT) | **Chưa kiểm** (không phải đã loại): bộ dựng benchmark từ kho tin tức cập nhật định kỳ; có thể xét sau |
| Còn lại, chỉ thấy tên, **chưa mở**: Supersede (arXiv 2606.27472), PACMI (2610.05732), agent-memory-bench (github kishorhange111), MemBench `knowledge_update`, EMIR2 (2609.32584), DeclineCraft (2610.28340), RARE (2506.00789), Mem-Gallery (2601.03515, đa phương thức), MindMemOS (2608.12428), RAGStress (2610.04691, suy giảm chứ không phải thời gian) | Là manh mối, cần kiểm cùng các yếu tố trên. Hứa hẹn nhất cho lượt sau: Supersede, agent-memory-bench, MemBench |

## 6.5. Kết luận của chính tác giả và mức đồng bộ model (đọc thêm 2026-11-30)

> Đọc bản HTML qua công cụ tóm tắt, nên trích dẫn có thể lệch nhẹ; script và JSON đọc trực tiếp. Hai bài không đánh số phát hiện, số thứ tự dưới đây là của mình. Nguồn: https://arxiv.org/html/2605.12477 (MEME §4.1–4.4, §5, §6, Bảng 2, 13, 14), https://arxiv.org/html/2605.18565 (MINTEval §3.1, §4.1–4.4, §6, Phụ lục B, C), `scripts/run_*_all.sh` của MINTEval.

**MEME, tác giả kết luận:**
1. §4.2: "No system reliably solves dependency reasoning"; Cascade 0,03 và Absence 0,02 trung bình ở cấu hình mặc định.
2. §4.3: hầu hết hệ lưu cả quy tắc phụ thuộc lẫn sự kiện đổi, nhưng không kéo được sự kiện đổi ra lúc truy xuất, hoặc có kéo mà không dùng khi trả lời. Lỗi ở truy xuất và trả lời, không ở lưu trữ.
3. §4.2: đọc thẳng cả hội thoại (in-context) thắng về độ chính xác; hệ bộ nhớ thắng về chi phí khi dài.
4. §4.4: đổi sang LLM mạnh hơn (Opus 4.7), tối ưu prompt (SIMBA), tăng top-k, bỏ nhiễu đều không đóng được khoảng cách.
5. §5: hệ tương lai phải lưu quan hệ phụ thuộc như thông tin hạng nhất, lan truyền cập nhật lúc nạp (không phải lúc truy vấn), và truy xuất được fact phụ thuộc dù không trùng chữ với câu hỏi.
- Hạn chế (§6): đồ thị tri thức do tác giả tự viết; hội thoại do LLM sinh; chính 100 episode ~35K token; bản 128K chỉ 40 episode và 3 hệ; chỉ tiếng Anh; chưa thử episode không có phụ thuộc.

**MINTEval, tác giả kết luận:**
1. Tóm tắt, §6: mọi hệ đều thấp (trung bình 27,9%; trong văn bản còn có 27,7%, tự lệch); tốt nhất 33,4%, "far from saturated".
2. §4.1: hiệu năng bị giới hạn bởi truy xuất và dựng bộ nhớ: lỗi dựng bộ nhớ chiếm 41,7%, lỗi trả lời khi đã có bằng chứng chiếm 25,2%.
3. §4.2: càng hỏi lùi xa càng sai; có mốc thời gian rõ trong câu hỏi thì đỡ tụt.
4. §4.3: thêm nhiễu thì giảm, mạnh nhất với RAG khi nhiễu khác miền.
5. §4.4: hệ bộ nhớ ưu tiên **chèn** hơn **sửa/xóa** (chèn chiếm 87,6% thao tác của AtomMem, 65,9% của Mem-α).
- Không có mục hạn chế riêng; chỉ có kiểm tay 95,6% câu tự nhiên và đúng.

**Số câu MEME theo nhiệm vụ** (tính từ `meme_nofiller.json`, 100 episode, tổng 684): Exact Recall 100, Aggregation 100, Tracking 100, Deletion 100, Cascade 164, Absence 120.

**Mức đồng bộ model:**
- **MEME: đồng bộ.** Mọi hệ có LLM trong (Mem0, Graphiti, MD-flat, Karpathy Wiki) dùng `gpt-4.1-mini` cho cả dựng bộ nhớ và trả lời; judge GPT-4o. Ngoại lệ: Karpathy Wiki dùng quy trình trả lời riêng của nó; dòng in-context Sonnet 4.6 là model khác. Embedding `text-embedding-3-small` cho Mem0 và dense; embedding của Graphiti, Karpathy Wiki: không tìm thấy. Nhiệt độ 0 (Bảng 13). Mọi hệ chạy cùng 684 câu.
- **MINTEval: model trả lời đồng bộ, model dựng bộ nhớ khác nhau.** Qwen3.6-35B-A3B trả lời cho Full Context, RAG, HippoRAG, MemAgent, AtomMem, Mem-α (xác nhận qua script). Phần dựng bộ nhớ khác: MemAgent dùng RL-MemoryAgent-14B (nền Qwen2.5-14B), AtomMem dùng AtomMem-8B, Mem-α dùng Memalpha-4B. Bài không coi đây là nhiễu. **SimpleMem không có trong Bảng 4**: dùng Gemini-3.1-Flash-Lite và embedding Gemini, nên không so với các hàng Qwen. Full Context bị **cắt ở 65K token** trong khi ngữ cảnh trung bình 138,8K (bài không mô tả cách xử lý phần dư), nên hàng Full Context bất lợi hơn các hệ khác (suy luận của mình).
- **Nhiệt độ MINTEval:** bài ghi 0 (Phụ lục B), nhưng `run_fullcontext_all.sh` và `run_atommem_all.sh` mặc định 0,7; ba script còn lại không đặt nhiệt độ (lấy mặc định của runner, chưa đọc). Không thể biết số trong bài chạy bằng giá trị nào; không có thông tin về độ dao động.

---

## 6.6. Bổ sung: hệ trong MINTEval, ngữ nghĩa của gold, Qwen và GPU (2026-11-30)

> Nguồn: https://arxiv.org/html/2605.18565 (đọc hết), repo https://github.com/amy-hyunji/MINTEval (`scripts/`, `src/`), datasets-server `dinobby/MINTEval` (20 dòng đầu `wiki_revisions`), https://huggingface.co/Qwen/Qwen3.6-35B-A3B, https://openrouter.ai/qwen/qwen3.6-35b-a3b, https://artificialanalysis.ai/models/qwen3-6-35b-a3b. Đọc HTML qua công cụ tóm tắt; mã đọc trực tiếp. Chỗ nào là suy luận của mình đều ghi "[suy luận]".

### Các hệ được đánh giá (Bảng 4; mọi hệ trả lời bằng Qwen3.6-35B-A3B, riêng SimpleMem dùng Gemini)

Mỗi bản sửa (Wiki) hoặc commit (Git) là một chunk, nạp theo thứ tự thời gian, có tiền tố `[timestamp: …]`.

| Hệ | Cơ chế | Lưu gì | Model dựng bộ nhớ | Embedding | EM tổng (4 miền) |
|---|---|---|---|---|---|
| Full Context | Cả lịch sử trong prompt; quá 65K token thì cắt phần giữa, giữ đầu và cuối | Không | Không | Không | 21,0 |
| Base RAG | Mỗi bản sửa là một tài liệu, embed, lấy top-5 | Văn bản bản sửa + vector | Không | Qwen3-Embedding-4B | 29,5 |
| HippoRAG 2 | LLM trích bộ ba, dựng đồ thị tri thức, truy xuất top-5; không có cạnh thời gian | Đồ thị + vector | Không huấn luyện (LLM index = Qwen3.6-35B-A3B) | Qwen3-Embedding-4B | 32,3 |
| MemAgent | Đọc từng bản, mỗi bước viết lại toàn bộ một đoạn bộ nhớ; chạy lại từ đầu cho từng câu hỏi | Một đoạn văn bản | `RL-MemoryAgent-14B` (nền Qwen2.5-14B-Instruct, RL) | Không | 33,4 |
| AtomMem | Agent gọi lệnh tạo/đọc/sửa/xóa; bộ nhớ ngắn hạn + kho vector; tối đa 40 bước | Văn bản + vector | `AtomMem-8B` (nền Qwen3-8B, SFT + GRPO) | Qwen3-Embedding-4B | 22,1 |
| Mem-α | Agent chèn/sửa/xóa vào ba loại (lõi, ngữ nghĩa, sự kiện); quá dài thì tìm BM25 top-15 | Ba danh sách văn bản | `Memalpha-4B` (nền Qwen3-4B, RL) | Không (BM25) | 28,0 |
| SimpleMem | Nén thành đơn vị nhớ, gộp và khử trùng lặp, truy xuất theo ý định | Đơn vị nhớ nén + vector | Gemini-3.1-Flash-Lite (không huấn luyện) | Gemini-Embedding-001 | 30,3 (bảng riêng, Wiki 12,7; Git 32,2) |

- Model dựng bộ nhớ của MemAgent, AtomMem, Mem-α là checkpoint tác giả phát hành sẵn ("officially released checkpoints"), không thay được nếu không huấn luyện lại. SimpleMem không có mã trong repo.
- **Sửa/xóa (§4.4, Phụ lục C.4):** "thao tác" = lời gọi ghi bộ nhớ. AtomMem: chèn 87,6%, sửa 3,7%, xóa ~8,7% [suy luận bằng phép trừ]. Mem-α: chèn 65,9%, sửa 34,1%, xóa ~0%. Tác giả: thay đổi nhỏ bị coi là thông tin mới nên thông tin cũ và mâu thuẫn dồn lại.
- **Không hệ nào có mô hình hiệu lực thời gian**; mốc thời gian chỉ là chữ đứng đầu chunk.
- Full Context cắt ở 65K trong khi ngữ cảnh Wiki trung bình 195K: phần giữa bị bỏ (đọc từ mã, bài không nhắc). AtomMem tối đa 40 bước trong khi trung bình 99 bản sửa [suy luận: không đọc hết].
- Lệch nhiệt độ: bài 0; mã mặc định 0,7 (MemAgent, AtomMem, Full Context) và 0,0 (RAG, HippoRAG).

### Gold của MINTEval tính từ đâu

- Câu hỏi do Gemini-3.1-Pro sinh từ **toàn bộ lịch sử** (bản đầu, rồi từng bản sửa kèm giờ, người sửa, ghi chú); mỗi câu kèm các `revision_ids` hỗ trợ (Phụ lục A.4, §4.1). Prompt sinh câu hỏi không công khai (không có trong repo).
- Mốc tham chiếu là **bản mới nhất**. History hỏi "phiên bản cách bản mới nhất N lần sửa" (`n_steps_back` trong metadata, ví dụ 46, 35, 31, 18, 16, 99). Không thấy câu nào theo kiểu "đang ở phiên bản k, các bản sau không tồn tại" [suy luận từ định nghĩa và mẫu].
- Mỗi bài tối đa ~100 bản (17/20 dòng đầu có đúng 100).
- Phân bố trên 20 dòng đầu (150 câu): history 54, simple 34, multi-hop 30, ordering 24, counting 8.
- **Giữ 2–3 bản mới nhất thì gold gần như hỏng:** history (lùi 16–99 bản), ordering, counting (đếm "ever") không còn đúng; simple mẫu thật hỏi "năm/người sửa lần đầu"; multi-hop chủ yếu cũng cần bản cũ. Muốn dùng gold của họ phải nạp đủ lịch sử của từng bài.
- Mẫu thật (dòng 0, "The Bhoys from Seville"): simple *"In what year did the article first state that Henrik Larsson was named man of the match?"* → 2006; ordering *"…chronological order … sections first introduced…"*; counting *"How many distinct films has the article ever listed under a 'Shelved Films' section, up to the current version?"* → 3; multi-hop *"If you ignored every edit ever made by user Simon Burchell, what English name would the latest version use for the polity seated at Calakmul?"* → "Serpent Head Polity".

### Qwen3.6-35B-A3B (model trả lời của bài)

- MoE 35B tổng, 3B hoạt động; ngữ cảnh 262.144 token; Apache-2.0; ra 04/2026; mặc định chế độ thinking (tắt bằng `enable_thinking: False`).
- Số chính thức (thinking): MMLU-Pro 85,2; GPQA 86,0; SWE-bench Verified 73,4. **Không tìm thấy so sánh trực tiếp** với GPT-4o-mini, GPT-4.1-mini hay GPT-4o (Artificial Analysis trả N/A; số lẻ tẻ mâu thuẫn). Bài MINTEval không nêu chạy chế độ thinking hay không (chưa kiểm).
- Giá OpenRouter: $0,05–0,24 vào, $0,45–1,80 ra mỗi 1M token; Alibaba Cloud $0,38 và $2,25; GPT-4.1 mini $0,40 và $1,60 (nguồn Artificial Analysis).
- GPU (số tự tính từ số tham số, không phải số chính thức): BF16 ~70–72 GB; FP8 ~36 GB; 4-bit ~21–24 GB. KV cache nhỏ (chỉ 10/40 lớp dùng attention đầy đủ): ~0,65 GB ở 32K, ~1,3 GB ở 64K. 1×24 GB chạy Q4 sát; thẻ 16 GB cần đẩy expert sang RAM; Kaggle T4×2 có thể vừa nhưng chưa ai thử (T4 không có BF16/FP8, nên đi đường llama.cpp). Tốc độ cộng đồng tự báo ~120 tok/s trên RTX 4090 (Q4).

---

## 6.7. Chế độ thinking và nhiệt độ của MINTEval; quyết định của người dùng (2026-11-30)

> Nguồn: https://arxiv.org/html/2605.18565 (Phụ lục B, §3), repo https://github.com/amy-hyunji/MINTEval (`scripts/run_*_all.sh`, `src/*/run_*_unified.py`, `src/hipporag/tests_*.py`, `src/mem_alpha/config/memalpha_unified.yaml`, `_common.py`, `README.md`). Bài đọc đủ văn bản; tìm các từ "thinking", "think", "enable_thinking", "max tokens", "temperature".

**Bài không nói thinking bật hay tắt, và không nêu số token tối đa.** Chỉ có (nguyên văn, Phụ lục B): *"For all experiments, we set the decoding temperature to 0. Models are instructed to present the final answer wrapped in \boxed{}."* README chỉ có lệnh chung (`vllm serve Qwen/Qwen3.6-35B-A3B …` rồi `./scripts/run_<x>_all.sh`), không nêu lệnh dùng cho số trong bài.

Mặc định trong mã, **không thống nhất giữa các hệ**:

| Hệ | Biến điều khiển và mặc định | Nhiệt độ mặc định | Kết luận |
|---|---|---|---|
| Base RAG | `DISABLE_THINKING` = 1 (gửi `enable_thinking=False`), max_tokens 4096 | 0,0 | Thinking tắt |
| HippoRAG | `DISABLE_THINKING` = 1; áp cả cho các lời gọi nội bộ (OpenIE) | 0,0 | Thinking tắt |
| Mem-α | yaml `enable_thinking: false`; endpoint mặc định False (một đường dự phòng không đặt) | 0,7 | Thinking tắt (đường chính) |
| Full Context | `DISABLE_THINKING` = 0, `MAX_NEW` 2048 | 0,7 | Thinking bật; chuỗi suy luận dài có thể bị cắt trước `\boxed{}` [suy luận] |
| MemAgent | không có biến thinking; `post_chat` chỉ gửi model, messages, temperature, top_p, max_tokens | 0,7 | Mã không tắt; nhiều khả năng bật theo mặc định của Qwen3.6 [không xác định được] |
| AtomMem | như MemAgent; tự có `extract_boxed` riêng, không bóc `<think>` | 0,7 | Như MemAgent |

- `_common.extract_boxed` bóc khối `<think>…</think>` rồi lấy `\boxed{}` cuối cùng, nên đầu ra có thinking vẫn chấm được.
- **Hệ quả:** không thể biết Bảng 4 chạy chế độ nào; nhiều khả năng các hệ chạy chế độ khác nhau (bất đồng bộ trong chính bảng của họ). Nhiệt độ 0 trong bài lệch với mặc định 0,7 của ba script; không biết họ có truyền giá trị khác không. Nên số tuyệt đối của họ khó làm mốc.
- Đề xuất xác nhận với tác giả (repo `amy-hyunji/MINTEval`) nếu cần chắc.

**Quyết định của người dùng (2026-11-30):**
- **Nhiệt độ 0** cho mọi lần chạy (khớp bài, khớp quy tắc dự án).
- **Thinking tắt** cho mọi hệ mình chạy (quy tắc dự án); ghi rõ chế độ của họ không rõ.
- **Bỏ hẳn gpt-4.1-mini** khỏi các lựa chọn và bảng chi phí.

---

## 6.8. Model API tương ứng với Qwen3.6-35B-A3B

> Nguồn: https://huggingface.co/Qwen/Qwen3.6-35B-A3B , https://huggingface.co/Qwen/Qwen3.8-27B , https://www.alibabacloud.com/blog/603043 , https://www.alibabacloud.com/help/en/model-studio/deep-thinking , https://help.aliyun.com/en/model-studio/text-generation-model , https://openrouter.ai/qwen/qwen3.8-flash , https://artificialanalysis.ai/models/qwen3-6-35b-a3b . Đọc qua công cụ tóm tắt; trang Artificial Analysis cần JavaScript nên công cụ chỉ thấy N/A.

- **Cùng trọng số với bản của bài:** `qwen3.6-flash` trên Alibaba Model Studio (blog Alibaba Cloud ghi gọi qua API là `qwen3.6-flash`; nguồn gián tiếp, độ tin cậy cao). **Không có trong danh sách API của người dùng.** Bản API có ngữ cảnh 1M, bản mở 262.144 (1,01M với YaRN), nên cấu hình phục vụ có thể khác.
- **Trong danh sách của người dùng, không model nào được tài liệu ghi là cùng trọng số:**

| Model | Quan hệ với Qwen3.6-35B-A3B | Độ tin cậy |
|---|---|---|
| Qwen3.8 27B | Model mở khác (dày 27B, Apache-2.0), mạnh hơn: GPQA 89,2 so với 86,0; HLE 30,8 so với 21,4 (khác bảng, chỉ gần tương đương). Gần nhất trong danh sách | Khá cao |
| Qwen3.8 Flash | Model MoE mới hơn; tham số không công bố chính thức (nguồn phụ ghi 125B tổng, 6B hoạt động) | Trung bình |
| Qwen3.6 Plus | Bản độc quyền lớn hơn, nhiều khả năng mạnh hơn; không công bố tham số | Trung bình |
| Qwen3.5 Plus | Thế hệ cũ; quan hệ với 35B-A3B và tham số không rõ | Thấp |
| Qwen3.8 Max | Rất lớn (nguồn phụ: 2,4T tổng, 95B hoạt động), chỉ thinking | Trung bình |

- Qwen3.5-35B-A3B (mở) gần như y hệt: MMLU-Pro 85,3 so với 85,2; GPQA 84,2 so với 86,0 (thẻ model). Không tìm thấy nguồn chính thức nói `qwen3.5-flash` ứng với nó.
- **Thinking:** mọi model trong danh sách trên Model Studio là hybrid và **mặc định bật**; tắt bằng `enable_thinking=false`. Thẻ model khuyến nghị cho chế độ không thinking: temperature 0,7, top_p 0,8, top_k 20, presence_penalty 1,5 (người dùng chọn nhiệt độ 0, nên khác khuyến nghị).
- **Artificial Analysis:** không đọc được điểm đáng tin của Qwen3.6-35B-A3B ở chế độ nào (trang N/A; đoạn trích tìm kiếm mâu thuẫn: non-reasoning 24 hoặc 15, reasoning 32 hoặc 18, không rõ phiên bản chỉ số). DeepSeek V4.1 Flash 1017 ghi 32 ở chế độ Max reasoning, chưa xác nhận cùng phiên bản chỉ số. Không tìm thấy AA-LCR (ngữ cảnh dài) và IFBench cho model nào. Người dùng cần mở trang bằng trình duyệt để lấy bảng thật.
- **Sàn bán lại:** listing "qwen-3-8-27b" giá $0,00018/M token vào rẻ hơn giá chính thức ($0,50 vào, $3,00 ra theo Artificial Analysis) khoảng 2.800 lần; đơn vị giá chưa rõ; không tìm thấy nguồn về độ tin cậy (có thể là bản lượng tử hóa, cắt ngữ cảnh). Phải chạy thử mẫu nhỏ và so với endpoint chính thức trước khi dùng.
- **Hướng đề xuất:** (1) `qwen3.6-flash` nếu gọi được (chưa tra giá); (2) nếu không, Qwen3.8 27B và ghi kết quả là cận trên so với model của bài; (3) bắt buộc: một model cho mọi hệ mình chạy; (4) nếu tự chạy bản mở: Q4 khoảng 21–24 GB, xem 6.6.

---

## 6.9. Ước tính chi phí nạp hết MINTEval (Wiki + Git)

> Giá tra ngày 2026-11-30 từ https://developers.openai.com/api/docs/pricing và https://api-docs.deepseek.com/quick_start/pricing ; giá Qwen lấy từ bảng người dùng dán (Qwen3.8 Flash $0,15 vào, $0,47 ra, cache $0,016; Qwen3.6 Plus $0,50 và $3,00, cache $0,05); OpenRouter niêm yết qwen3.6-plus $0,325 và $1,95, khác bảng người dùng. Số lượng token là **giả định của mình, chưa đo**; số thực có thể gấp 1,5–2 lần.

Giá mỗi 1M token (USD):

| Model | Vào | Ra | Vào (cache) | Ghi chú |
|---|---|---|---|---|
| gpt-4o-mini | 0,15 | 0,60 | 0,075 | Batch bằng một nửa |
| DeepSeek `deepseek-flash` (V4.1-Flash-1017) | 0,15 thấp điểm / 0,30 cao điểm | 0,6 / 1,2 | 0,003 / 0,006 | Cao điểm: 01–04h và 06–10h UTC, thứ Hai đến thứ Sáu; ngoài ra là thấp điểm. Ngữ cảnh 1M. Chưa kiểm giá qua endpoint OpenCode mà dự án đang dùng |
| Qwen3.8 Flash | 0,15 | 0,47 | 0,016 | Ngữ cảnh 1M |
| Qwen3.6 Plus | 0,50 | 3,00 | 0,05 | |

Giả định: Wiki 196 phiên × 195K token và Git 200 phiên × 86K token, tổng ~55,4M token; hệ mình đọc mỗi chunk một lần để gán mốc thời gian (~55,4M vào, ~5M ra, ~31,6K lần gọi); trả lời lấy top-5 bản sửa (~26M vào, 0,16M ra); baseline đọc thẳng cắt ở 64,5K token mỗi câu (~200M vào, với cache khi cùng phiên dùng lại).

| Hạng mục | gpt-4o-mini | DeepSeek (thấp điểm) | Qwen3.8 Flash | Qwen3.6 Plus |
|---|---|---|---|---|
| Nạp | ~$11 | ~$11 | ~$11 | ~$43 |
| Trả lời top-5 | ~$4 | ~$4 | ~$4 | ~$14 |
| **Hệ của mình, cộng** | **~$15** | **~$15** (cao điểm ~$30) | **~$15** | **~$57** |
| Baseline đọc thẳng, có cache | ~$17 | ~$4 | không tính | không tính |
| Baseline đọc thẳng, không cache | ~$30 | ~$30 | không tính | không tính |

Thời gian: ~31,6K lần gọi, 10 luồng, 3–5 giây mỗi lần cho khoảng 2,6–4,4 giờ [giả định]. Chạy 10 bài Wiki (~2M token) thì dưới 1 USD.

---

## 6.10. Khi không dùng lại được model/thiết lập gốc của baseline, các bài làm thế nào

> Nguồn: các bài dưới đây, đọc qua công cụ tóm tắt; **trích dẫn chưa đối chiếu lại với HTML gốc, cần kiểm trước khi trích vào luận văn.** Chỉ đọc khoảng 100K ký tự đầu của các trang dài, phụ lục có thể còn thêm.

**Quy ước phổ biến nhất (8/8 bài đọc, ở bảng chính): chạy lại mọi baseline dưới cùng một LLM** (và retriever).
- HippoRAG 2 (https://arxiv.org/abs/2502.14802): *"The compared structure-augmented RAG methods are reproduced with the same LLM and retriever as ours for a fair comparison."*
- TG-RAG (https://arxiv.org/abs/2510.13590, §V-D): mọi hệ dùng chung Gemini-2.5-flash-lite (index) và GPT-4o-mini (trả lời).
- MemoryAgentBench (https://arxiv.org/abs/2507.05257, Bảng 3): *"In the absence of a specified model, All RAG agents and commercial memory agents use GPT-4o-mini as the backbone."* Hàng long-context dùng model khác (Claude-3.7-Sonnet, GPT-5-mini, Gemini-2.0-Flash) mà bài không nêu rõ sự lệch (nhận xét của agent đọc, không phải của bài).
- MEME (https://arxiv.org/abs/2605.12477, §4.1): *"This places every system on the same language-model footing and isolates differences in memory architecture."* Ngoại lệ được ghi rõ (App. C): Karpathy Wiki dùng quy trình trả lời riêng.
- MINTEval, DyG-RAG (§4.1.3: *"To ensure consistency across baselines and fair comparison, we adopt the following unified settings"*), Mem0 (gpt-4o-mini, nhiệt độ 0), A-Mem.

**Các cách đi kèm:**
- **Copy số gốc kèm dấu:** HippoRAG 2 (`*` = *"report from the original paper"*, đặt cạnh bản tự chạy lại với cùng LLM); TG-RAG (`†` = *"reported by [25]"*); Mem0 để dấu `-` cho số chưa chạy lại.
- **Dùng checkpoint chính thức cho thành phần đã huấn luyện, thống nhất model trả lời:** MINTEval (*"For all methods, we use the officially released checkpoints."*).
- **Đổi model nền để kiểm tra:** TG-RAG (thêm bảng với Llama-3.3-70B); MINTEval (đổi model trả lời sang Gemini: khoảng cách giữa các hệ nhỏ lại khi có truy xuất); MemoryAgentBench (nền mạnh thì không còn là nút thắt chính, trừ MIRIX).
- **Ghi thất bại tái lập và loại baseline:** Zep (*"We were unable to reproduce MemGPT's results using gpt-4o-mini due to insufficient methodological details in their published work"*).
- **Ghi hạn chế do chi phí:** MEME §6 (ablation chỉ chạy 10–40 episode), MemoryAgentBench §5 (ngân sách), A-Mem (không có thanh sai số vì chi phí API).
- **Không thấy bài nào** kiểm tra độ ổn định xếp hạng qua nhiều model bằng thống kê, hay liên hệ tác giả gốc.
- Hướng dẫn chung: "A Sober Look at Progress in Language Model Reasoning" (https://arxiv.org/abs/2504.07086) khuyến nghị bộ đánh giá chuẩn hóa, cảnh báo kết quả nhạy cảm với chi tiết cài đặt và số gốc thường tụt khi tái lập.

**Mẫu câu ghi chú** (rút từ các bài trên, đã chỉnh):
- Đồng bộ: "Để so sánh công bằng, mọi phương pháp dùng [LLM] cho [index/trả lời] và [retriever], với prompt và siêu tham số mặc định của từng baseline."
- Copy và gắn dấu: "* là số trong bài gốc (dùng [LLM gốc]); chúng tôi chạy lại với [LLM/retriever] đồng bộ."
- Không tái lập được: "Chúng tôi không tái lập được kết quả của [baseline] với [LLM] do bài gốc thiếu chi tiết phương pháp."
- Ngoại lệ: "[Hệ] dùng quy trình trả lời riêng thay vì [LLM] chung; đồng bộ hóa sẽ che mất khác biệt kiến trúc."
- Độ nhạy: "Đổi model trả lời từ [A] sang [B] làm [X] thay đổi, nhưng khoảng cách giữa các hệ [tương tự/nhỏ hơn]."
- Hạn chế: "Do ràng buộc ngân sách/API, mỗi cấu hình chạy một lần trên [tập con]."

**Áp dụng cho đồ án** (suy luận của mình): chạy lại mọi hệ so sánh bằng một LLM, số công bố của họ để cạnh có dấu `*`, thêm một model thứ hai trên mẫu nhỏ nếu còn quota, và ghi hạn chế một lần chạy.

---

## 7. Đề xuất (đã chỉnh 2026-11-30 sau mục 6.6)

1. **Dùng MEME làm bộ phụ, không phải bộ chính, cho Cơ chế 3** cạnh FactConsolidation: đủ prompt, model, judge, giấy phép; cấu hình `nofiller` nhẹ; có nhiệm vụ Deletion, Cascade, Tracking mà FactConsolidation không có. Hạn chế: dữ liệu tổng hợp.
2. **MINTEval làm bộ gần dữ liệu của mình nhất** (phải nạp đủ ~100 bản của mỗi bài, không cắt còn 2–3 bản, xem 6.6), chạy trên vài bài Wiki, chấm EM bằng luật (không cần judge). Trước khi dùng phải: đếm chính xác số câu từ file, chọn nhiệt độ, kiểm giấy phép mã.
3. Cùng LLM cho mọi hệ. Số đặt cạnh bài chỉ mang tính tham khảo vì khác model (MEME: gpt-4.1-mini; MINTEval: Qwen3.6-35B-A3B), nên khoảng cách giữa các hệ là thứ so được. Nếu muốn khớp bài thì MEME cho phép dùng `gpt-4.1-mini` làm LLM trả lời và `gpt-4o` làm judge.

---

## 8. Chọn tạm 5 bộ cho Cơ chế 3 (người dùng chốt tạm 2026-12-04)

> **Đã thay bằng mục 9 (cùng ngày): người dùng chốt chỉ dùng VersionQA-Software.** Mục 8 giữ lại làm lịch sử; thứ hạng MEME hạng 1 không còn hiệu lực vì MEME và LongMemEval là hội thoại, không khớp cơ chế làm việc trên tài liệu.

> Tổng hợp từ các note 01 đến 06; chưa tải hay chạy gì. "Chưa rõ" = note chưa kiểm được. Mục này thay thứ hạng ở mục 7: **MINTEval bị hạ xuống bộ phụ** vì yếu (nặng, điểm tối đa ~33%, mốc luôn là bản mới nhất, thiếu giấy phép mã, lệch nhiệt độ).

**Năm bộ tạm chọn, theo thứ tự:** 1. MEME (chính); 2. FactConsolidation (một con số đặt cạnh nhiều hệ); 3. LongMemEval `knowledge-update`; 4. HoH; 5. MINTEval Wiki (phụ, vài chục bài). Dự phòng: VersionQA, MemConflict (loại "tĩnh"), STALE, Conflicts, Temporal Wiki + Clark.

### 8.1. Dữ liệu, câu hỏi, thời gian, cập nhật

| Bộ | Dữ liệu và số bản | Số câu, loại câu | Thời gian | Cập nhật cũ/mới |
|---|---|---|---|---|
| **MEME** | 100 episode hội thoại tổng hợp (50 đời sống, 50 dự án phần mềm), ~5 phiên, ~4,5K token mỗi episode (`nofiller`) | 684: Exact Recall 100, Aggregation 100, Tracking 100, Deletion 100, Cascade 164, Absence 120 | `timestamp` mỗi phiên; có câu trước và sau khi đổi | Có; mỗi thực thể cập nhật tối đa 3 lần, có xóa; đổi từng fact |
| **FactConsolidation** | Danh sách fact đánh số, 8 ngữ cảnh (SH, MH × 6K/32K/64K/262K token) | 100 câu mỗi biến thể: SH (một fact bị ghi đè), MH (suy luận nhiều bước) | Không có ngày, chỉ số thứ tự | Có: fact số lớn đè fact số nhỏ |
| **LongMemEval** | Hội thoại nhiều phiên; oracle 15 MB, S ≈115K token, M 500 phiên | 500 câu, 6 loại; `knowledge-update` ~78–80, `temporal-reasoning` ~133 (chưa đếm chính xác) | `haystack_dates`, `question_date` | KU: người dùng đổi thông tin (Hawaii thành Paris) |
| **HoH** | Wikipedia, snapshot hằng tháng 06→11/2024; 111.972 dòng, 28 MB | Tập chấm 10.000 câu, chia theo lĩnh vực (Open, Sports, Finance, Movie, Music); hỏi giá trị hiện tại | `last_modified_time` mỗi tài liệu và mỗi đáp án cũ | Có; 91.856 câu có 1 đáp án cũ, tối đa 5; đổi một câu |
| **MINTEval** (Wiki) | 196 phiên, ~99 bản chụp mỗi bài, ~195K token; Git 200 phiên ~61 commit | Wiki ~1,5K câu (tròn): simple, history, ordering, counting, multi-hop | `timestamp` mỗi bản; History = lùi N bản | Có; mỗi lần là nguyên bài, mốc tham chiếu là bản mới nhất |

### 8.2. Phương pháp của bài, chỉ số, model

| Bộ | Cơ chế | Chỉ số | Model, k |
|---|---|---|---|
| **MEME** | BM25, Dense, Mem0, **Graphiti (graph)**, MD-flat, Karpathy Wiki, in-context | Accuracy từng nhiệm vụ, judge GPT-4o (đồng ý người 98,6%); Exact Recall khớp chuỗi | gpt-4.1-mini đồng bộ mọi hệ; text-embedding-3-small; temp 0. MD-flat 0,42, sáu hệ nhớ trung bình 0,24 (Cascade 0,03, Absence 0,02). k mặc định chưa ghi |
| **FactConsolidation** | Long-context, BM25, embedding RAG, **HippoRAG-v2 (graph)**, GraphRAG, RAPTOR, MemGPT, Mem0, Cognee | SubEM (luật) | GPT-4o, 4o-mini, 4.1-mini, Gemini, Claude; chunk 512. SH tốt nhất 60,0, MH tối đa ~6%. k chưa rõ |
| **LongMemEval** | Khung lập chỉ mục, truy xuất, đọc; tách phiên, mở rộng khóa bằng fact, mở rộng truy vấn theo thời gian; không graph | Accuracy (GPT-4o judge), Recall@k, NDCG@k | Stella V5 1.5B; top-5, top-10; full-context GPT-4o 0,606 (S); số Zep do bên thứ ba báo |
| **HoH** | Mock search (BM25 + giảm theo thời gian), bge, MRAG, TempRALM; không graph | Judge Perfect (+1)/Missing (0)/Harmful (−1); top-k hit rate đoạn mới (R) và cũ (O) | Qwen2.5-7B, Llama-3.1 8B/70B, GPT-4o (1.000 mẫu); judge Llama-70B; k = 5, 10, 20, 50; temp 0,3 |
| **MINTEval** | Full Context, RAG, **HippoRAG 2 (graph)**, MemAgent, AtomMem, Mem-α, SimpleMem; không hệ nào có hiệu lực thời gian | EM (luật), F1 token | Qwen3.6-35B-A3B; Qwen3-Embedding-4B; RAG top-5; Full Context cắt 65K; trung bình 27,9%, tốt nhất 33,4% |

### 8.3. Bộ nào có lợi cho graph

Không bộ nào bắt buộc graph. MEME hợp nhất (Cascade cần quan hệ phụ thuộc; tác giả kết luận hệ tương lai phải lưu phụ thuộc như thông tin hạng nhất); FactConsolidation và MINTEval có baseline graph (HippoRAG) nhưng graph không giúp (MH tối đa ~6%; MINTEval 32,3 so RAG 29,5); HoH và LongMemEval không đòi graph. VersionQA (dự phòng) là bộ duy nhất có hệ graph chuyên cho phiên bản (VersionRAG, Neo4j).

### 8.4. Việc cần làm trước khi chạy (chưa làm)

- MEME: lấy văn bản prompt đầy đủ, k mặc định, mở `budget_tracker.py` để ước chi phí một hệ.
- LongMemEval, HoH: đếm số câu thật từ file; kiểm bản `_cleaned` còn khớp số công bố không.
- FactConsolidation: tải split `Conflict_Resolution`, in mẫu thật (note chưa có), xác nhận 8 dòng ứng với 2 × 4.
- MINTEval: đếm số câu Wiki, chọn nhiệt độ, kiểm giấy phép mã; nạp đủ ~100 bản mỗi bài.

---

## 9. Chốt: dùng VersionQA-Software cho Cơ chế 3 (2026-12-04)

> Đọc toàn văn bài arXiv 2510.08109 bản v2 (27/11/2026, "Findings of EACL 2027") qua PDF đã trích chữ; tải đủ 1.237 file corpus và 2 file câu hỏi để đếm. Số do mình tự đếm ghi rõ "(mình đếm)". Link: bài https://arxiv.org/abs/2510.08109 ; dữ liệu https://huggingface.co/datasets/VersionRAG/VersionQA-Software (`corpus/`, `chunks/`, `evaluation/evaluation_set.csv`, `gold_audit/`) ; mã https://github.com/jofulab/versionrag (MIT; dataset card ghi URL khác `VersionRAG/versionrag`, chưa kiểm). Link cũ `danielhuwiler/versionrag` trả 401.

**Quyết định.** Dùng **VersionQA-Software** (869 câu, 882 phiên bản, 50 tài liệu, 18 dự án). Bỏ VersionQA-Legal: bài chỉ dùng nó để chứng minh tổng quát hóa vì tốn token; GraphRAG không chạy trên Legal; chưa thấy điểm theo nhóm; kiểm tay cho thấy 9/10 câu "implicit" mẫu đã nằm sẵn trong chú thích sửa đổi của bản trước, nên không thật sự ngầm. Hội thoại (MEME, LongMemEval, STALE, MemConflict) hạ xuống dự phòng vì cơ chế làm việc trên tài liệu.

### 9.1. Dữ liệu (mình đếm)

| | `changelog` | `docs` | Cộng |
|---|---|---|---|
| Dự án | 10 (docker_compose, docker_engine, java_jdk, mysql, numpy, pandas_whatsnew, postgresql, scipy, tensorflow, wireshark) | 8 (golang, kubernetes, nodejs, nvidia_tensorrt-llm, pandas, python, pytorch, ros2) | 18 |
| Phiên bản (file) | 569 | 313 | 882 |
| Bản chất | Mỗi file là ghi chú của **một bản phát hành riêng**, không sửa chồng nhau | Cùng một trang tài liệu qua các phiên bản | |
| Token mọi bản (cl100k) | 2,80 triệu | 2,38 triệu | 5,18 triệu (bài ghi corpus 5,29 triệu) |
| Token sau khi bỏ khối trùng trong dự án | 2,64 triệu (94% không trùng) | 0,76 triệu (32% không trùng) | 3,40 triệu |

- Phiên bản mỗi dự án: 4 đến 85 (docker_compose, docker_engine, pandas, postgresql 83–85; ros2 20). Trung bình 17,6 phiên bản mỗi thư mục tài liệu.
- Chuyển bản cùng tài liệu bị sửa thật: chỉ ở `docs`, khoảng 273 lần; `changelog` là 559 lần nối tiếp giữa các bản phát hành khác nhau.
- Phiên bản là số hiệu (2.27.3, 8.x), **không có ngày dạng trường dữ liệu**; ngày chỉ nằm trong chữ changelog. Bài cũng chỉ ra ngày phát hành không trùng thứ tự phiên bản (Python 3.8.10 và 3.9.5 ra cùng ngày) nên không ép số phiên bản thành ngày.
- Chunk có sẵn (dataset): 21.052 (≤1.024 ký tự, không chồng lấn, theo dòng). Mẫu thật: docker_compose 2.27.2 (2024-06-20) nâng golang 1.21.11, engine v26.1.4, buildx 0.15.0; 2.27.3 (2024-06-21) chỉ còn buildx 0.15.1 và buildkit 0.14.1.

### 9.2. Câu hỏi (869, mình đếm số câu nêu số phiên bản)

| Nhóm | Số câu | Nêu số phiên bản | Ví dụ thật |
|---|---|---|---|
| Content Retrieval | 150 | 0 | "What is the purpose of node overprovisioning in a Kubernetes cluster?" |
| Content Retrieval Complex | 139 | 0 | "How does the Clone function in the maps package handle nested reference types…" |
| Version-Specific Content | 143 | 121 | "…default value of dim_feedforward in torch.nn.Transformer in PyTorch version 2.5?" → 2048 |
| Version Listing & Inquiry | 145 | 13 | "What is the latest numpy version you know of?" → 2.4.0 |
| Change Retrieval (explicit) | 149 | 148 | "What bug was fixed in scipy.optimize.milp in SciPy 1.9.1?" |
| Change Retrieval (implicit) | 143 | 5 | "In which Go version was the Map.Clear method added to the sync package?" → 1.23.0 |

Câu hỏi hỏi một phiên bản cụ thể, không mặc định bản mới nhất. Hai nhóm Content (289 câu) không nêu phiên bản; bài chưa nói rõ chúng lấy bản nào. Câu do Claude Opus 4.8 sinh theo mẫu từng nhóm, kiểm lại với nguồn và chỉ mục; kiểm tay 120 đáp án vàng: 2 lỗi thứ tự phiên bản (1,7%; 3,3% riêng Software).

### 9.2b. Nhóm câu hỏi, nguồn changelog hay docs, ví dụ (ghi 2026-12-04)

> Định nghĩa lấy từ Bảng 21 của bài; số câu mình đếm từ `evaluation_set.csv`; nguồn changelog/docs **suy ra từ 10 câu mẫu mỗi nhóm** trong `gold_audit/final_labels.csv` (đường dẫn bằng chứng bắt đầu bằng `changelog/` hay `docs/`), chưa kiểm cả 869 câu. Bài chỉ nói rõ hai điều: nhóm Version Listing "lấy từ nhóm changelog", Change explicit "dựa trên một trang changelog", Change implicit "dựa trên chuỗi tối đa 6 diff liên tiếp"; bài còn ghi dự án của hai nhóm change rời nhau.

| Nhóm | Làm gì | Ví dụ thật | Số câu | % trong 869 | Nguồn |
|---|---|---|---|---|---|
| Content Retrieval | Hỏi nội dung một fact, không nêu phiên bản, từ một file tài liệu | "What is the purpose of node overprovisioning in a Kubernetes cluster?" | 150 | 17,3% | docs (10/10) |
| Content Retrieval Complex | Hỏi nhiều bước, ghép nhiều đoạn trong cùng một file | "Why must callers of Cond.Wait use a loop to check the condition…?" | 139 | 16,0% | docs (10/10) |
| Version-Specific Content | Nêu một phiên bản, đáp án đúng với phiên bản đó; 31 câu là "không có thông tin" (đáp án "No information available.") | "What is the default value of dim_feedforward in torch.nn.Transformer in PyTorch version 2.5?" → 2048 | 143 (112 có đáp án, 31 không) | 16,5% | docs (10/10) |
| Version Listing & Inquiry | Liệt kê hoặc hỏi về tập phiên bản: mới nhất 107, có tồn tại không 26, cũ nhất 10, đếm 2 (mình đếm theo từ khóa) | "What is the latest numpy version you know of?" → 2.4.0; "Does mysql version 8050 exist in the system?" → No | 145 | 16,7% | changelog (10/10) |
| Change Retrieval (explicit) | Hỏi một thay đổi có ghi rõ trong một mục changelog | "What issue with sshdump was fixed in Wireshark 4.2.3?" | 149 | 17,1% | changelog (10/10) |
| Change Retrieval (implicit) | Hỏi "bản nào thêm hoặc bỏ", đáp án không nằm ở đâu, phải so các bản liên tiếp | "In which Go version was the Map.Clear method added to the sync package?" → go1.23.0 | 143 | 16,5% | docs (10/10) |
| **Cộng** | | | **869** | 100% | |

- Theo nguồn (suy ra): docs khoảng 575 câu (66%: 150 + 139 + 143 + 143), changelog khoảng 294 câu (34%: 145 + 149).
- Hệ quả: câu cần cơ chế diff và cập nhật theo đoạn (so các phiên bản của cùng một trang) là nhóm Change implicit, cộng một phần Version-specific; câu changelog (Change explicit, Version Listing) mỗi mục đã là sự kiện viết sẵn. Content (289 câu) cần văn bản và không nêu phiên bản.
- Ví dụ pandas dễ nhầm: `pandas_whatsnew` là changelog, `docs/pandas` là tài liệu API; các câu pandas về tham số hoặc "bản nào thêm ghi chú vào pandas.merge" là docs.

### 9.3. Bài báo VersionRAG

**Phương pháp.** Chỉ mục: trích thuộc tính (tên, phiên bản, loại) từ 2.000 ký tự đầu mỗi file (hoặc đọc dòng `Version:` bằng mã, không tốn LLM); gom phiên bản cùng tài liệu vào danh mục; đồ thị Neo4j 5 loại node (Category, Document, Version, Content, Change), cạnh chứa và `NEXT` theo thứ tự phiên bản; chunk lưu Qdrant kèm payload (tài liệu, phiên bản). Change node: lấy từ changelog hoặc DeepDiff giữa hai file liên tiếp, LLM mô tả; nối `(v_j)-[CHANGED_TO]->(Change)<-[CHANGED_FROM]-(v_j+1)`. Truy vấn: LLM phân loại 5 nhãn, gộp thành 3 đường: liệt kê phiên bản (chỉ graph, không vector), thay đổi (full-text trên Change node, xếp lại bằng cosine, giữ 8), nội dung (vector top-15 dưới bộ lọc cứng theo tài liệu và phiên bản). Node cũ không bị đóng hay ghi đè; không có `end_time`, `SUPERSEDES`, hay khái niệm sai từ đầu.

**Thiết lập.** Bốn backbone gpt-5.4-nano, gpt-5.4-mini, Mistral Small 4, qwen3-32b; embedding `text-embedding-3-small`; temperature 0; judge gpt-5.4 nhị phân đúng/sai; chỉ số accuracy, Wilson 95%, bootstrap 10.000 lần, McNemar có hiệu chỉnh Holm. Judge sai 2,5% khi nhận đúng, 5,5% khi bác (306 câu người chấm); chấm lại 26.022 câu bằng NLI, thứ hạng giữ nguyên. Năm prompt (Bảng 11) công bố trong mã.

**Kết quả (Bảng 1, accuracy %; nano / mini / Mistral S4 / qwen3-32b).**

| Hệ | nano | mini | Mistral S4 | qwen3-32b |
|---|---|---|---|---|
| Naive RAG (chunk 512 token, dense) | 44,8 | 40,5 | 34,3 | 57,6 |
| GraphRAG (Neo4j, đồ thị thực thể) | 31,2 | 24,1 | 26,1 | 39,0 |
| TG-RAG | 47,1 | 52,1 | 40,7 | 34,0 |
| VersionRAG bỏ Change | 82,0 | 87,4 | 79,3 | 78,8 |
| VersionRAG | 89,4 | 94,4 | 87,2 | 84,2 |

Theo nhóm (Bảng 2, mini, VersionRAG → bỏ Change): Content 95→95, Version listing 99→99, Change explicit 97→83, Change implicit 86→59 (trung bình −13,6 và −28,3 điểm khi bỏ Change). **Naive RAG, GraphRAG, TG-RAG chỉ có điểm tổng**, không có điểm theo nhóm; Bảng 3 là độ chính xác bộ định tuyến (Change explicit chỉ 70,5–77,9% vì nhầm với version-specific, còn lại ≥96,5%).

**Điểm quan trọng nhất: khoảng cách đến từ lọc theo phiên bản, không phải từ graph** (§6.3). Baseline Metadata-Filter (không graph, tắt cơ sở dữ liệu đồ thị, chỉ lọc payload) đạt 85,5% với mini, bản bỏ Change cùng chỉ mục đạt 86,1% (p = 0,48, không có ý nghĩa; chỉ chạy trên mini). Lớp Change cộng thêm +5,4 đến +7,9 điểm tổng, +14 (explicit) và +27 (implicit) vì tính sẵn ranh giới "thêm ở bản nào" lúc lập chỉ mục; 151 câu implicit được sửa, 23 bị hỏng thêm (6,6 lần). Bài **không** thử lưu Change ngoài graph.

**GraphRAG và TG-RAG chạy quy trình chuẩn, không chỉnh cho dữ liệu phiên bản.** GraphRAG trích bộ ba từng chunk, lân cận một thực thể trộn mọi phiên bản. TG-RAG dựng đồ thị theo ngày; bộ chuẩn hóa từ chối số phiên bản (732 nút ngày, 5 nút phiên bản); tác giả cố ý không ép ngày giả và nói TG-RAG không phải cận trên của một TG-RAG đã sửa. Vì vậy so với TG-RAG trên bộ này chỉ để tham khảo.

**Ablation khác.** Thưa dần phiên bản (107 câu implicit, mini): giữ 100/66/26% phiên bản thì nghiêm ngặt 82,2/61,7/19,6, theo khoảng 82,2/80,4/85,0. Trích thuộc tính bằng quy tắc hay bằng LLM: 87,57% so với 86,88%, tương đương trong ±3 điểm. Chưa có: bỏ `NEXT`, bỏ phân loại câu hỏi.

**Chi phí lập chỉ mục (Bảng 10, token LLM, không tính embedding).**

| | VersionRAG | GraphRAG | TG-RAG |
|---|---|---|---|
| Tổng, 4 backbone | 4,62–5,04 triệu | 119–154 triệu | 43,0–55,5 triệu |
| Mỗi phiên bản | 5,2–5,7K | 135–175K | 49–63K |
| Gấp mấy lần corpus 5,29 triệu | 0,87–0,95 | 22–29 | 8–10 |

Gồm cả token vào và ra (token ra của VersionRAG 0,70–1,03 triệu). VersionRAG gọi LLM 2.195–2.199 lần (882 thuộc tính + 1.316 cặp phiên bản liên tiếp) và **không đọc hết từng phiên bản**: chỉ 2.000 ký tự đầu mỗi file và các mục changelog hoặc diff. Hệ không dựng đồ thị thực thể nên không làm multi-hop theo thực thể (bài tự nêu). Bài báo cáo token, không báo tiền. Embedding đọc cả corpus một lần ở cả ba hệ.

**Vector.** Naive RAG, Metadata-Filter, VersionRAG (đường nội dung và đường thay đổi sau bước full-text), GraphRAG (`HybridCypherRetriever`) đều dùng vector; VersionRAG liệt kê phiên bản chỉ dùng graph. TG-RAG chưa xác nhận.

### 9.4. Ánh xạ sang Cơ chế 3 của đồ án

| | VersionRAG | M3 của đồ án (thiết kế) |
|---|---|---|
| Đơn vị phiên bản | Cả tài liệu | Từng đoạn/mục theo cấu trúc |
| Nội dung không đổi | Vẫn nhúng và lưu lại ở mọi phiên bản | So hash, trùng thì không tạo mới |
| Quan hệ cập nhật | Change node mô tả diff giữa hai bản, không gắn với chunk nào | Cạnh `SUPERSEDES`/`CORRECTS` nhắm đúng đoạn bị thay |
| Hiệu lực | Nhãn phiên bản, không có khoảng | `start_time`/`end_time`; ở bộ này thay bằng khoảng thứ tự phiên bản |
| Sai từ đầu so với đổi theo thời gian | Không phân biệt | Evolution đóng `end_time`, Falsehood dùng `invalidated_at` (bộ này không đo) |

**Hướng tích hợp đã bàn (chưa chạy gì).** Diff bằng mã trước; đoạn không đổi bỏ qua; đoạn khác thì đưa node cũ trong vùng đổi cùng nội dung mới cho LLM quyết định không đổi/sửa/mới/bỏ; có sửa thì tách nhánh từ node đó, ghi khoảng phiên bản. LLM chỉ gọi cho đoạn đổi, bản đầu trích một lần. Hash chỉ là đường nhanh, nên không "dễ vỡ" khi chèn mục. Hạn chế: (1) chọn node cũ nào đưa cho LLM (dùng diff thu hẹp vùng hoặc top-k theo embedding); (2) `changelog` không có chuỗi để nối, mỗi mục tự là sự kiện; chỉ `docs` đo đúng cơ chế đóng/thay; (3) `chunk_id = doc_id#chỉ số section` trong `src/tam/ingestion/chunking.py` dịch khi chèn mục nên không dùng ghép giữa các bản; (4) nếu trích event (đối tượng, thuộc tính, giá trị) kiểu M2 thì mất chi tiết cho 289 câu Content, nên giữ văn bản đoạn làm đơn vị tìm vector và event chỉ dùng cho câu phiên bản và thay đổi; (5) độ phủ bước trích event ở văn xuôi kỹ thuật chưa biết.

**Đơn vị: khối hay section (mình đếm, cl100k).**

| | Trung bình | Trung vị | p10 / p90 | <20 token | <50 token | >1.000 token |
|---|---|---|---|---|---|---|
| changelog, khối (dòng trống) | 109 | 37 | 6 / 175 | 32% | 59% | 2% |
| changelog, section (tiêu đề markdown) | 500 | 129 | 20 / 1.017 | 8% | 28% | 10% |
| docs, khối | 47 | 29 | 7 / 95 | 35% | 71% | 0% |
| docs, section | 360 | 168 | 39 / 691 | 5% | 13% | 6% |

Chunk dataset (≤1.024 ký tự) khoảng 250 token. Kết luận: khối quá nhỏ (một nửa dưới 50 token), nên **không trích hay gọi LLM theo khối**; dùng section làm đơn vị, ghép các khối ngắn vào section chứa chúng, và chia các section trên khoảng 1.000 token (6–10%) theo khối. Section trung vị 129–168 token, cùng bậc với chunk 250 token của VersionRAG.

**Section chính là chunk của M3 cũ.** `chunk_document()` trong `src/tam/ingestion/chunking.py` đã coi mỗi section là một chunk (có tiêu đề tài liệu và mục ở đầu, `content_hash` trên văn bản đó), nên không cần đơn vị mới. Chỉ thêm hai việc: (1) chia section trên khoảng 1.000 token (6–10%) theo khối; (2) gộp section dưới khoảng 50 token (changelog 28%, docs 13%) vào mục cha. `chunk_id = doc_id#chỉ số section` dịch khi chèn mục nên không dùng để ghép giữa các bản; ghép bằng hash và quyết định của LLM.

### 9.5. Ablation đề xuất cho đồ án

Naive RAG; Naive + lọc theo phiên bản (tương đương Metadata-Filter); + đơn vị đoạn có chuỗi cập nhật theo diff; + mô tả thay đổi; + graph. Báo hai nửa `docs` và `changelog` riêng, và điểm theo 6 nhóm cho cả baseline (bài chỉ có điểm tổng cho baseline nên phải tự chạy).

### 9.6. Còn mở

- Hai nhóm Content không nêu phiên bản: chưa rõ bản nào được coi là đúng.
- Mã có hai URL khác nhau; k của Naive RAG chưa tìm thấy; TG-RAG có dùng vector không chưa xác nhận.
- Chưa đo mức thay đổi trung bình giữa hai phiên bản liên tiếp trên toàn bộ `docs` (mới đo hai ví dụ ở Legal), chưa ước chi phí chạy M3 trên 882 phiên bản.
- File đã tải: `/tmp/claude-1000/s/277011320987/scratchpad/vqa/` (có thể bị xóa khi khởi động lại).

### 9.7. So Software với Legal: chọn bộ nào

| Tiêu chí | Software | Legal |
|---|---|---|
| Câu hỏi | 869, 6 nhóm | 547, 6 nhóm (93/86/97/95/91/85) |
| Baseline trong bài | Naive RAG, GraphRAG, TG-RAG, Metadata-Filter, VersionRAG, bản bỏ Change | Naive RAG, TG-RAG, VersionRAG, bản bỏ Change (không GraphRAG) |
| Điểm theo nhóm | Bảng 2 (chỉ VersionRAG), Bảng 3, Bảng 9, Bảng 16 | Chỉ điểm tổng (Bảng 5) |
| Ablation, kiểm judge, chi phí lập chỉ mục | Đầy đủ (thưa phiên bản, trích thuộc tính, NLI, 306 câu người chấm, Bảng 10) | Gần như không có |
| Độ sạch của "implicit" | Đáp án nằm giữa hai bản | 9/10 câu mẫu đã có trong chú thích sửa đổi của bản trước, nên không thật sự ngầm |
| Thời gian | Chỉ số hiệu phiên bản | Có ngày hiệu lực (`version_raw`, 2002–2026), hợp khoảng hiệu lực và lọc `T_req` |
| Kiểu sửa | `docs` sửa ít; `changelog` là bản phát hành riêng | Sửa tại chỗ trong văn bản dày, giống nhau; phiên bản là nguyên một Part |
| Quy mô | 882 phiên bản, 5,2 triệu token | 355 phiên bản, 4,9 triệu token, 259 lần chuyển bản |

**Đề xuất (chưa chốt):** Software là bộ chính vì đầy đủ metrics, baseline và ablation để so; số của Legal ít chi tiết và một phần câu hỏi không đo đúng thay đổi ngầm. Legal chỉ đáng thêm nếu muốn chứng minh phần khoảng hiệu lực theo thời gian, thứ mà Software không đo được; khi đó chỉ chạy một phần (một đạo luật) và so với Naive RAG, TG-RAG, VersionRAG của bài, không so từng nhóm.
