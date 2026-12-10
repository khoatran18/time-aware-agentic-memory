# `scripts/dyg_extra_m1/`: M1 extra (DyG-RAG: TimeQA, TempReason, ComplexTR)

Nạp, trả lời, agent và chạy lại DyG-RAG để so với paper. `dyg_code/` là mã đánh giá gốc của DyG-RAG, giữ nguyên.

## Mục lục

| File | Việc làm |
|---|---|
| `agent_run.py` | Agent A2 / A4 của M1 trên bộ extra (docs/eval/17 mục 38). Không sửa script M1: dùng lại AgentLoop và VectorTools. Cấu hình lấy y nguyên M1 (scripts/m1_temporal/run_agent_search.py, kiểu B): |
| `answer_run.py` | Profile -> truy vấn (Qdrant, rerank) -> trả lời bằng LLM -> chấm theo hàm của DyG-RAG, trên 50 câu của 80 trang C80 (docs/eval/17 mục 36). Câu: dev.hard của các trang C80, lấy ngẫu nhiên n câu (seed cố định). |
| `dyg_run.py` | Chạy hệ extra trên TimeQA hard của DyG-RAG (Question.json, 2.613 câu) và chấm bằng Evaluator của họ (docs/eval/17 mục 37). Đường ống = cấu hình chốt: |
| `ingest_extra.py` | Nạp một bộ trang vào Qdrant bằng prompt `extra` (GPT-4o-mini qua Surplus), cho bộ so sánh DyG-RAG (docs/eval/17 mục 36). Khác `scripts/m1_temporal/ingest.py`: |

## Tùy chọn từng script

### `agent_run.py`

Agent A2 / A4 của M1 trên bộ extra (docs/eval/17 mục 38). Không sửa script M1: dùng lại AgentLoop và VectorTools. Cấu hình lấy y nguyên M1 (scripts/m1_temporal/run_agent_search.py, kiểu B):

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--agent` | — |  (chọn: ['A2', 'A4', 'A5']) |
| `--tag` | — | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--prompt` | 'extra_m1_v2' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--profile` | 'surplus_gpt_4o_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--collection` | '' | tên collection Qdrant |
| `--n` | 0 | 0 = cả 90 câu; >0 = n câu đầu (chạy thử) |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--no-refuse` | — | đổi dòng báo lượt cuối của vòng lặp (BUDGET_LAST, bảo nói cannot be determined) thành luôn đưa đáp án; chỉ trong script này, loop.py và M1 không đổi (cờ bật/tắt) |
| `--fix-read-chunk` | — | mô tả read_chunk nói rõ chunk_id là chuỗi sau số thứ hạng (vd /wiki/Trang#3), không phải số thứ hạng; chỉ trong script này, vector_tools.py và M1 không đổi (cờ bật/tắt) |
| `--corpus` | 'data/text_corpus_extra' | A5: kho văn bản thuần của 174 trang extra (grep, list_pages, read_page); dựng bằng build_corpus, không dùng data/text_corpus của M1 |
| `--set` | 'dev90' | testhard = 2.613 câu của DyG-RAG (Question.json, gold = answer, kho tam_chunks_extra_dygtest); dev90 = 90 câu đã dùng tune agent; new100 = 100 câu dev.hard mới (questions_n100.jsonl), chưa dùng để tune agent (chọn: ['dev90', 'new100', 'testhard']) |
| `--preset` | '' | v2 = cấu hình chốt cho extra: prompt agent_extra_m1_v2 (= nội dung agent_extra_m1_v0 trong archive), --no-refuse và --fix-read-chunk bật sẵn (chọn: ['v2']) |
| `--max-steps` | 5 | số bước tối đa của agent |
| `--no-stream` | — |  (cờ bật/tắt) |

### `answer_run.py`

Profile -> truy vấn (Qdrant, rerank) -> trả lời bằng LLM -> chấm theo hàm của DyG-RAG, trên 50 câu của 80 trang C80 (docs/eval/17 mục 36). Câu: dev.hard của các trang C80, lấy ngẫu nhiên n câu (seed cố định).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--tag` | — | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--prompt` | 'src/tam/llm/prompts/answer_extra_m1.md' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--n` | 50 | số mẫu/phần tử |
| `--seed` | 42 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--profile` | 'surplus_gpt_4o_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--collection` | — | tên collection Qdrant |
| `--embed` | — | model/profile nhúng |
| `--reranker` | — | model reranker |
| `--ks` | '5' | danh sách K |
| `--batch` | 5 | kích thước batch |
| `--no-null` | — | schema bắt buộc `answer` là chuỗi (không có đường null), như prompt DyG-RAG (cờ bật/tắt) |
| `--no-rerank` | — |  (cờ bật/tắt) |
| `--profiler-prompt` | 'src/tam/llm/prompts/profiler_extra_m1.md' | prompt Profiler |

### `dyg_run.py`

Chạy hệ extra trên TimeQA hard của DyG-RAG (Question.json, 2.613 câu) và chấm bằng Evaluator của họ (docs/eval/17 mục 37). Đường ống = cấu hình chốt:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--tag` | — | nhãn của lần chạy, dùng đặt tên thư mục/file kết quả |
| `--n` | 0 | 0 = cả 2.613 câu; >0 = mẫu ngẫu nhiên (seed 1) |
| `--collection` | 'tam_chunks_extra_dygtest' | tên collection Qdrant |
| `--profile` | 'surplus_gpt_4o_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--prompt` | 'src/tam/llm/prompts/answer_extra_m1.md' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--profiler-prompt` | 'src/tam/llm/prompts/profiler_extra_m1.md' | prompt Profiler |
| `--k` | 20 | số kết quả lấy (top-K) |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |

### `ingest_extra.py`

Nạp một bộ trang vào Qdrant bằng prompt `extra` (GPT-4o-mini qua Surplus), cho bộ so sánh DyG-RAG (docs/eval/17 mục 36). Khác `scripts/m1_temporal/ingest.py`:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--subset` | — | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--collection` | — | tên collection Qdrant |
| `--profile` | 'surplus_gpt_4o_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--cache` | 'ingest_extra_c80' | thư mục con cache LLM trong `data/llm_cache/` (đổi khi đổi prompt/thinking) |
| `--embed` | 'bge_m3' | profile dense (embedding.profiles.dense) |
| `--dry-run` | — | chỉ gọi LLM (điền cache), không embed, không ghi Qdrant (cờ bật/tắt) |
| `--recreate` | — |  (cờ bật/tắt) |
| `--shard` | '0/1' | i/n: chỉ nạp các trang thứ i, i+n, ... (n tiến trình song song, mỗi cái cache riêng); "all/n": một tiến trình chạy lần lượt cả n shard (đọc cache của từng shard, dùng sau --dry-run) |
| `--limit-pages` | None | giới hạn số trang |
