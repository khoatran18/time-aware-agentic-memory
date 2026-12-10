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

### 9.4b. Đọc mã VersionRAG và so với M3 mới (ghi 2026-12-05)

**Nguồn.** Bài v2 (869 câu, Qdrant, backbone gpt-5.4) và mã `jofulab/versionrag` (MIT; tên cũ `danielhuwiler/versionrag`; đọc `indexing/{content_indexer,change_extractor,diff_filter,graph_builder}.py`, `retrieval/{router,query_parser}.py`, `models/{enums,schemas}.py`). Note `03_VersionRAG_VersionQA.md` còn theo bản v1 (100 câu, Milvus), đã cũ.

**Mô hình VersionRAG (đã kiểm trong mã).**

```
Category (nhóm theo chủ đề)
 └─ Document (ví dụ "node assert")
      ├─ Version 1.0 ──NEXT──▶ Version 2.0 ──NEXT──▶ Version 3.0
      │     │                       │                      │
      │     └─ Content: chunk 0..n  └─ Content: chunk 0..m └─ Content: chunk 0..k
      │        (tất cả chunk của file 1.0)  (cả file 2.0, nhúng lại)   (cả file 3.0, nhúng lại)
      │
      └─ Change (nối CHANGED_FROM → Version 1.0, CHANGED_TO → Version 2.0)
         ├─ Change "assert.foo added"       (description do LLM viết, từ diff)
         └─ Change "assert.bar removed"     (không có trường loại thao tác)
         Change (nối 2.0 → 3.0) ...
```

- **Không có node `Content` trong Neo4j.** `graph_builder.py` chỉ tạo Category, Document, Version, Change (cạnh `HAS_DOC`, `HAS_VERSION`, `NEXT`, `CHANGED_TO`, `CHANGED_FROM`). "Content" chỉ là chunk trong Qdrant với payload `version`, `document`, `category`, `chunk_index`, `file_path`, `doc_type`; id chunk = `uuid5(tài liệu_phiên bản_chỉ số)`.
- **Không dedup chunk.** `content_indexer.py` cắt, nhúng và upsert toàn bộ file của mỗi phiên bản (chunker theo dòng, ≤1.024 ký tự, tách ở heading, không tách trong khối code). Có hash `md5` cả file (`change_extractor.py:216`) nhưng chỉ để bỏ qua cặp file giống hệt.
- **`Change` chỉ có `name`, `description`, `change_type` ∈ {explicit, implicit}, `source`.** `change_type` là *nguồn* (changelog hay diff file), không phải loại thao tác. Thêm, sửa, xóa chỉ nằm trong chữ của prompt (INCLUDE: new sections, removed sections, modified values...) và LLM gộp vào một câu `description`. Mỗi `Change` là thay đổi so với phiên bản **liền trước**, chỉ có giữa cặp liên tiếp, và không trỏ vào chunk nào.
- **Ingest.** Changelog: LLM đọc ghi chú của `v_to`, mỗi mục là một `Change` (explicit). Docs: DeepDiff cấp dòng giữa hai file → `filter_diff_noise` (bỏ dòng trắng, bỏ sửa chỉ khác số/dấu câu khi cả hai vế ≥ 25 ký tự) → `chunk_diff` theo entry → LLM song song → `Change` (implicit). Lỗi LLM đi thẳng vào graph, không kiểm; lỗi cặp chỉ ghi log.
- **Truy vấn.** `query_parser.py` đưa **danh mục tài liệu lấy từ Neo4j vào prompt** (tên tài liệu phải khớp chính xác) rồi phân loại 5 nhãn theo luật first-match: version_listing → change_retrieval_implicit ("khi nào X được thêm/gỡ", phiên bản là đáp án) → change_retrieval_explicit → content_version_specific → content_retrieval. `router.py`: version_listing → graph; change_* → graph, nếu rỗng thì **lùi về vector**; hai nhãn content → vector (có lọc `version` cho version_specific).

**Mô hình M3 mới (đề xuất, chưa chốt tên tầng trên cùng).**

```
Lineage (hoặc Document; ví dụ "pytorch transformer")
 ├─ Node gốc a  (introduced_in = 1.0, text)         ← thêm: thông tin lần đầu xuất hiện
 │     └─ Node sửa a' (version = 2.4, text mới)     ← sửa: node con, nối từ node trước của chuỗi
 │            └─ Node xóa (version = 3.1, không text) ← xóa: node con, không text
 ├─ Node gốc b  (introduced_in = 1.0)                ← không đổi
 └─ Node gốc c  (introduced_in = 2.0)                ← thông tin xuất hiện lần đầu ở 2.0
Version (có NEXT) chỉ là thứ tự; nội dung phiên bản V = với mỗi node gốc có introduced_in ≤ V,
đi theo chuỗi lấy node cuối có version ≤ V; nếu là node xóa thì thông tin không có ở V.
```

- Ingest chỉ so với phiên bản liền trước (một diff mỗi cặp); kết quả lưu thành chuỗi nên so hai phiên bản bất kỳ vẫn được (lấy node hiệu lực tại X và tại Y).
- Thêm = node gốc mới; sửa = node con có text mới; xóa = node con không text (đã chốt; không xóa hẳn vì có câu hỏi hỏi đến). Giữ "sửa" riêng thay vì "xóa cộng thêm" để còn cạnh nối đổi từ cái gì thành cái gì.
- LLM nhận node cũ trong vùng đổi cùng text mới và trả thao tác giữ/sửa/thêm/xóa; mã kiểm (node được nhắc phải tồn tại và đang hiệu lực, mọi node cũ trong vùng đổi có đúng một thao tác).
- Chưa chốt: node thông tin là cả chunk/mục (chỉ mã, làm bản ablation code-only) hay mẩu nhỏ do LLM trích; tên tầng trên cùng (Document hay Lineage).

**Khác nhau thật còn lại (sau khi loại những điểm trùng):** (1) graph của họ lưu *thay đổi* (Change do LLM viết từ diff, không gắn chunk) còn của mình lưu *chuỗi trạng thái của từng thông tin*, thao tác có loại rõ (thêm/sửa/xóa) và gắn đúng node; (2) mình đưa node cũ cùng text mới cho LLM, họ đưa diff; (3) mã kiểm kết quả LLM; (4) họ nhúng lại mọi chunk của mọi phiên bản (không dedup), mình tạo node mới chỉ khi đổi. Trùng: chuỗi phiên bản có thứ tự, một trục (phiên bản), lọc theo phiên bản, diff cặp liên tiếp, chỉ gọi LLM cho phần đổi. Chi phí LLM của họ 4,6 đến 5 triệu token (≈ corpus), M3 mới gửi thêm node cũ nên chưa chắc rẻ hơn (chưa ước lượng). Xem 9.4 để so với khung M3.

**Ví dụ thao tác trên dữ liệu thật** (`dataset/external/versionqa/software/corpus/docs`):

| Loại | Ví dụ | Nguồn |
|---|---|---|
| **Thêm** | PyTorch `Transformer` 2.2 → 2.3: thêm đoạn `Note` nói mặt nạ boolean `[src/tgt/memory]_mask` có `True` là vị trí *không* được attend, ngược với `attn_mask` của `scaled_dot_product_attention` | `pytorch/transformer/transformer_22.md` → `_23.md` |
| **Sửa** | cùng cặp: chữ ký `generate_square_subsequent_mask(sz, device=device(type='cpu'), dtype=torch.float32)` thành `(sz, device=None, dtype=None)` (đổi mặc định) | như trên |
| **Sửa** (chỉ tách đoạn, nghĩa giữ nguyên) | 2.1 → 2.2: mô tả `Transformer` tách thành hai đoạn, không đổi nội dung | `transformer_21.md` → `_22.md` |
| **Xóa** | pandas `DataFrame` 2.2 → 3.0: các dòng `applymap`, `backfill`, `to_gbq` (đã ghi "(DEPRECATED)") biến mất khỏi bảng phương thức; 1.5 → 2.0: `iteritems`, `lookup`, `tshift` | `pandas/dataframe/dataframe_22.md` → `_30.md`, `_15.md` → `_20.md` |
| **Nhiễu, không phải thay đổi** | `Transformer` 2.4 → 2.5: hàng chục dòng tham số chỉ đổi liên kết `(in Python v3.12)` thành `v3.13`; dòng `Source:` và `Version:` đầu file | `transformer_24.md` → `_25.md` |

Dòng nhiễu kiểu này làm hash cả file luôn khác nhau; bộ lọc nhiễu của họ (khác nhau chỉ ở số, dài ≥ 25 ký tự) bắt được, còn mình phải có bước tương đương trước khi đưa vào LLM.

### 9.4c. Thiết kế ingest M3 mới trên VersionQA-Software (chốt qua trao đổi 2026-12-05)

**Dữ liệu** (đếm bằng `cl100k_base`): 882 file = 313 docs (40 document, 2,40 triệu token) + 569 changelog (10 bộ, 2,82 triệu token), tổng 5,22 triệu token; 16 category; 869 câu hỏi (Content Retrieval 150, Change Retrieval explicit 149, Version Listing 145, Version-Specific Content 143, Change Retrieval implicit 143, Content Retrieval Complex 139). Docs có 273 cặp phiên bản liên tiếp. Đo bằng `scripts/versionqa_extra_m3/sections.py` (khóa tiêu đề bỏ liên kết markdown và dấu ¶ vì URL trong tiêu đề mang số phiên bản và số dòng; bỏ chrome của trang bằng mẫu cố định; so hash trên bản bỏ đích liên kết và gộp khoảng trắng; không khớp y hệt thì luôn cho LLM, kể cả khi chỉ khác chữ số: quy tắc "xương chữ" của VersionRAG (bỏ chữ số, khoảng trắng, dấu câu rồi so) đã viết sẵn trong `sections.py` nhưng tắt (`USE_BACKBONE = False`) vì nuốt thay đổi chỉ có số như "30 seconds" thành "60 seconds"; bật thì chỉ bỏ thêm 90 section (1,6%); ghép thêm theo khóa mờ khi tiêu đề chỉ khác dấu ngoặc, dấu phẩy, gạch dưới, rồi theo tên hàm trước dấu `(` khi số section cùng tên bằng nhau ở hai phía, ghép theo thứ tự). Kết quả trên 5.481 section ở các phiên bản sau: 3.434 giống hệt (63%), 1.565 đã ghép nhưng nội dung đổi (29%), 482 tiêu đề mới (9%), 258 tiêu đề chỉ có ở bản trước; 88 cặp không có gì để hỏi LLM nên docs cần 185 lần gọi (không phải 273); văn bản đưa vào LLM tổng 2,31 triệu token (trung vị 1.656 mỗi cặp, p90 khoảng 25.000, tối đa 102.647, nên cặp lớn phải chia lô). Số đo đầu (45% giống, 33% mới) dùng tiêu đề thô nên sai; số "19 đơn vị vượt 1.000 token" từng ghi ở đây là sai (đó là mảnh sau khi cắt). Kích thước node là cả section, trên 6.055 section của mọi phiên bản: trung vị 191 token, 392 section (6,5%) vượt 1.000 token, 45 vượt 5.000, lớn nhất 11.502 token.

**Graph (một graph cho cả docs và changelog, phân biệt bằng `doc_type`).** Tên dùng `category`, `document`, `section` (không dùng `domain`/`track` vì mang nghĩa riêng ở bộ wiki; đối chiếu: `category` ứng `Category`, `document` ứng `Document` của VersionRAG).

```
(Category) golang
  └ (Document) golang_errors   doc_type=documentation   versions=[1.18 … 1.24]   (sổ phiên bản, sắp theo sort_key)
       └ [Section] name=<đường dẫn tiêu đề> op=add     version=1.18  text=<cả section>
              │ SUPERSEDED_BY
              ▼
          [Section] …                      op=modify  version=1.20  text=<cả section mới>  note=…
              │ SUPERSEDED_BY
              ▼
          [Section] …                      op=remove  version=1.22  (không text) note=…
(Category) docker
  └ (Document) docker_compose  doc_type=changelog       versions=[2.12.2 …]
       └ [Change] version=2.13.0 from_version=2.12.2 op=add|modify|remove text=<đoạn trích nguyên văn> note=…   (node độc lập, không nối SUPERSEDED_BY)
```

- Cả hai loại dùng chung trường `op` ∈ {add, modify, remove} (không có `other`); `doc_type` cho biết nghĩa: ở docs là vòng đời của node section trong chuỗi `SUPERSEDED_BY`; ở changelog là điều bản phát hành đã làm (add = tính năng/hỗ trợ mới, modify = đổi hành vi, sửa lỗi, cải thiện, remove = gỡ bỏ, ngừng hỗ trợ), mỗi node là một mục thay đổi độc lập. Đo trên 5.638 tiêu đề changelog: khoảng 60% không phải tên loại thay đổi (tiêu đề phiên bản, `Contributors`, `Getting help`, `Sorry, something went wrong`, tên chủ đề như `Networking`, `Indexing`, `Security`, `Compilation notes`), nên không gán `op` theo tiêu đề; LLM phân loại từng mục theo nội dung và bỏ mục không phải thay đổi (không phát ra node).
- Hướng cạnh cũ→mới (`SUPERSEDED_BY`): node còn hiệu lực là node không có cạnh đi ra. Còn hiệu lực ở phiên bản v = `seq ≤ seq(v)` và chưa có node kế với `seq ≤ seq(v)`. Hướng cạnh chờ người dùng xác nhận cuối.
- `text` luôn do mã cắt nguyên văn từ file; LLM không viết lại text. `note` do LLM viết (một câu), chỉ cho `modify` và `remove`.
- `explicit`/`implicit` của VersionRAG không thêm trường riêng: explicit = node từ changelog, implicit = node `modify`/`remove` (và `add` sau phiên bản đầu) từ docs. `add` ở phiên bản đầu của một document nghĩa là "có từ bản này", không phải "được thêm ở bản này", nên câu hỏi kiểu "tính năng X thêm ở phiên bản nào" phải loại các node đầu chuỗi.
- Độ dài `text`: node docs là cả section, không giới hạn token (xem mục "Chia section" bên dưới); node changelog là một mục thay đổi, ngắn hơn một section (section changelog trung vị 129 token, 10% vượt 1.000 token nhưng node là mục).
- Qdrant: nhúng `text` của node có text (+ `note` cho `remove`), payload `category`, `document`, `name`, `node_id`, `chunk_index`, `op`, `version`, `seq`, `doc_type`; mỗi chunk trỏ về node bằng `node_id`. Node cũ bị thay thế vẫn giữ để trả lời câu hỏi theo phiên bản.

**Chia section (sửa 2026-12-05, thay quy tắc chia node theo trần 1.000 token).** Node là cả section theo tiêu đề; id = đường dẫn tiêu đề (bỏ URL và ¶, trùng thì thêm `#2`) và không đổi giữa các phiên bản, nên ghép cặp ổn định. Cắt theo kích thước chỉ dùng khi nhúng vector: text quá 1.000 token được cắt thành chunk ở ranh giới khối (đoạn văn, khối code, danh sách, không cắt giữa khối code hay giữa danh sách; khối đơn lẻ vẫn vượt trần thì cắt đều theo dòng và đứng riêng; khối nguyên vẹn gộp tham lam theo thứ tự), mỗi chunk mang `node_id`. Lý do bỏ cách cũ (node = mảnh): section dài bị chia thì mảnh dịch chỗ giữa hai phiên bản (ví dụ `python_exceptions` 3.9 → 3.10, section `Concrete exceptions` 14.520 token) nên LLM nhận cặp mảnh không tương ứng và note gán nhầm; và một section 900 token tăng lên 1.200 token sẽ đổi id từ `key` sang `key|p1`, `key|p2`.
- **Điểm mạnh:** mỗi section so với đúng node đang hiệu lực của nó trong quá khứ (chuỗi lịch sử), không so với cả file.
- **Điểm yếu (ghi nhận):** để giữ chuỗi thì id section không được đổi, nên một section có thể dài tùy ý (6,5% section vượt 1.000 token, 45 vượt 5.000, lớn nhất 11.502): LLM nhận cả hai bên của section đó, và một thay đổi nhỏ trong section dài vẫn tạo một node `modify` chứa cả section mới.
- Gom nhiều section nhỏ vào cùng một lần gọi LLM được; phạm vi node và chuỗi vẫn theo từng section.

**Pipeline và các điểm gọi LLM:**

| # | Bước | Làm bằng |
|---|---|---|
| 1 | Trích `category`, `document`, `version`, `doc_type` (prompt và hàm chuẩn hóa chép từ VersionRAG) | LLM (882 lần) rồi mã ghi đè |
| 2 | Gom theo (category, document), sắp phiên bản theo `sort_key`, ghi sổ vào node Document (`build_registry.py`) | Mã |
| 3 | Bỏ `Source:`/`Version:`, chia section, bỏ chrome của trang (banner phiên bản, `Last modified`, `Feedback`, `Edit on GitHub`, bản quyền) | Mã |
| 4 | Docs, phiên bản đầu của document: mọi section thành `add` | Mã, không LLM |
| 5 | Docs, phiên bản sau: ghép cặp bằng id, rồi khóa mờ; bỏ qua nếu hash giống (sau bỏ đích liên kết, chrome của trang, khoảng trắng); phần đổi hoặc mới đưa LLM cùng node cũ còn hiệu lực của phiên bản liền trước; LLM trả keep/modify/remove/add kèm `note`; mã kiểm, vi phạm thì thử lại một lần; `keep` không tạo node (node giữ text cũ) | LLM, theo lô: mỗi cặp phiên bản có thay đổi (184 cặp) chia lô tối đa 8 section, tổng token section mới ≤ 1.000 mỗi lô, section dài hơn đi một mình; cặp có section mới > 1.000 token chỉ gửi diff (cũ → mới, 3 dòng ngữ cảnh) thay cho hai bản đầy đủ; section chỉ-cũ vào lô chỉ-mới gần nhất theo vị trí trong file |
| 6 | Changelog: mỗi file độc lập (không có "lần đầu" riêng); LLM đọc trực tiếp ra danh sách thay đổi kèm `op`, `note` và đoạn trích nguyên văn (mã kiểm đoạn trích là chuỗi con của file, sai thì loại), bỏ mục nhiễu | LLM, tối thiểu 569 lần |
| 7 | Nhúng, ghi Qdrant | Embedding |

Như vậy chỉ có hai prompt ingest mới (docs cập nhật, changelog) cộng prompt metadata đã có. Mã quyết định phần ghép cặp và kiểm; LLM chỉ quyết định quan hệ giữa node cũ và section mới. Truy vấn có thêm prompt hiểu câu hỏi (chọn category, document, version từ danh mục trong graph), trả lời, và judge. Không làm ablation (người dùng chốt).

**Bước 1 đã chạy** (profile `surplus_gpt_5_4_mini`, `reasoning_effort: none`, 10 luồng; `scripts/versionqa_extra_m3/extract_metadata.py`, prompt `src/tam/llm/prompts/metadata_extract_extra_m3.md`; cache `data/llm_cache/surplus_gpt54mini_metadata_extract_m3/`). 832 lệnh gọi mới, 0 lỗi, 0 retry, 1.566.666 token vào, 30.301 token ra, 108 giây, p50 1,31 giây, p99 2,34 giây:

| | Chỉ LLM | Sau mã |
|---|---|---|
| document | 875/882 | 882/882 |
| version | 878/882 | 882/882 |
| category | 882/882 | 882/882 |
| doc_type | 882/882 | 882/882 |

Lưu ý khi trình bày: tên document ghi đè bằng `derive_title_from_path` (hai thư mục sau `docs/` nối bằng `_`, hoặc tên bộ changelog bỏ `_releases`), và đáp án chấm title/category cũng suy từ thư mục, nên 882/882 của document và category sau mã đúng theo cấu tạo, không phải bằng chứng chất lượng. Số có ý nghĩa là chỉ LLM (875/882, 882/882); version đối chiếu với `Version:` trong file hoặc hậu tố tên file nên là phép đo độc lập. Prompt của VersionRAG có sẵn bảng đường dẫn → tên cho đúng corpus này, nên bước này không nói lên khả năng tổng quát hóa. Thứ tự phiên bản theo khóa VersionRAG khớp hoàn toàn với `corpus_meta.py`; sổ gom được: 16 category, 50 document, 882 phiên bản, không trùng.

**Thử hai prompt ingest trên 20 mẫu mỗi loại (2026-12-05, `scripts/versionqa_extra_m3/trial_ingest.py`, gpt-5.4-mini, thinking tắt, 10 luồng; kết quả `local/versionqa/trial_{docs,changelog}.jsonl`; đọc tay, không có đáp án chuẩn).** Prompt `update_extra_m3` (v0 và v1 ở `archive/`, bản đang dùng là v2) và `changelog_extra_m3` (v0 ở `archive/`). Mẫu docs: một cặp liên tiếp cho mỗi trong 20 document, loại cặp trên 15.000 token (bản thử chưa chia lô, nên mẫu thiên về cặp nhỏ); mẫu changelog: 2 file cho mỗi bộ, loại file trên 15.000 token.
- Docs, ba vòng. v0 (62 modify, 24 add, 25 keep, 5 remove; 2/20 mẫu vi phạm ràng buộc): khoảng 11/67 quyết định modify/remove là chrome của trang (cảnh báo hỗ trợ ROS 2, liên kết nguồn và năm bản quyền ở pytorch, `Feedback`/"You are viewing…" ở kubernetes). v1 (thêm luật chrome và luật "reformat thì keep" vào prompt): 59 modify, 23 add, 31 keep, 4 remove, khoảng 8/63 nhiễu, prompt chưa đủ. v2 (thêm bộ lọc bằng mã cho chrome, ghép theo khóa mờ, node là cả section, thử lại một lần khi vi phạm, hai câu cấm "boilerplate"/"placeholder" cho nội dung thật, và tắt quy tắc "xương chữ" theo yêu cầu): 20/20 gọi được, 0 lỗi; 49 modify, 26 add, 25 keep, 3 remove; 1/20 mẫu (`nodejs_crypto`, 14 section chỉ-cũ và 34 chỉ-mới) vẫn gán trùng id sau thử lại nên mã sửa (bỏ id trùng hoặc lạ, id thiếu thành remove/add với note `unresolved`); còn khoảng 3 trong 52 quyết định modify/remove là nhiễu (ví dụ `golang_hash` "links in the prose updated", `pandas_merge` "source link now points to v2.1.4"). Giữa chừng có 4/20 mẫu phải thử lại (id lạ, note "placeholder"), đến v2 là 0. Đọc tay: keep cho đổi URL, ngoặc trong tiêu đề, anchor là đúng; add cho hàm mới (`Join`, `ECDH`…) đúng; note cụ thể.
- Docs chia lô (tối đa 8 section, 2026-12-05): nhóm lớn chưa ghép (ví dụ `nodejs_crypto`: 11 cặp + 4 chỉ-cũ + 24 chỉ-mới = 39 mục, bản chưa chia lô LLM gán trùng id O12–O15 dù đã thử lại, vì tiêu đề đổi cách ghi tham số) giờ thành 5 lô; 20 document thành 30 lô, 0 lỗi, 0 mẫu vi phạm, 2/30 lô phải thử lại, 0 lần phải sửa bằng mã; 54 modify, 24 add, 22 keep, 1 remove. Lần chia lô đầu tách hai section `createDiffieHellman` cũ sang lô khác với hai section mới tương ứng nên ra remove + add thay vì modify; sửa bằng ghép theo tên hàm trước dấu `(` (số section cùng tên bằng nhau thì ghép theo thứ tự) và chạy lại thì ra modify. Còn nhiễu: `golang_hash` ("links in the prose updated"), `pandas_merge` (liên kết nguồn), `nodejs_tls` ("reformatted"), `pytorch_transformer` (liên kết nguồn), `nodejs_stream` (remove "boilerplate" cho section `Event: 'close'` trùng tiêu đề), tức khoảng 5/55 quyết định modify/remove.
- Changelog (prompt không đổi giữa hai lần chạy cuối, trúng cache): 80.188 token vào, 15.650 ra, 10 giây, 0 lỗi. v0 có luật bỏ danh sách PR và gộp nhiều gạch đầu dòng vào một mục (25 khoảng dòng sai, numpy 2.0.1 và scipy 1.15.2 gần như rỗng); v1 cho mỗi gạch đầu dòng một mục và nhận PR/issue có mô tả (6 khoảng dòng sai trên 469 mục, scipy 1.15.2 từ 1 lên 39 mục). Text nguyên văn nhờ cắt theo khoảng dòng; `modify` 424, `add` 38, `remove` 7. Số "gạch đầu dòng được phủ" trong log không phải recall vì gồm cả danh sách người đóng góp (numpy 2.0.1 chỉ còn 1 mục thật). Chưa đo recall bằng đáp án; đọc tay thì các mục có mô tả trung thực và `op` hợp lý.
- Ước cho toàn bộ (thô, theo tỉ lệ mẫu): docs khoảng 2,3 triệu token vào (cộng prompt hệ thống ở mỗi lần gọi); changelog khoảng 3,2 triệu token vào và 0,6 triệu token ra.

- Gửi diff và chia lô 1.000 token (2026-12-05, prompt v3): cùng 20 cặp, 30 → 48 lần gọi, token vào 87.680 → 48.360 (chưa tính prompt hệ thống); 49 modify, 24 add, 27 keep, 1 remove; 5 lô phải thử lại (đều nhỏ, 1–4 quyết định, nên lỗi không do lô quá lớn), 1 lô phải sửa bằng mã. Con số lô 20.000 token trước đó là mình tự đặt, không có căn cứ; luật hiện tại là "≤ 8 section, tổng ≤ 1.000 token, section dài đi một mình". Diff mất ngữ cảnh (một dòng "30" → "60" không nói đó là tham số nào); chưa gặp ca sai ở mẫu thử nhưng cũng chưa đo trên cặp lớn.
- Prompt v4 (2026-12-05): đổi luật "không chắc thì keep" thành "keep chỉ khi mọi khác biệt đều là hình thức hoặc đích link", thêm ví dụ keep/modify tổng quát, luật rà từng dòng +/- trước khi keep và luật tìm thông tin ở mọi section trước khi remove. Kết quả 49/24/27/1 → 55/24/21/1; lô thử lại 5 → 1; 7 mục keep → modify (phần lớn là thay đổi thật như thêm ví dụ code), 1 mục modify → keep (chỉ đổi link). Ví dụ trong prompt cùng loại với một vài ca của mẫu thử nên số này hơi lạc quan.
- **Lỗi mã nguy hiểm đã tìm ra và sửa:** `drop_boilerplate` bỏ cả section có heading `You are viewing documentation for…` (banner phiên bản Kubernetes v1.31–v1.34), kéo theo đoạn mở đầu thật nằm ngay sau banner. Hậu quả: phiên bản cũ thiếu đoạn mở đầu, phiên bản mới (không có banner) thấy nó như "mới thêm", làm sai các câu hỏi "từ phiên bản nào có X". Ví dụ `kubernetes_persistent-volume-storage` 1.34 chỉ có 93 token ở section đầu (1.35 có 237). Ảnh hưởng 20 file docs; sửa bằng cách chỉ bỏ dòng heading và dòng banner, chữ thật ở lại section đứng trước. Sau sửa: 0 chỗ còn banner, 4 quyết định giả (3 modify, 1 keep) biến mất, 184 cặp cần LLM (trước 185). Trước khi sửa, quyết định này không được phát hiện bằng số liệu mà chỉ bằng đọc diff của các `keep`.
- Kiểm bằng mã (toàn corpus): (a) mẫu boilerplate cố định chỉ xóa dòng vỏ trang, không xóa nội dung thật; (b) 834 section có text khác nhưng bị coi "giống" vì bỏ đích link và gộp khoảng trắng: 587 chỉ đổi số trong link, 207 đổi chuỗi version trong link, 40 chỉ khác khoảng trắng; khoảng 125 mục đổi đích link thật (ví dụ `Migrating from Ingress` của Gateway API) bị bỏ qua, rủi ro thấp vì đích link ít khi là đáp án; (c) 236/4.972 cặp (4,7%) ghép bằng khóa mờ hoặc tên hàm; 13 cặp có nội dung giống dưới 50%, đọc tiêu đề cả 13 đều là cùng một hàm được viết lại hoặc thêm tham số, không có cặp nhầm; id có hậu tố `#n` chỉ 5 section; (d) khoảng trắng-chỉ trong khối code: 4/41 section, không ca nào là thụt lề Python/YAML đổi nghĩa.
- **Changelog, kiểm bằng đọc tay (2026-12-05).** Khoảng dòng quá 30 dòng (6/469 mục, đều là khối dài của mysql 8.0.34, 8.0.38, tensorflow 2.5.0): thêm thử lại một lần kèm danh sách lỗi, còn sai thì mã cắt khoảng thành đoạn ≤ 30 dòng cùng op và note, không bỏ nữa; chạy lại 20 file: 3 file phải thử lại, 6 mục vẫn phải sửa bằng mã, 432 modify, 41 add, 9 remove. Recall: đọc các gạch đầu dòng không được phủ (241/926): hầu hết là mục lục, danh sách tác giả, link milestone, và mục "Prior Versions" (wireshark 4.4.7 có 101 mục liệt kê lỗi của bản 4.4.6, LLM bỏ đúng). Có thể bỏ sót thật: hướng dẫn nâng cấp ở `postgresql 14.12` (3 bước) và vài tiêu đề con của `tensorflow 2.5.0`. Mẫu chỉ 20 file nên đây không phải đo recall có đáp án.
- **Changelog không nối vào docs.** Mỗi mục changelog là node độc lập dưới `(Category) → (Document)`, mang `version` và `from_version` (lấy từ sổ phiên bản, không phụ thuộc phiên bản cũ có trong graph). Paper VersionRAG cũng tách như vậy: `Change` nối `CHANGED_FROM`/`CHANGED_TO` với hai node `Version`, không trỏ vào chunk nội dung nào, và docs/changelog là các `Document` khác nhau. Lý do không nối chúng với section docs: một mục changelog không nêu section nào, nối phải qua LLM hoặc độ giống embedding, tức thêm một bước có thể sai mà thiết kế chưa cần.
- **Điểm yếu còn lại của docs (chưa đo được, cần đáp án chuẩn):** `keep` nhầm một thay đổi thật (nguy hiểm nhất: node cũ giữ nguyên nên truy vấn ở phiên bản mới trả giá trị cũ); `remove` nhầm nội dung thật; mã bù "unresolved" có thể tạo remove/modify giả khi LLM trả sai hai lần; quyết định không ổn định giữa các lần chạy (9 section đảo qua lại keep/modify giữa v2 và v3 của mẫu thử). Nhiễu modify kiểu đổi nhãn ("Returns" → "Return") còn vài mục, ít hại vì node vẫn mang đúng nội dung.

**Còn mở:** chia lô file changelog lớn (mẫu thử bỏ file trên 15.000 token) và đo diff trên cặp rất lớn (p90 khoảng 25.000 token, tối đa 102.647; section dài nhất 11.502 token); hướng cạnh `SUPERSEDED_BY` (đề xuất cũ→mới, chờ xác nhận); dạng sổ phiên bản (danh sách trên Document hay node Version có `NEXT` như paper); script ingest ghi graph; prompt truy vấn; đo recall của `keep` và changelog bằng đáp án chuẩn (chưa có).

### 9.4d. Kết quả ingest đủ docs và changelog, recall theo đáp án (ghi 2026-12-06)

Model `gpt-5.4-mini` (profile `surplus_gpt_5_4_mini`), `reasoning_effort: none` (thinking tắt), 10 luồng, temperature 0. Prompt `src/tam/llm/prompts/update_extra_m3.md` (v4) và `changelog_extra_m3.md` (v3, bản chốt; v4, v5 bị bỏ vì mất nội dung). Cache riêng `surplus_gpt54mini_update_docs_m3` và `surplus_gpt54mini_changelog_m3`. Chạy một lần mỗi cấu hình.

**Code đã thêm (chạy ngoài prompt).** Docs, trước LLM: id bỏ `[src]` và backtick; ghép theo hash, tiêu đề lá, rồi độ giống text (Jaccard ≥ 0,6). Docs, sau LLM: `keep` mà khác ≥ 3 từ thì thành `modify` (116 node), nhãn "boilerplate" của section ≥ 30 từ đổi thành "(auto) section removed". Changelog: đoạn ≤ 8.000 token và ≤ 120 bullet (999 đoạn thay vì 812); bù bằng mã bullet và đoạn văn sót trong mục LLM đã phủ ≥ 50%. Nhúng: chunk cắt lại theo tokenizer bge_m3 (≤ 1.520 token), mỗi chunk giữ `node_id`.

| | Docs (40 document, 313 phiên bản) | Changelog (10 bộ, 569 file) |
|---|---|---|
| Node | 2.468 (846 add, 1.574 modify, 48 remove); đang hiệu lực 798 = số section ở phiên bản cuối; 171 node modify do luật liên kết, 89 do luật khác ≥ 3 từ | 37.653 (31.229 modify, 5.243 add, 1.181 remove); 208 mục dài hơn 30 dòng; 605 mục do mã bù |
| Lô/đoạn gọi LLM | 1.050 lô ước tính (lần chạy cuối: 195 lần gọi mới, 969 lượt trúng cache, 0 lỗi, 586.152 token vào, 15.014 ra, 72 giây, p50 1,4 giây, p99 3,3 giây) | 999 đoạn, 94 thử lại, 1 đoạn phải kẹp, 0 đoạn thất bại |
| Neo4j | 16 Category, 50 Document (40 docs), 2.468 Section, 1.622 `SUPERSEDED_BY` | 10 Document, 37.653 Change, `HAS_CHANGE` từ Document |
| Qdrant | `versionqa_docs_extra_m3`: 3.160 điểm, chunk lớn nhất ≤ 1.520 token, 0 chunk vượt 1.536 | `versionqa_changelog_extra_m3`: 37.676 điểm, lớn nhất 1.498 token, 0 chunk vượt 1.536 |

Metrics LLM changelog (`output/20261206_030443`): 716 lần gọi mới và 382 lượt trúng cache, 0 lỗi, 3.509.880 token vào (33.280 token vào trúng cache của nhà cung cấp), 986.688 token ra, 411,5 giây, 104 RPM trung bình (đỉnh 129), 656 nghìn TPM trung bình, độ trễ p50 5,1 giây, p90 11,4 giây, p99 14,4 giây. Hai file không có mục nào (`docker_engine 24.0.9`, `java_jdk 17.0.4`) chỉ dài 442 và 528 byte. Node changelog: p50 42 token, p99 316, lớn nhất 3.263; 21 node trên 1.000 token (cắt thành chunk khi nhúng).

**Recall theo đáp án** (`scripts/versionqa_extra_m3/measure_recall.py`, không gọi LLM). Với mỗi câu lấy các token đặc trưng của đáp án (CVE, `#số`, tên có dấu chấm hoặc gạch dưới, đoạn trong backtick); câu "trúng" khi có một file nguồn khả dĩ mà node của file đó chứa đủ các token đã thấy trong file thô. Chỉ tính được cho câu có ≥ 2 token đặc trưng và tìm thấy file nguồn, nên không phải toàn bộ câu hỏi.

| Nhóm | Số câu | Đo được | Trúng | Recall đo được |
|---|---|---|---|---|
| Change Retrieval (e), từ changelog | 149 | 60 | 59 | 0,983 |
| Change Retrieval (i), từ docs | 143 | 31 | 31 | 1,000 (0,839 trước khi thêm luật liên kết) |

- **(e), 1 câu sót:** `pandas 1.2.0` thiếu token `DuplicateLabelError` trong node (token có trong file thô); chưa xem nguyên nhân.
- **(i), lần đầu sót 5 câu, cùng một chuỗi: `pytorch_conv2d` 2.6**, "GitHub source link thêm vào lớp Conv2d": luật 9 của prompt liệt kê "thêm hoặc bỏ liên kết [source]" là hình thức nên LLM chọn `keep`, và hash cũ bỏ cả địa chỉ liên kết. Có 13 câu Change (i) hỏi về liên kết (8 PyTorch, 3 TensorRT-LLM, 2 khác), tức 9% nhóm (i), 1,5% toàn bộ 869 câu.
- **Cách sửa (chỉ bằng code, prompt giữ nguyên):** hash chỉ bỏ chữ số, dấu chấm và chuỗi tiêu đề của địa chỉ liên kết (giữ phần còn lại), nên liên kết mới hoặc đổi commit thì đi tới LLM (cặp đổi 184 → 200, lô 1.013 → 1.050, token vào +40 nghìn); và sau LLM, `keep` mà tập địa chỉ liên kết (bỏ chữ số, dấu chấm, `#…`) khác nhau thì thành `modify` ("(auto) link added/changed: …"; 171 node). Sau sửa: `pytorch_conv2d` 2.6 có node, recall (i) đo được 31/31.
- **Phạm vi đo:** 86 câu (e) và 112 câu (i) bị bỏ vì đáp án ít hơn 2 token đặc trưng, nên con số trên chỉ nói về các câu có đáp án dạng định danh. Câu (i) hỏi "phiên bản nào" (đáp án chỉ là số phiên bản) chưa đo được bằng cách này.

### 9.4e. Nhiễu của đáp án chuẩn và thử truy vấn 20 câu (ghi 2026-12-06)

**Đáp án chuẩn do model sinh, chưa phải chuẩn vàng.** Theo README của bộ dữ liệu (`dataset/external/versionqa/software/README.md`): câu hỏi và đáp án do model sinh theo từng nhóm từ corpus, kiểm lại với chỉ mục khi sinh (bỏ câu nhập nhằng, sửa đáp án sai); riêng câu thay đổi ngầm (implicit) được kiểm tay thêm. Đáp án không do chuyên gia viết. Điểm số trong bài dùng đáp án gốc, kèm câu "chênh lệch hẹp hơn biên này không nên coi là đã chứng minh".

**Audit của chính họ** (`gold_audit/`, hai người gán nhãn, 120 câu: 60 phần mềm và 60 luật, mỗi nhóm 10 câu mỗi bộ):
- Phần mềm: 2/60 sai (3,3%, khoảng Wilson 95% 0,9–11,4%), 1 câu đúng một phần. Cả hai câu sai đều thuộc Change Retrieval (i), tức **2/10 câu (i) được audit (20%)**; khoảng tin cậy rộng vì mẫu nhỏ. Cả hai đều là lỗi thứ tự phiên bản (`so-Change-152`: sm103 của TensorRT-LLM; `so-Change-432`: dòng "You can now close the shell to your Node." đã có từ Kubernetes 1.31 nhưng đáp án chuẩn ghi 1.32). Các nhóm còn lại của phần mềm đều đúng hoặc nhập nhằng nhẹ (1 câu Content Retrieval Complex).
- Trong 10 câu (i) phần mềm được audit, chỉ 1 câu có chuyển đổi được ghi thẳng trong corpus (với luật là 9/10): phần lớn đáp án (i) của phần mềm phải suy từ thứ tự phiên bản.

**Hệ quả cho so sánh (không có trong bài của họ):** ở thử 20 câu, câu "phiên bản Go nào thêm `strings.ContainsFunc`" (đáp án chuẩn `go1.22.0`) bị chấm sai dù graph của mình có node `add` ở 1.21.0 và trang tài liệu bản 1.21.0 ghi "added in go1.21.0". Có vẻ đáp án chuẩn lấy thay đổi nhỏ của 1.22.0 (đổi link, thêm ví dụ). Hệ đọc đúng corpus sẽ bị trừ điểm ở loại câu này; hệ có Change do LLM viết từ diff có thể trùng cách tạo đáp án nên ít bị phạt hơn. Chưa kiểm tỷ lệ trên toàn bộ 143 câu (i); con số 20% chỉ là ước từ 10 câu audit.

**Thử truy vấn 20 câu** (`scripts/versionqa_extra_m3/query_run.py --sample 20`, `gpt-5.4-mini`, thinking tắt, 60 lần gọi, 0 lỗi, 110.707 token vào, 2.191 ra, 7,5 giây, p50 1,2 giây): 19/20 đúng. Cách chạy: prompt phân loại và ba prompt trả lời chép nguyên văn từ VersionRAG (MIT), judge tự viết (họ không công bố prompt judge; evaluator của họ chỉ là TODO; CODEBOOK của họ là hướng dẫn kiểm đáp án chuẩn, không phải prompt chấm), judge là gpt-5.4-mini còn họ dùng gpt-5.4, embedding bge_m3 chỉ dense (họ dùng `text-embedding-3-small`, cũng chỉ dense: nhánh hybrid chỉ chạy khi chọn embedding cục bộ). Hậu xử lý như họ: chỉ `normalize_version`, lọc document và category đúng chuỗi, sai thì rỗng. Khác họ: docs của mình chỉ có node tại phiên bản có thay đổi nên câu "trong phiên bản V" lọc khoảng hiệu lực `seq ≤ V ≤ seq_end` (lọc đúng `version = V` sẽ sót: 81/313 cặp tài liệu-phiên bản không có node tại đúng V; 17/143 câu Version-Specific có chứng cứ chỉ thấy bằng khoảng hiệu lực); nhãn explicit/implicit của bộ phân loại không dùng để chọn nguồn (7/8 câu thay đổi được gán implicit kể cả câu từ changelog), mình chọn theo `doc_type` của tài liệu.

### 9.4f. Gửi diff cho LLM, bộ lọc nhiễu và so changelog với VersionRAG (ghi 2026-12-06)

**Prompt docs v5 → v6 (thử 20 tài liệu, 142 phiên bản, `gpt-5.4-mini`, thinking tắt, 10 luồng, một lần mỗi bản; số theo log `output/20261206_111601` và `output/20261206_120435`).** v5 gửi cả hai bản cho cặp ngắn, diff cho cặp dài; v6 gửi diff kèm `OLD NOTE` cho mọi cặp (node cũ không đem text vào), `note` là danh sách thay đổi.

| | v5 | v6 |
|---|---|---|
| Token vào / ra | 2.204.851 / 111.987 | 2.008.659 / 121.276 |
| Lô gọi, thời gian | 643, 350 s | 640, 364 s |
| Recall câu (i) bằng `note` (14 câu đo được) | 9/14 | 13/14 (câu còn lại là đo nhầm phiên bản) |
| Token đặc trưng dòng thêm có trong `note` | 0,34 | 0,40 |
| `keep` mà diff còn dòng đổi thật (LLM có thể bỏ sót) | 243 (còn ~127 sau lưới mã) | 192 (còn ~84) |
| `modify` mà diff chỉ là nhiễu | 9 | 18 |

Token chỉ giảm 9%: prompt hệ thống (1.893 token × 640 lô ≈ 1,2 triệu) chiếm khoảng 60% token vào. Hai bản bỏ sót các thay đổi nhỏ khác nhau (40 `modify` chỉ ở v5, 87 chỉ ở v6; đọc mẫu, phần lớn là thay đổi thật như `var` → `let`, thêm `require`). Với section dài (> 1.000 token), diff không làm `note` đầy đủ hơn (phủ token 0,39 / 0,41 / 0,39 cho v5 / v6 / v7).

**Bộ lọc nhiễu bằng mã** (chép tinh thần `filter_diff_noise` của VersionRAG, không bỏ chữ số hay ký hiệu code): trên 4 tài liệu có nhiễu bỏ 22 node `modify`. Lần thử đầu quá rộng (nuốt `alice_secret` → `aliceSecret`, `==` → `===`) nên đã thu hẹp. Chưa chạy docs đủ với v6 và bộ lọc.

**Changelog: mình và VersionRAG.** Cả hai đều gửi cả nội dung file, không diff, vì mỗi file đã là thông tin cập nhật. Khác nhau:
- VersionRAG (`change_extractor.py`, `config.py`): cắt text ở `change_max_changelog_chars = 6000` ký tự (mặc định trong mã; chưa thấy cấu hình ghi đè), một lần gọi mỗi file, trích `{name, description}` rồi bỏ trùng theo tên. Trong 569 file changelog của bộ này, 284 file (50%) dài hơn 6.000 ký tự, và 77% số ký tự (7,97 / 10,30 triệu) nằm sau mốc cắt; nếu giữ mặc định thì phần đó không vào LLM của họ.
- Mình: chia file thành đoạn ≤ 8.000 token và ≤ 120 bullet, không cắt bỏ; LLM trả khoảng dòng, `op`, `note`; mã cắt text nguyên văn, kẹp khoảng sai và bù các bullet/đoạn văn LLM bỏ sót.
Đây là khác biệt cần ghi khi so điểm câu Change (e): mình đưa vào graph phần changelog mà cấu hình mặc định của họ cắt bỏ.

### 9.4g. Ingest docs đủ bằng prompt v6, diff và bộ lọc (ghi 2026-12-06)

Chạy `ingest_docs.py --stage llm neo4j qdrant` cho 40 tài liệu, 313 phiên bản. Model `gpt-5.4-mini` (`surplus_gpt_5_4_mini`), thinking tắt, 10 luồng, temperature 0, cache `surplus_gpt54mini_update_docs_m3`. Prompt `update_extra_m3.md` v6 (diff + `OLD NOTE`, node cũ không đem text vào), `sections.py` với `USE_BACKBONE = True` (bỏ khác biệt chỉ về dấu câu, markdown, hoa thường; giữ chữ số và ký hiệu code), `ingest_docs.py` với `diff_note`. Log `output/20261206_122551`; dữ liệu `local/versionqa/docs_ingest/` (bản v4 cũ ở `docs_ingest_v4_before_diff/`).

- **LLM:** 1.079 lô, trong đó 462 gọi thật và 617 trúng cache (từ 30 tài liệu thử trước); 462 lần gọi thật: 1.358.391 token vào (586.496 trúng cache nhà cung cấp), 49.240 ra, 197 giây, 0 lỗi API, p50 1,3 giây, p99 2,9 giây; 22 lần thử lại do định dạng, 6 quyết định sửa bằng mã. Quyết định LLM: modify 1.484, add 273, keep 318, remove 49.
- **Node:** 2.513 (847 add, 1.617 modify, 49 remove; v4: 2.468 = 846 / 1.574 / 48); 798 node đang hiệu lực bằng 798 section của file phiên bản cuối, 0 thừa, 0 thiếu (tính cả bí danh). Neo4j: 16 Category, 50 Document, 2.513 Section, 1.666 `SUPERSEDED_BY`. Qdrant `versionqa_docs_extra_m3`: 3.218 điểm.
- **Mã chặn sau LLM:** keep → modify do liên kết 55 (v4: 171), do ≥ 3 từ 78 (v4: 89); nhãn boilerplate đổi thành "(auto) section removed" 3 (v4: 12).
- **`note`:** trung vị 172 ký tự (v4: 84), dài nhất 2.766; không `modify` nào rỗng, 3 `add` (sau bản đầu) rỗng. Token đặc trưng của dòng thêm có trong `note` 0,38 (v4: 0,10). Recall câu (i) bằng `note`: 24/31 câu đo được (v4: 3/31), bằng text 31/31. Bảy câu còn lại: 5 câu `pytorch_conv2d` chỉ thiếu tên lớp (nằm trong tiêu đề section), 2 câu (`sort` của `DataFrame.unstack`, `truediv` của `pandas.eval`) là đo nhầm phiên bản, `note` ở đúng node có đủ.
- **Điểm yếu còn lại:** `remove` ghi chung ("section removed: <tiêu đề>") vì node cũ không đem text; section đổi tên chỉ-cũ/chỉ-mới không ghép được bằng LLM; vài node `modify` nhiễu hình thức lọt bộ lọc (bỏ dòng `// ...`); `note` của node do mã chuyển cắt ở 2.000 ký tự; chưa có số đo recall của riêng section dài.

**Truy vấn đổi theo (2026-12-06, `query_run.py`, chưa chạy lại):** câu Change chỉ đưa `note` vào ngữ cảnh, không đưa chunk (changelog: `[op] từ → đến: section — note`; docs: mỗi bước chuỗi `[op] trước → sau: note`); câu nội dung giữ chunk, `K_CONTENT` hạ từ 15 xuống 5 theo yêu cầu. Thử 20 câu trước khi đổi sang chỉ `note`: 19/20 (câu sai `ContainsFunc` do đáp án chuẩn nghi sai). Chưa thử 20 câu với bản chỉ-`note` và `K_CONTENT = 5`; chưa chạy 869 câu.

**Kết quả ba agent trên đủ 869 câu (2026-12-08; `gpt-5.4-mini` trả lời, judge `gpt-5.4` prompt v4, thinking tắt, 20 luồng, `max_steps` 5, `max_total_tokens` 200.000, một lần mỗi agent, 0 lỗi LLM, mọi câu dừng bằng `answer`; cache `agent_extra_m3_{a,b,c}_full`; kết quả `local/versionqa/agent_{a,b,c}_full/` gồm `results.jsonl` đủ `trace` và văn bản công cụ, `summary.json`; log `agent_{a,b,c}_full.log`).** Agent A: vector + graph (5 công cụ); B: file text thuần (4 công cụ); C: chỉ vector (`list_documents`, `list_versions`, `search_content`; bỏ `get_changes` và `section_history`, nên không chạm Neo4j). Cùng một prompt `agent_extra_m3.md`.

| | A: vector + graph | C: chỉ vector | B: text thuần | Pipeline |
|---|---|---|---|---|
| Đúng / 869 (Correct) | 809 (0,931) | 783 (0,901) | 732 (0,842) | 811 (0,933) |
| Change (e) | 0,953 | 0,933 | 0,913 | 0,960 |
| Change (i) | 0,895 | 0,727 | 0,804 | 0,881 |
| Content | 0,947 | 0,953 | 0,960 | 0,947 |
| Content Complex | 0,906 | 0,928 | 0,871 | 0,928 |
| Version Listing | 1,000 | 0,993 | 0,662 | 0,986 |
| Version-Specific | 0,881 | 0,867 | 0,839 | 0,895 |
| Bước / câu (trung bình) | 2,13 | 2,32 | 3,25 | |
| Lần gọi công cụ / câu | 1,35 | 1,89 | 2,98 | |
| Chạm trần 5 bước | 4 | 7 | 110 (12,7%) | |
| Công cụ lỗi | 5 | 10 | 32 | |
| Token vào tổng / trung bình mỗi câu | 8.511.911 / 9.795 | 9.062.525 / 10.429 | 7.257.630 / 8.352 | |
| Token ra tổng / trung bình | 92.927 / 107 | 107.497 / 124 | 147.731 / 170 | |
| Token vào trúng cache nhà cung cấp | 5.868.416 (69%) | 5.365.888 (59%) | 3.711.360 (51%) | |
| Thời gian LLM mỗi câu (trung bình / p50 / p90, giây) | 3,10 / 2,83 / 4,10 | 3,65 / 3,29 / 4,98 | 4,33 / 4,13 / 6,51 | |
| Thời gian công cụ mỗi câu (trung bình, giây) | 0,03 | 0,03 | 0,02 | |
| Lượt trúng cache agent (trong cùng lần chạy) | 480 | 502 | 640 | |
| Công cụ được gọi | `search_content` 648, `get_changes` 301, `list_versions` 213, `list_documents` 6, `section_history` 2 | `search_content` 1.157, `list_versions` 483, `list_documents` 1 | `grep` 1.245, `read_file` 802, `list_files` 517, `diff_files` 22 | |

- Thang agent: B (text) 0,842 → C (vector) 0,901 → A (vector + graph) 0,931. Chênh C − B nằm ở Listing (0,662 → 0,993) và Change (e), nên phần lớn do có sổ phiên bản và lọc chứ không riêng vector. Chênh A − C nằm ở Change (i) (0,727 → 0,895), cùng chỗ với pipeline bỏ Change (0,881 → 0,678 K=5, 0,706 K=15). Trên VersionQA agent không vượt pipeline (dữ liệu đã tổ chức, câu hỏi nêu rõ phiên bản và tài liệu): nhận định, chưa kiểm bằng thí nghiệm riêng.
- Điểm 44 câu tune lạc quan (A 0,955, B 0,932, C chưa đo trên 44) vì sửa prompt theo chính bộ đó; B tụt từ 0,932 xuống 0,842 trên đủ bộ.

**Ablation bỏ Change (pipeline, `query_run.py --no-change`; bỏ Change = bỏ graph vì Neo4j chỉ dùng cho nhánh Change).** Số liệu, token và so với paper: xem §9.5 (kết quả ablation 1 và 2). Tóm tắt: K=5 0,901; K=15 0,914; pipeline 0,933; toàn bộ phần hụt nằm ở Change (i) (0,881 → 0,678 và 0,706), token ngữ cảnh Change (i) 1.004 → 2.338 và 6.444.

### 9.5. Ablation cho đồ án (người dùng chốt bỏ 2026-12-05, mở lại một phần 2026-12-08)

**Trạng thái trước 2026-12-08:** M3 extra chưa có ablation nào (chỉ K=5 so với K=15 ở §9.4h, và hai agent A/B ở §9.4j). M1 (15 hệ), M1 extra (A2 so với A4), M2 extra (ECT-QA: graph, `timeline`, K=5/20; `07_SELECTION_CRITERIA.md` §4.1o đến 4.1s) và M3 gốc (Window-replace, Diff-replace, Cơ chế 3, lọc trạng thái; `decisions/16`) đã có.

**Ablation của VersionRAG (paper, mini):** VersionRAG 94,4; bỏ Change 86,1; Metadata-Filter (tắt graph, chỉ lọc payload) 85,5 (p = 0,48 giữa hai bản này); bỏ Change theo nhóm: Content 95→95, Listing 99→99, Change explicit 97→83, Change implicit 86→59. Họ không bỏ lọc phiên bản riêng, không lưu Change ngoài graph, và không nêu ngân sách ngữ cảnh (đã đọc paper và `vector_retriever.py`, `generator.py`: không có "12k"; 12.000 chỉ là max output token; Content top-15, chunk ≤ 1.024 ký tự ≈ 250 token, Change giữ 8 sau rerank; bản bỏ Change "giống hệt" chỉ không có Change node).

**Mở lại (chạy một lần mỗi cấu hình, thinking tắt, cache riêng):**

| # | Cấu hình | Cách làm | Trạng thái |
|---|---|---|---|
| 1 | **Bỏ Change, K=5** | `query_run.py --no-change --k-content 5`: câu Change đi đường Content (top-5 chunk gốc từ vector, lọc `document`; có phiên bản thì lọc phiên bản), không `note`, không chuỗi graph. Cùng cấu hình K với đường Content của pipeline | **đã chạy 2026-12-08, kết quả bên dưới** |
| 2 | **Bỏ Change, K=15** | như trên, `--k-content 15` (cùng `top_k` của họ; chunk docs của mình trung bình 421 token so với 243 của họ nên token nhiều hơn họ khoảng 1,7 lần) | **đã chạy 2026-12-08, kết quả bên dưới** |
| 3 | Bỏ lọc phiên bản | bỏ `seq ≤ V ≤ seq_end` | chưa chốt, chưa có cờ |
| 4 | Bỏ chuỗi graph, giữ note | chỉ note của node khớp | chưa chốt, chưa có cờ |

**Token ngữ cảnh (pipeline, đo trên 869 câu, `cl100k_base`):** Change (e) 706, Change (i) 1.004, Content 2.125 (một chunk khoảng 430 token). Bỏ Change tốn nhiều token hơn bản note (K=5 gấp 2 đến 3 lần); nén nhiều thay đổi vào ít token là một phần giá trị của Change, nên báo cả điểm lẫn token.

**Kết quả ablation 1: bỏ Change, K=5 (2026-12-08, 869 câu, `gpt-5.4-mini` trả lời, judge `gpt-5.4`, thinking tắt, 20 luồng, một lần, 0 lỗi, 82 giây; cache trả lời riêng `surplus_gpt54mini_answer_m3_nochg_k5`, phân loại trúng cache của pipeline; kết quả `local/versionqa/ablate_nochange_k5/`, mã `query_run.py --no-change --k-content 5`).**

| Nhóm | Bỏ Change K=5 | Pipeline (có Change) | Chênh | Token ngữ cảnh trung bình (bỏ Change / pipeline) |
|---|---|---|---|---|
| Change (e) | 0,960 (143/149) | 0,960 | 0 | 343 / 706 |
| Change (i) | **0,678** (97/143) | 0,881 | **−0,203** | 2.338 / 1.004 |
| Content | 0,940 | 0,947 | −0,007 | 2.125 / 2.125 |
| Content Complex | 0,928 | 0,928 | 0 | 2.415 / 2.415 |
| Version Listing | 1,000 | 0,986 | +0,014 | 786 / 786 |
| Version-Specific | 0,895 | 0,895 | 0 | 2.106 / 2.106 |
| **Tổng** | **0,901** (783) | **0,933** (811) | −0,032 | |

- Toàn bộ phần giảm nằm ở Change (i); các nhóm không đi qua Change chỉ lệch 0 đến 0,014 (nhiễu giữa hai lần chạy, vì đường Content không đổi). Change (e) không giảm và còn dùng ít token hơn: câu có nêu phiên bản nên top-5 chunk có lọc phiên bản đã đủ. Chỉ 65,8% câu Change (e) được phân loại là Change (lỗi phân loại đã có từ pipeline, các câu còn lại đi sẵn đường version-specific).
- Change (i) tốn token gấp 2,3 lần mà thấp hơn 20 điểm: lớp Change (note) nén thay đổi của nhiều phiên bản vào ít token, đúng chỗ câu "bản nào thêm/bỏ" cần.
- So với paper (bỏ Change: explicit 97→83, implicit 86→59, mini): cùng chiều ở implicit (mình −20, họ −27), nhưng ở explicit mình không giảm (họ −14). Content và Listing không đổi ở cả hai.
- Giới hạn: một lần chạy, judge chưa kiểm bằng người. Lượt gọi API thật (còn lại là trúng cache; phân loại trúng cache của pipeline): trả lời 631 (1.396.373 token vào, 33.754 ra, 206.848 cache của nhà cung cấp), judge 486 (315.098 vào, 16.491 ra); 238 lượt trả lời và 383 lượt judge trúng cache. (Sửa 2026-12-08: bản đầu của `summary.json` cộng nhầm dòng `invoke` vào số lượt gọi, hiện tách `llm_call` và `invoke`.)

**Kết quả ablation 2: bỏ Change, K=15 (cùng `top_k` của paper; 869 câu, một lần, 0 lỗi, 85 giây; cache trả lời `..._answer_m3_nochg_k15`; `local/versionqa/ablate_nochange_k15/`).**

| Nhóm | K=15 | K=5 | Pipeline | Token ngữ cảnh (K=15 / K=5 / pipeline) |
|---|---|---|---|---|
| Change (e) | 0,953 | 0,960 | 0,960 | 856 / 343 / 706 |
| Change (i) | 0,706 | 0,678 | 0,881 | 6.444 / 2.338 / 1.004 |
| Content | 0,953 | 0,940 | 0,947 | 5.631 / 2.125 / 2.125 |
| Content Complex | 0,964 | 0,928 | 0,928 | 6.482 / 2.415 / 2.415 |
| Version Listing | 1,000 | 1,000 | 0,986 | 786 |
| Version-Specific | 0,902 | 0,895 | 0,895 | 3.925 / 2.106 / 2.106 |
| **Tổng** | **0,914** (794) | 0,901 (783) | 0,933 (811) | |

- Tăng K từ 5 lên 15 chỉ nâng Change (i) thêm 0,028 (4 câu), trong khi token tăng gấp 2,8 lần (6.444 so với 2.338) và vẫn thấp hơn pipeline 0,175. Vậy phần hụt ở Change (i) không phải do thiếu độ phủ của K: `note` mang thông tin mà top-K chunk gốc không có (mốc "thêm ở bản nào", các thay đổi gộp qua nhiều phiên bản). Với Change (i), pipeline dùng 1.004 token, bằng 1/6 mà đúng hơn 17,5 điểm.
- K=15 nâng cả hai nhóm Content (Complex 0,928 → 0,964; Content 0,940 → 0,953), vì chúng cũng đổi K; đây không liên quan đến Change. Đọc phần Change cho ablation, phần Content cho hiệu ứng của K (chưa chạy pipeline Content ở K=15 trên bản dữ liệu hiện tại, nên chưa tách rời).
- So với paper (bỏ Change: tổng 86,1; implicit 59; mini): mình cao hơn ở mọi nhóm vì nền khác (lập chỉ mục, chunk, model embedding); chỉ so được hướng: cả hai đều mất nhiều nhất ở Change implicit khi bỏ Change.
- Lượt gọi API thật: trả lời 631 (3.111.194 token vào, 33.769 ra, 835.840 cache nhà cung cấp), judge 453 (296.629 vào, 15.507 ra); 238 lượt trả lời và 416 lượt judge trúng cache.

**Agent:** không cần cấu hình mới. `section_history` (công cụ graph rõ nhất) chỉ được gọi 2/869 lần; B đã là mốc không chỉ mục.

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

### 9.4h. Chạy đủ 869 câu, phân tích lỗi, đáp án chuẩn nhiễu, bộ lọc và so ingest với VersionRAG (ghi 2026-12-06)

**Cấu hình.** Phân loại và trả lời `gpt-5.4-mini` (role `answer_extra_m3`), judge `gpt-5.4` (role `judge_extra_m3`, đã kiểm `reasoning_tokens` = 0), thinking tắt, 10 luồng, cache riêng (`surplus_gpt54mini_{query_parse,answer}_m3`, `surplus_gpt54_judge_m3`), embedding bge_m3 dense, prompt judge v4, câu Change chỉ đưa `note`, một lần chạy mỗi cấu hình. Ingest tại thời điểm chạy: docs v6 (chrome còn bị lọc), changelog v3 (note một câu). Kết quả `local/versionqa/query_run_full/` (K=5) và `query_run_full_k15/` (K=15).

| Nhóm của mình | Câu | K=5 đúng | K=5 | K=15 đúng | K=15 | Phân loại đúng |
|---|---|---|---|---|---|---|
| Change (e) | 149 | 135 | 0,906 | 135 | 0,906 | 0,611 |
| Change (i) | 143 | 113 | 0,790 | 113 | 0,790 | 0,993 |
| Content | 150 | 138 | 0,920 | 139 | 0,927 | 1,000 |
| Content Complex | 139 | 129 | 0,928 | 133 | 0,957 | 1,000 |
| Version Listing | 145 | 143 | 0,986 | 143 | 0,986 | 1,000 |
| Version-Specific | 143 | 118 | 0,825 | 119 | 0,832 | 0,972 |
| **Tổng** | **869** | **776** | **0,893** (Wilson 0,871–0,912) | **782** | **0,900** | 0,928 |

VersionRAG (gpt-5.4-mini, Bảng 1 và 2 của bài): tổng 94,4; Content 95; Version listing 99; Change explicit 97; Change implicit 86 (tương ứng nhóm (e), (i) và ba nhóm Content gộp là suy đoán, chưa kiểm). Mình thấp hơn họ khoảng 4,4–5,1 điểm. K=15 hơn K=5 +6 câu (14 sai→đúng, 8 đúng→sai): nằm trong mức dao động của LLM, không kết luận K=15 tốt hơn; người dùng chốt K=5 làm mặc định.

**Chi phí truy vấn (K=5, lần chạy đầu):** 1.831 lần gọi thật (phân loại 588, trả lời 589, judge 654; 776 lượt trúng cache từ các lần thử), 2,90 triệu token vào (phân loại 1,36 triệu, trả lời 1,14 triệu, judge 0,41 triệu), 74.315 ra, 247 giây, độ trễ mỗi lần gọi p50 1,2–1,3 giây, p95 ~1,9 giây. Lần K=15: 312 lần trả lời mới (1,87 triệu token vào, ~6.000 token mỗi lần) và 282 lần judge mới.

**So số lượng ngữ cảnh với họ** (theo mã của họ, do subagent đọc, chưa tự mở): Content họ `top_k = 15` (trường `top_k = 5` trong `main.py` không được truyền xuống); Change qua graph: khoảng giữa hai phiên bản không giới hạn, `into`/`from` `LIMIT 50`, fulltext `LIMIT 40` rồi rerank giữ 8. Mình: Content K=5 (chunk text), Change: changelog 20 `note`, docs ≤ 6 section kèm cả chuỗi `note`. Chunk của họ (`chunks.parquet`, 21.052 chunk, `cl100k_base`): docs trung bình 243 token, changelog 252; của mình: docs trung bình 421 (trung vị 298, lớn nhất 1.009), changelog trung bình 60 (mỗi node một mục).

**Phân tích 87 câu sai (K=15; K=5 sai 93).** Đếm tay bằng token đặc trưng và kiểm từng câu; một câu có thể thuộc nhiều nguyên nhân, chưa phân loại hết.

| Nguyên nhân | K=5 | K=15 |
|---|---|---|
| Ingest: banner ROS 2 bị bộ lọc chrome xoá (EOL ×7, banner ×2) | 9 | 9 |
| `note` changelog mất mã định danh mà `text` còn (Docker CVE-2020-15257, TensorFlow CVE, PostgreSQL CVE-2025-8714, Wireshark 18413 và 20373, JDK-8308593) | 6 | 6 |
| Query: LLM chọn nhầm tài liệu (biến môi trường Python vào `python_stdlib2` thay vì `python_cmdline`, `verifySpkac` vào `nodejs_tls` thay vì `nodejs_crypto`, groupby vào `pandas_whatsnew`, unstack, `to_parquet`, hai câu TensorRT-LLM) | 13 | 14 |
| Đáp án chuẩn nhiễu, hệ thống đúng (ContainsFunc; Kubernetes "close the shell" ×3; mamba; ulimit) | 6 | 6 |
| Đáp án chuẩn nhiễu, hệ thống cũng sai (sm103 ×3) | 3 | 3 |
| LLM đếm sai số phiên bản `java_jdk` (sổ có đủ 29, trả 30) | 2 | 2 |
| Chưa phân loại (trong đó từ chối trả lời: 24 và 21) | 54 | 47 |

Lỗi chọn tài liệu: không thấy sai category (0 câu mâu thuẫn, 2 câu `null` vẫn đúng); không có nhãn tài liệu đúng trong bộ nên không đo được tỷ lệ. Họ cũng lọc cứng đúng chuỗi (`MatchValue`, Neo4j `{name: $document}`), sai tên thì rỗng; người dùng chốt giữ lọc cứng để cùng điều kiện (2026-12-06). Họ có "prefix expansion" (`multi_part_documents`) cho tài liệu chia phần (nghi là phần Legal), mặc định tắt cho software theo comment trong mã.

**Đáp án chuẩn nhiễu và trần accuracy.** `gold_audit` của họ (120 câu, 60 câu software): software 2 sai (cả hai là Change (i), một câu theo thứ tự tên file thay vì thứ tự phát hành, một câu đã có từ bản đầu), 1 mơ hồ (Content Complex `dropout`); tỷ lệ chung 1,7% (0,5–5,9). Họ giữ nguyên đáp án gốc khi tính số trong bài ("The results reported in the paper use the original golds", README của thư mục). Ước lượng ngoại suy từ mẫu (Change (i) sai 2/10 → khoảng 29 câu) cho trần 96,7% là **quá cao**: kiểm tay 30 câu Change (i) sai ở K=15 chỉ thấy 6 câu đáp án chuẩn sai mà hệ thống đúng, 3 câu cả hai sai, khoảng 16 câu là lỗi thật của hệ thống, 5 câu chưa kiểm được. Nếu sửa 6 đáp án chuẩn thì 782 → 788/869 = 0,907. `ContainsFunc`: file `strings_go1220.md` vẫn ghi "added in go1.21.0", chỉ đổi liên kết nguồn sang go1.22.0.

**Bộ lọc của hai bên.** Họ lọc bằng mã rất ít (`filter_diff_noise`): bỏ dòng trống; bỏ sửa mà hai vế chỉ khác khoảng trắng, **mọi chữ số** và dấu câu khi cả hai vế ≥ 25 ký tự; không có lọc chrome (banner, Edit on GitHub, bản quyền, Feedback); prompt bảo LLM bỏ page numbers, footers, navigation (không chắc chắn). Họ cũng đọc cả file không tách header. Mình đã lọc nhiều hơn: `Source:/Version:`, banner, Last modified, Copyright, Edit on GitHub, Feedback (mẫu cố định), đích liên kết bỏ chữ số, xương chữ giữ chữ số. Mô phỏng trên 313 file docs: 6.055 section-phiên bản, 273 cặp; 32 cặp section bị coi là giống chỉ vì xoá banner (ROS 2 và Kubernetes); 764 cặp chỉ khác chữ số trong đích liên kết; 49 cặp nhiễu xương chữ (hai nhóm sau chưa đối chiếu với câu hỏi). Người dùng chốt bỏ ít như họ: `USE_BOILERPLATE = False`. Thử 20 tài liệu: banner EOL ROS 2 được ghi (iron → jazzy → kilted); 46 node chỉ có ở bản mới (nhiễu chrome Kubernetes), 36 node chỉ có ở bản cũ (sửa hình thức Node.js, chưa rõ nguyên nhân); recall câu (i) 13/14 như cũ. Chưa nạp đủ 40 tài liệu.

**So token ingest.** Mình: docs v6 1.358.391 vào + 49.240 ra (chỉ tính 462 lần gọi thật của lần chạy cuối, 617 lô khác trúng cache), changelog v3 3.509.880 vào + 986.688 ra; cộng khoảng 4,87 triệu vào + 1,04 triệu ra ≈ 5,9 triệu, tức khoảng 1,13 lần corpus 5,22 triệu token. VersionRAG: 4,62–5,04 triệu token (gồm cả ra 0,70–1,03 triệu, tuỳ backbone) = 0,87–0,95 lần corpus 5,29 triệu; họ cắt changelog ở 6.000 ký tự và chỉ đọc 2.000 ký tự đầu để trích thuộc tính. Changelog v6 (note đầy đủ + `identifiers`) sẽ tăng token ra khoảng 2,8 lần so với v3 trên mẫu 20 file.

**Thử cải thiện (chưa chạy đủ 869 câu).**
- Changelog `changelog_extra_m3` v6: xem `docs/decisions/03_PROMPT_CHANGELOG.md`; 20 file: mục có mã mà `note` giữ đủ 0,01 → 0,99.
- Danh mục tài liệu có mô tả (code, họ không có): thử 20 câu từng sai, 12/19 câu sai nay đúng; 7 câu còn sai (unstack có thể đáp án chuẩn nhiễu: changelog của corpus ghi `unstack` có `sort` từ 2.1.0, đáp án chuẩn 2.2; `to_parquet` vẫn chọn docs; hai câu TensorRT-LLM; hai câu truy xuất theo phiên bản). Cùng một câu hỏi gọi hai lần cho hai tài liệu khác nhau (#420, #787): bước chọn tài liệu có dao động giữa các lần gọi dù temperature 0.
- Mẫu thử chọn đúng các câu đang sai nên thiên vị; chỉ chạy đủ 869 câu mới biết có làm hỏng câu đang đúng không.

**Việc kế (chờ người dùng):** nạp changelog đủ với v6 (~999 đoạn), nạp docs đủ với chrome tắt (1.047 lô, phần lớn trúng cache), rồi chạy lại 869 câu (K=5).

### 9.4i. Nạp lại changelog v6 + docs chrome tắt, chạy đủ 869 câu K=5 và nguyên nhân sai (ghi 2026-12-06)

**Cấu hình.** Changelog nạp lại bằng prompt v6 (note đầy đủ + `identifiers`, mã ghép vào note); docs nạp lại với bộ lọc chrome tắt (`USE_BOILERPLATE = False`, "bỏ ít như họ"); danh mục tài liệu có mô tả (`describe_docs`); lọc document cứng; K=5; query/answer gpt-5.4-mini, judge gpt-5.4 prompt v4; thinking tắt; 20 luồng cho query, 20 luồng cho docs, 10 luồng cho changelog; một lần chạy. Kết quả: `local/versionqa/query_run_full_v8/`.

**Ingest.**
- Changelog: 1.002 đoạn LLM (92 lần thử lại do JSON/khoảng dòng sai, không đoạn nào phải kẹp/bỏ bằng mã), 5.473.722 token vào + 2.275.598 ra, 798 s; 38.613 node Change (37.653 ở v3), trong đó 465 node `(auto)` do mã bù bullet/đoạn LLM bỏ sót (note chung chung); Qdrant 38.633 điểm.
- Docs: 2.560 node (857 add, 1.649 modify, 54 remove), 803 hiệu lực (chrome bật: 2.513/798); 1.103 lô, chỉ 18 lô gọi thật (còn lại trúng cache của lần chạy trước, bộ lọc chỉ đổi vài cặp); 3.260 điểm Qdrant. Token docs của lần nạp đầy đủ trước (cùng prompt): ~1,36 triệu vào + 0,05 triệu ra.
- Tổng ingest ≈ 6,9 triệu vào + 2,3 triệu ra ≈ 9,2 triệu token (v6 changelog đắt gấp ~2,2 lần v3 ở token ra). VersionRAG: 4,62–5,04 triệu.

**Kết quả: 811/869 = 0,933** (K=5 cũ 776 = 0,893; VersionRAG mini 94,4).

| Nhóm | Số câu | Cũ | Mới | đúng→sai | sai→đúng | VersionRAG mini |
|---|---|---|---|---|---|---|
| Content | 150 | 138 | 142 (0,947) | 2 | 6 | 95 |
| Content Complex | 139 | 129 | 129 (0,928) | 4 | 4 | |
| Version-Specific | 143 | 118 | 128 (0,895) | 3 | 13 | |
| Version Listing | 145 | 143 | 143 (0,986) | 0 | 0 | 99 |
| Change (e) | 149 | 135 | 143 (0,960) | 0 | 8 | 97 (explicit) |
| Change (i) | 143 | 113 | 126 (0,881) | 0 | 13 | 86 (implicit) |
| Tổng | 869 | 776 | 811 | 9 | 44 | 94,4 |

Ghép (e)/(i) với explicit/implicit là suy đoán. Hai thay đổi (chrome tắt, note changelog đầy đủ) cùng tác động nên không tách được phần của từng thay đổi (không ablation).

**Nguyên nhân 58 câu sai** (phân loại tay theo câu hỏi, đáp án chuẩn, ngữ cảnh; "đã kiểm" = đối chiếu file gốc hoặc node):
1. **Đáp án chuẩn "No information available" (câu bẫy tiền đề sai) nhưng hệ thống vẫn trả lời: 9** (#36, 211, 281, 412, 429, 452, 651, 774, 791). Đây là lỗi hành vi của bước trả lời (không từ chối khi ngữ cảnh không đủ), không phải ingest. #211 và #412 mới mất so với bản cũ.
2. **Thứ tự phiên bản của đáp án chuẩn khác sổ phiên bản của mình: ≥ 4 (đã kiểm), có thể 8 (TensorRT-LLM, các phiên bản rc).** Đáp án chuẩn dùng thứ tự chuỗi (`1.1.0` đứng trước `1.1.0rc4`); mình dùng thứ tự ngữ nghĩa (rc trước bản chính). Đã kiểm trên file gốc: `sm100/103` có ở 1.1.0, mất ở 1.2.0rc0 theo thứ tự ngữ nghĩa (mình trả 1.2.0rc0, đúng theo file), còn gold #184 là 1.1.0rc4 (đúng theo thứ tự chuỗi); `--ulimit memlock` có ở 1.0.0, mất ở 1.1.0rc0–rc5, có lại từ 1.1.0, gold #301 = 1.2.0rc0 (lần đầu xuất hiện sau chuỗi không có theo thứ tự chuỗi), mình trả 1.0.0. Câu liên quan: #184, 301, 482, 524 (đã kiểm), #283, 307, 346, 664 (cùng tài liệu, chưa kiểm). Chưa rõ VersionRAG sắp thế nào; đây là nhận định từ dữ liệu, cần xác nhận trước khi sửa sổ phiên bản.
3. **Tên phiên bản trong câu hỏi không có trong sổ: 4 + 2** (`java_jdk` #426, 443, 731, 823: hỏi "17.0.6.0.1" nhưng sổ là "17.0.6"; note chứa "Updates the timezone data to 2022g" nằm ở 17.0.6; `retrieval n_ctx = 0` nên từ chối). Hai câu Version Listing #430, #469 (đếm phiên bản java_jdk): đáp án chuẩn nói 29, mình trả 30; chưa kiểm vì sao lệch.
4. **Chọn sai/không có document: 4** (#210, 591: hỏi về `maps` của Go nhưng bị phân vào `pandas_maps` không tồn tại; #394: bị phân vào `pandas_dataframe`; #606: ROS 2 About Interfaces không resolve được document). Ba câu đầu là câu có đáp án chuẩn lệch tài liệu (đáp án nói về Go); trước đây đúng nhờ LLM phân loại dao động (cả ba nằm trong 9 câu mất).
5. **Đáp án chuẩn nhiễu đã biết: ≥ 5** (#408 ContainsFunc; #254, 570 "close the shell"; #420, 787 `unstack(sort)` 2.2 vs file; #805 `truediv` chưa kiểm).
6. **`to_parquet` tùy chọn nén: 5** (#496, 620, 789, 844, 859): đáp án chuẩn nêu tập tùy chọn theo từng phiên bản, mình trả một danh sách. Chưa kiểm ngữ cảnh đủ phiên bản chưa.
7. **Từ chối dù có dữ liệu (không đủ ngữ cảnh): ≥ 5** (#8, 60, 438, 703, 751); chưa kiểm xem node có chứa đáp án hay do K=5 không lấy được.
8. **Thiếu chi tiết/đếm sai, còn lại: ~25** (Content Complex #59, 88, 198, 286, 639, 672; #111, 444, 773 (mất so với bản cũ, mất một vế của đáp án hoặc từ chối), #28, 519, 395, 823, ...). Chưa phân loại từng câu.

**Chưa kết luận được:** điểm kém tập trung ở (a) câu bẫy "không có thông tin" (9) và (b) lệch thứ tự phiên bản/tên phiên bản/đáp án chuẩn (≥ 15) — hai nhóm này không do chất lượng ingest. Phần còn lại (từ chối, thiếu chi tiết, to_parquet) cần xem từng câu mới biết ingest hay truy vấn. 9 câu mất mới: 3 do phân loại document dao động (#210, 394, 591), 2 do câu bẫy (#211, 412), 4 do thiếu/từ chối (#111, 444, 662, 773).

### 9.4j. Hai agent so với pipeline trên VersionQA-Software: thiết kế và tune trên 44 câu (ghi 2026-12-08; đã chạy đủ 869 câu cùng ngày, kết quả ba agent A, B, C và hai ablation bỏ Change ở §9.5, chương trước mục "Agent: không cần cấu hình mới")

Theo cách M2 extra làm với ECT-QA (`scripts/ect_extra_m2/agent_run.py`, `AgentLoop`): agent là **phương pháp riêng** so với pipeline, không phải dự phòng. Agent chỉ nhận câu hỏi thô (không có bước phân loại/`parse` của pipeline); tune trên 50 câu, tối đa 3 vòng (mỗi vòng: chạy 50 câu, đọc mọi câu sai, sửa, test 4 câu), chốt một bản rồi chạy 869 câu một lần. Cùng model trả lời (gpt-5.4-mini), thinking tắt, judge gpt-5.4 prompt v4, 20 luồng, cache riêng, cùng bộ câu. Bảng cuối: pipeline M3 (811/869 = 0,933), agent A, agent B, VersionRAG mini (94,4). Cần ghi vết công cụ mỗi câu để đo agent gọi công cụ nào theo nhóm câu.

**Agent A (M3: vector + graph).** Dữ liệu: Neo4j + Qdrant bản v8. `document`/`category` so đúng chuỗi như VersionRAG (sai thì trả rỗng kèm gợi ý dùng `list_documents`). Chỉ có `note` được đưa vào LLM với node Change/section cũ; không có node cũ mang text.

| Công cụ | Tham số | Nguồn | Kết quả |
|---|---|---|---|
| `list_documents` | `category` | `registry.json` (bộ nhớ) | tên tài liệu, loại, số phiên bản, mô tả ngắn |
| `list_versions` | `document` | `registry.json` | toàn bộ sổ phiên bản theo `seq` |
| `search_content` | `document`, `query`, `version?` | Qdrant (docs và changelog) | top 5 chunk kèm `section_id`, phiên bản; có `version` thì lọc `seq ≤ V ≤ seq_end` |
| `get_changes` | `document`, `query`, `version?` hoặc `version_from`, `version_to` | Qdrant rồi Neo4j | changelog: 20 mục chỉ `note`; docs: ≤ 6 section, mỗi section chuỗi `[op] từ → đến: note` |
| `section_history` | `document`, `section_id` | Neo4j (khớp thuộc tính `section_id`, sắp theo `seq`) | chuỗi thay đổi của một section, chỉ `note` |

Ghi chú: hiện không có công cụ nào đi theo cạnh `SUPERSEDED_BY` lúc truy vấn; `section_history` khớp theo thuộc tính. Đã cân nhắc công cụ `query_graph` (lọc trực tiếp node theo category/document/khoảng phiên bản/từ khóa) và bỏ theo yêu cầu của người dùng (lý do đã xét: không có xếp hạng, từ khóa dễ trượt, phụ thuộc thứ tự sổ phiên bản). `max_steps` = 5 (chốt 2026-12-08).

**Agent B (file text/markdown thuần, không graph, không vector).** Chạy trên `dataset/external/versionqa/software/corpus/` (882 file: docs và changelog). Không có sổ phiên bản (tên file chỉ mã hóa phiên bản, ví dụ `quantization_120rc0.md`, agent tự suy thứ tự), không có catalog mô tả, không có bộ lọc document cứng (agent tự chọn đường dẫn). Công cụ:

| Công cụ | Tham số | Giới hạn |
|---|---|---|
| `list_files` | `path` | liệt kê thư mục hoặc file (category, document, các file phiên bản) |
| `grep` | `pattern`, `path`, `max_results` | mặc định 30 dòng khớp, tối đa 100; mỗi dòng cắt 300 ký tự; kèm tổng số dòng khớp thật; trả `file:dòng: nội dung` |
| `read_file` | `path`, `start_line` (mặc định 1), `end_line` (mặc định `start_line + 199`) | tối đa 200 dòng mỗi lần gọi (vượt thì cắt) và khoảng 8.000 ký tự mỗi lần (dòng quá dài bị cắt); cuối kết quả luôn ghi `[lines a–b of N; tiếp tục: start_line=b+1]` khi còn phần sau, hoặc `[cắt ở ký tự 8000]`; mỗi dòng có số dòng ở đầu |
| `diff_files` | `path_a`, `path_b` | so hai file phiên bản, cắt ở 200 dòng diff |

`max_steps` = 5, như agent A (chốt 2026-12-08); nếu agent B hay chạm trần thì báo tỷ lệ chạm trần, không tự nâng. Các số giới hạn (200 dòng, 8.000 ký tự, 30/100 kết quả grep) là mặc định chốt trước khi tune, không chỉnh theo từng câu sai; chưa có số liệu chứng minh chúng tối ưu. Trần gần với lượng chữ mỗi lần xem của pipeline (K = 5 chunk) để so sánh công bằng.

**Rủi ro đã thấy trước.** Agent B tốn nhiều token (grep, đọc file dài) và phải tự suy thứ tự phiên bản (rc nằm trước bản chính; gold TensorRT lại dùng thứ tự chuỗi, xem §9.4i mục 2). Câu liệt kê/đếm phiên bản có thể dễ hơn với agent B (đếm file), câu Change (i) tốn bước vì phải so nhiều phiên bản.

**Trần lượt (chốt 2026-12-08: 5 cho cả hai agent).** Đồng bộ với agent chính thức (`run_agent_search.py`, người dùng chốt 2026-11-12, có số đo) và M1 extra (5). M2 extra dùng 8 (mặc định trong mã từ commit đầu `f292be2`, không có lý do ghi lại); trong M2 extra 88% câu xong ≤ 3 bước, 78/1.005 câu (7,8%) chạm trần 8.

**Bộ tune:** 50 câu cách đều theo 6 loại, bỏ các câu đã dùng khi tune prompt ở mẫu 20/30 câu trước (`query_run20*`, `query_run30*`); tune tối đa 3 vòng, mỗi vòng 50 câu + 4 câu test.

**Kết quả tune (2026-12-08).** Mã: `scripts/versionqa_extra_m3/agent_tools.py`, `agent_run.py`; prompt chung `agent_extra_m3.md` (một prompt cho cả hai agent, khác nhau chỉ ở mô tả công cụ; lịch sử thay đổi ở `03_PROMPT_CHANGELOG.md`). Quy ước thực tế khác bản thiết kế phía trên: (1) trần `max_steps` = 5 cho cả hai (đồng bộ với agent chính thức và M1 extra; M2 extra dùng 8 và không có lý do ghi lại, trong M2 extra 88% câu xong ≤ 3 bước, 78/1.005 chạm trần 8); (2) agent A không còn tham số `version_from`/`version_to`; (3) bộ tune là **44 câu** (mẫu 20 và mẫu 30 câu của pipeline trùng 6 dòng), không phải 50; (4) câu nhiễu (#408 ContainsFunc) bỏ qua.

| Bộ | Agent A | Agent B | Pipeline |
|---|---|---|---|
| 20 câu đầu, lần chạy đầu (prompt riêng) | 17 | 16 | 18 |
| 20 câu, sau tune | 19 | 19 | 18 |
| 24 câu còn lại (chưa dùng tune) | 23 | 22 | 24 |
| 44 câu, sau vòng 2 | 40 | 41 | 42 |
| **44 câu, bản chốt (vòng 3)** | **42 (0,955)** | **41 (0,932)** | **42 (0,955)** |

Bản chốt theo loại (A / B / pipeline trên số câu): Change (e) 8/8/8 trên 8; Change (i) 7/7/7 trên 8; Content 7/7/7 trên 7; Content Complex 6/5/6 trên 7; Version Listing 7/7/7 trên 7; Version-Specific 7/7/7 trên 7. Chi phí mỗi câu (A | B): bước 2,16 | 3,25; công cụ 1,25 | 2,95; token vào 9.491 | 8.046; token ra 104 | 173; chạm trần 5 bước: 0 | 6 câu; công cụ lỗi 1 | 0; thời gian 3,8 s | 4,4 s. Số liệu đầy đủ: `local/versionqa/agent_{a,b}_tune44_final/summary.json`.

**Các lỗi đã tìm và sửa trong tune** (đều chung, không chép đáp án):
- `get_changes` của docs thu khoảng phiên bản về `version_to` (A #624 trả rỗng): sửa hàm dùng chung thành `(from, to]`, rồi bỏ tham số khoảng khỏi công cụ. Lý do bỏ: câu "khi nào X thêm" không biết khoảng chứa đáp án; kiểm trên TensorRT quantization cho thấy khoảng lọc đúng (khoảng không chứa phiên bản thêm thì dòng đó mất) nhưng chỉ có ích khi đã biết đáp án; trong 869 câu, phân loại của pipeline cho `version_from` và `version_to` ở 0/267 câu Change, và không câu nào hỏi theo khoảng; schema khoảng là kế thừa từ VersionRAG. Điểm pipeline không đổi.
- Agent A viết lại truy vấn thành vài từ khóa nên trượt đoạn đúng (#175): mô tả `query` dặn chép nguyên câu hỏi.
- Agent B đoán sai đường dẫn (3 lỗi công cụ trên 20 câu): bản đồ thư mục hai cấp (khoảng 740 ký tự, tương đương catalog của A nhưng không có mô tả) và ví dụ đường dẫn thật trong mô tả `list_files`; lỗi `path` trả luôn thư mục cha gần nhất; tên file không đồng nhất giữa các thư mục (`whatsnew_0.13.0.md`, `java_jdk_17010.md`) và phiên bản bỏ dấu chấm nên prompt dặn không tự ghép tên và ghi phiên bản dạng có dấu chấm.
- Thiếu ý khi tổng hợp (A #219, #580; B #684): thêm bước đối chiếu bản nháp với mọi kết quả công cụ, dặn nêu mọi dòng cùng một sự kiện, đọc cả đoạn quanh kết quả grep. Quy tắc "nếu văn bản không nêu lý do thì nói thẳng" bị phản tác dụng (judge phạt vì đáp án chuẩn tự đưa lý do suy diễn, #355): đổi thành "giải thích từ văn bản".

**Còn sai ở bản chốt (ngoài #408 nhiễu):** #292 (Certificate, cả hai agent: thiếu ý static gọi trực tiếp trên class), #684 (B: thiếu ý `batch_first` bị bỏ qua với đầu vào không batch; dao động giữa các lần chạy).

**Hạn chế.** (1) Mỗi cấu hình chạy một lần và vài câu (#292, #684) đổi đúng/sai giữa các lần chạy, nên không tách được ảnh hưởng của từng chỉnh sửa; (2) các bản prompt chung trung gian sửa tại chỗ, không còn file riêng; (3) toàn bộ chỉnh sửa dựa trên chính 44 câu nên điểm trên bộ này lạc quan, điểm thật là điểm 869 câu; (4) 1 và 2 điểm chênh giữa hai agent và pipeline trên 44 câu chưa có ý nghĩa thống kê; (5) agent trên ECT cũng chỉ ngang pipeline (note 07 mục 4.1n), nên chưa kỳ vọng hơn; (6) ghép (e)/(i) với explicit/implicit của VersionRAG vẫn chỉ là suy đoán.

**Việc kế (chờ lệnh):** chạy 869 câu cho agent A, agent B với bản chốt (ước khoảng 1.900 lần gọi LLM mỗi agent cộng judge), báo bảng theo nhóm cạnh pipeline (811/869) và VersionRAG mini (94,4), kèm chi phí/bước/token và tỷ lệ chạm trần.
