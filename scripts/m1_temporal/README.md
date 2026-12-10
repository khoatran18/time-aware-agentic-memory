# `scripts/m1_temporal/`: M1 (Temporal Retrieval, TimeQA)

Nạp bộ con vào Qdrant, chạy Profiler và truy xuất, sinh và chấm câu trả lời, tổng hợp bảng kết quả, agent search kiểu A. Chạy từ gốc repo: `python scripts/m1_temporal/<file>.py`. Script gọi LLM phải đi qua cache, thinking tắt (xem CLAUDE.md).

## Mục lục

| File | Việc làm |
|---|---|
| `build_text_corpus.py` | Dựng kho text thuần cho agent search kiểu A (docs/planning/02_AGENT_SEARCH_BASELINE.md). Không gọi LLM, không nạp kho. |
| `evaluate.py` | Chạy retrieval Cơ chế 1 trên bộ con và ghi metrics.json, predictions.jsonl vào output/<timestamp>/. |
| `funnel_real.py` | Phân loại câu theo chỗ rớt của chunk đúng (phễu) cho vài cấu hình chính của một bộ, ghi CSV để vẽ `funnel.svg`. |
| `generate_answers.py` | Sinh câu trả lời ngắn từ kết quả truy xuất của một lần chạy evaluate.py rồi chấm EM/F1. |
| `infer_neighbor_time.py` | Tạo collection mới từ collection nguồn, thêm mốc thời gian suy từ chunk liền kề (decisions/07 đề xuất 11). Không gọi LLM, không nhúng lại. |
| `ingest.py` | Nạp bộ con (mặc định: local) vào kho time-aware: chunk -> LLM gán mốc thời gian -> Qdrant. |
| `ingestion_report.py` | So sánh chất lượng ingestion của một hoặc nhiều lần chạy (thư mục output/<timestamp>/) và, nếu có, đánh giá Profiler. |
| `judge_answers.py` | Chấm lại câu trả lời bằng LLM judge (schema có lý do). Chạy thử: |
| `plot_results.py` | Vẽ hai biểu đồ SVG cho `docs/eval/04_TEST_RESULTS.md` từ `dataset/eval/results_local.csv` (không cần thư viện vẽ). |
| `profile_eval.py` | Chạy Profiler (Time Extractor) trên các câu hỏi của bộ con, ghi output/<timestamp>/profiler.jsonl. Chỉ gọi LLM, không cần Qdrant. |
| `run_agent_search.py` | Chạy agent search kiểu A (kho text thuần, `data/text_corpus`) trên một bộ con câu hỏi TimeQA. GỌI LLM THẬT (role `agent`). |
| `score_agent_runs.py` | Chấm các lần chạy agent search ĐÃ CÓ (không gọi LLM): đọc output/<run>/results.jsonl và agent_calls.jsonl. |
| `summarize_runs.py` | Gom `metrics.json` của nhiều lần `evaluate.py` thành một bảng: CSV (dữ liệu) và bảng markdown xếp hạng theo `mrr`. |

## Tùy chọn từng script

### `build_text_corpus.py`

Dựng kho text thuần cho agent search kiểu A (docs/planning/02_AGENT_SEARCH_BASELINE.md). Không gọi LLM, không nạp kho.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--pages` | str(ROOT / 'dataset/full_dataset/pages.jsonl') | danh sách trang |
| `--eval-dir` | str(ROOT / 'dataset/eval') | thư mục kết quả đánh giá |
| `--out` | str(ROOT / 'data/text_corpus') | đường dẫn file hoặc thư mục kết quả |
| `--index` | str(ROOT / 'data/text_corpus.index.json') | file chỉ mục |

### `evaluate.py`

Chạy retrieval Cơ chế 1 trên bộ con và ghi metrics.json, predictions.jsonl vào output/<timestamp>/.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--collection` | — | tên collection Qdrant; mặc định: tên trong config với bộ local, <tên>_<subset> với bộ khác |
| `--subset` | 'local' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--mode` | 'oracle' |  (chọn: ['oracle', 'e2e']) |
| `--profiler` | — | profiler.jsonl (bắt buộc với e2e; với oracle thì dùng semantic_query của nó) |
| `--extractions` | — | extractions.jsonl của lần nạp hiện tại, để biết chunk đáp án nào còn sống |
| `--facets` | 'none' | domain của Profiler: domain = lọc cứng, boost = cộng điểm W3 (cần --w3 > 0); chỉ e2e (chọn: ['none', 'domain', 'boost']) |
| `--w2` | — | ghi đè retrieval.w2 (trọng số điểm thời gian); w1 = 1 - w2 |
| `--no-temporal` | — | W1=1, W2=0: bỏ điểm thời gian (cờ bật/tắt) |
| `--method` | 'temporal' | temporal = Cơ chế 1; dense / bm25 / hybrid = baseline plain RAG (không lọc, không điểm thời gian) (chọn: ['temporal', *METHODS]) |
| `--t-unknown` | — | bật nhánh chunk không mốc với điểm thời gian cố định này (kho phải nạp bằng --keep-undated) |
| `--w3` | — | ghi đè retrieval.w3 (trọng số Domain_Match) |
| `--end-mode` | — | ghi đè retrieval.end_mode: stored (C) / open (A) / decay (B) / unknown_decay (chỉ unknown giảm dần, ongoing giữ 1.0) (chọn: list(END_MODES)) |
| `--open-decay` | — | ghi đè retrieval.open_decay (với --end-mode decay hoặc unknown_decay) |
| `--sparse-weight` | — | ghi đè retrieval.sparse_weight: trọng số BM25 trong RRF (1 = thường, 0 = bỏ BM25, chỉ dense) |
| `--decay-from` | — | ghi đè retrieval.decay_from: mốc tính khoảng cách của chunk đã hết hạn (TH2): start (mặc định) / end (chọn: list(DECAY_FROMS)) |
| `--time-mode` | — | ghi đè retrieval.time_mode: point (mặc định, một điểm t_req) / range (khoảng [t_req, t_end], cần profiler.jsonl chạy bằng profile_eval.py --ranges) (chọn: list(TIME_MODES)) |
| `--overlap` | — | ghi đè retrieval.overlap (chỉ với --time-mode range): binary / coverage (độ phủ /C ∩ Q/ / /Q/) (chọn: list(OVERLAPS)) |
| `--neighbors` | — | ghi đè retrieval.neighbor_window: số chunk liền kề mỗi phía lấy làm ngữ cảnh |
| `--page-expand` | — | ghi đè retrieval.page_expand: none / time (chunk cùng trang còn hợp lệ theo thời gian) / page (cùng trang, không lọc thời gian; đối chứng) (chọn: list(PAGE_EXPANDS)) |
| `--page-top` | — | ghi đè retrieval.page_top: số trang (xếp theo Top-K) được mở rộng |
| `--page-per` | — | ghi đè retrieval.page_per: số chunk thêm tối đa mỗi trang |
| `--rerank` | — | bật cross-encoder rerank (decisions/07 đề xuất 4): tên model fastembed, vd Xenova/ms-marco-MiniLM-L-6-v2 |
| `--rerank-top` | — | ghi đè retrieval.rerank_top: số ứng viên đầu được chấm lại |
| `--rerank-mode` | — | ghi đè retrieval.rerank_mode: replace / mix (chọn: list(RERANK_MODES)) |
| `--rerank-alpha` | — | ghi đè retrieval.rerank_alpha (chỉ mix): trọng số Semantic cũ |
| `--rerank-pool` | — | ghi đè retrieval.rerank_pool: nhóm được chấm lại theo final / semantic (chọn: list(RERANK_POOLS)) |
| `--rerank-norm` | — | ghi đè retrieval.rerank_norm: cách chuẩn hóa điểm cross-encoder (mặc định minmax) (chọn: list(RERANK_NORMS)) |
| `--rerank-no-temporal` | — | sau khi cross-encoder chấm, xếp nhóm chỉ theo điểm cross-encoder (không cộng Temporal lần hai) (cờ bật/tắt) |
| `--rerank-time` | — | ghép khoảng hiệu lực của chunk vào văn bản đưa cho cross-encoder (cờ bật/tắt) |
| `--inferred-factor` | — | ghi đè retrieval.inferred_factor: hệ số (0,1] cho điểm thời gian của chunk có mốc suy luận |
| `--decay-lambda` | — | ghi đè retrieval.decay_lambda: tốc độ giảm điểm thời gian theo khoảng cách (năm) |
| `--top-n` | — | ghi đè retrieval.top_n: số ứng viên lấy từ VectorDB trước khi chấm lại |
| `--no-score-cache` | — | tắt rerank_score_cache (đo thời gian rerank thật, không trúng cache điểm) (cờ bật/tắt) |
| `--top-k` | — | ghi đè retrieval.top_k: số chunk trả về (Plain RAG cũng dùng; để vẽ đường cong ngữ cảnh) |
| `--level` | 'hard' |  (chọn: ['hard', 'easy']) |

### `funnel_real.py`

Phân loại câu theo chỗ rớt của chunk đúng (phễu) cho vài cấu hình chính của một bộ, ghi CSV để vẽ `funnel.svg`.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `runs` | — | các lần chạy (đối số vị trí) |
| `--subset` | 'real' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--extractions` | — | file extractions.jsonl của lần nạp |
| `--out` | — | đường dẫn file hoặc thư mục kết quả |

### `generate_answers.py`

Sinh câu trả lời ngắn từ kết quả truy xuất của một lần chạy evaluate.py rồi chấm EM/F1.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--run` | — | thư mục output của lần chạy evaluate.py (có predictions.jsonl) |
| `--subset` | — | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--collection` | '' | tên collection Qdrant (mặc định theo --subset; vd tune_base dùng tam_chunks_dev_tune) |
| `--prompt` | 'v1' |  (chọn: ['v1', 'v2', 'v3', 'v4', 'm1', 'm1_v1', 'm1_v2', 'm1_v3', 'm1_v4', 'm1_v5', 'm1_v6']) |
| `--profile` | 'google_35' | profile LLM trong config (llm.profiles) |
| `--top-k` | 15 | số chunk đưa vào ngữ cảnh mỗi câu |
| `--batch` | 4 | số câu mỗi request |
| `--sample` | 0 | >0: chỉ n câu, chia đều theo domain (seed cố định) |
| `--seed` | 0 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--limit` | 0 | >0: chỉ n câu đầu (thử nhanh) |
| `--ids-file` | '' | tệp JSON danh sách id: chỉ chạy các câu này (chạy bù câu còn thiếu) |
| `--workers` | 4 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--rpm` | 12.0 | tổng số request mỗi phút (hạn mức Gemini 15) |
| `--max-bad` | 3 | dừng khi có chừng này lô sai định dạng |
| `--label` | '' | tên hệ thống ghi vào kết quả |
| `--cache-dir` | str(ROOT / 'data' / 'llm_cache') | thư mục chứa cache.sqlite của lần gọi LLM; mỗi lần chạy nên dùng thư mục riêng (khóa cache không chứa extra_body) |

### `infer_neighbor_time.py`

Tạo collection mới từ collection nguồn, thêm mốc thời gian suy từ chunk liền kề (decisions/07 đề xuất 11). Không gọi LLM, không nhúng lại.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--source` | — | collection/nguồn đọc |
| `--target` | — | collection/đích ghi |
| `--extractions` | — | file extractions.jsonl của lần nạp |
| `--start-rule` | 'none' |  (chọn: START_RULES) |
| `--end-rule` | 'none' |  (chọn: END_RULES) |
| `--max-gap-years` | None | bỏ suy `end` nếu chunk dated kế tiếp cách quá số năm này |
| `--cap-years` | 10.0 | với start-rule prev_end_cap: chỉ lấy end của chunk trước nếu khoảng của nó <= số năm này |

### `ingest.py`

Nạp bộ con (mặc định: local) vào kho time-aware: chunk -> LLM gán mốc thời gian -> Qdrant.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--collection` | — | tên collection Qdrant; mặc định: tên trong config với bộ local, <tên>_<subset> với bộ khác |
| `--subset` | 'local' | đọc dataset/eval/<subset>_subset.json |
| `--dry-run` | — | chỉ gọi LLM và ghi extractions.jsonl, không ghi Qdrant (cờ bật/tắt) |
| `--recreate` | — | xóa và tạo lại collection trước khi nạp (cờ bật/tắt) |
| `--no-cache` | — | không dùng cache LLM (cờ bật/tắt) |
| `--refresh-cache` | — | bỏ qua cache cũ, gọi lại LLM và ghi đè (cờ bật/tắt) |
| `--keep-undated` | — | giữ chunk không có mốc nhưng có nội dung (start_time rỗng); dùng với retrieval.t_unknown, xem decisions/04 (cờ bật/tắt) |
| `--prompt-version` | 'v1' | phiên bản prompt ingestion_time (v1 mặc định; v2: decisions/03). Nên dùng --collection riêng để không đè kho cũ |
| `--limit-pages` | None | chỉ nạp N trang đầu (để thử nhanh) |

### `ingestion_report.py`

So sánh chất lượng ingestion của một hoặc nhiều lần chạy (thư mục output/<timestamp>/) và, nếu có, đánh giá Profiler.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `runs` | — | thư mục output/<timestamp> có extractions.jsonl; đặt tên bằng tên=thư_mục |
| `--subset` | 'local' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--profiler` | — | profiler.jsonl để đánh giá Profiler so với nhãn chunk của lần chạy cuối |
| `--out` | — | ghi toàn bộ kết quả ra file JSON này |

### `judge_answers.py`

Chấm lại câu trả lời bằng LLM judge (schema có lý do). Chạy thử:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--run` | — | thư mục có answers.jsonl (đầu ra generate_answers.py) |
| `--subset` | 'tune100' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--collection` | 'tam_chunks_dev_tune' | tên collection Qdrant |
| `--ids-file` | '' | file chứa danh sách id |
| `--limit` | 0 | chỉ chạy N phần tử đầu (thử nhanh) |
| `--profile` | 'opencode_glm_5_3' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--prompt` | 'judge_m1' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--workers` | 4 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--cache-dir` | — | thư mục cache LLM |

### `plot_results.py`

Vẽ hai biểu đồ SVG cho `docs/eval/04_TEST_RESULTS.md` từ `dataset/eval/results_local.csv` (không cần thư viện vẽ).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--csv` | str(ROOT / 'dataset' / 'eval' / 'results_local.csv') | file CSV đầu ra |
| `--out` | str(ROOT / 'docs' / 'eval' / 'figures') | đường dẫn file hoặc thư mục kết quả |
| `--compare-with` | — | CSV của bộ local khi --csv là bộ thật: vẽ thêm compare_mrr.svg, compare_hit5.svg (x = local, y = bộ thật) |
| `--funnel` | — | CSV từ scripts/m1_temporal/funnel_real.py: vẽ thêm funnel.svg |

### `profile_eval.py`

Chạy Profiler (Time Extractor) trên các câu hỏi của bộ con, ghi output/<timestamp>/profiler.jsonl. Chỉ gọi LLM, không cần Qdrant.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--subset` | 'local' | bộ con câu hỏi (local, real, tune, valid, test_clean…) |
| `--level` | 'hard' | mức câu hỏi dùng để profile (chọn: ['hard', 'easy']) |
| `--ranges` | — | dùng RangeProfiler: ghi khoảng [t_req = qs, t_end = qe] kèm t_start/t_end thô và bound (decisions/07 đề xuất 1) (cờ bật/tắt) |
| `--before-lower` | 'point' | với --ranges: cận dưới của "before X": point (qs = qe = X) hoặc min (mở về 0001-01-01) (chọn: ['point', 'min']) |
| `--workers` | 1 | số luồng (chỉ với --ranges); >1 thì mỗi luồng có cache SQLite riêng và dùng chung lịch --rpm; mặc định 1 = chạy tuần tự như cũ |
| `--rpm` | 13.0 | với --workers > 1: số request LLM tối đa mỗi phút (hạn mức Gemini miễn phí 15) |
| `--no-cache` | — | không dùng cache LLM (cờ bật/tắt) |
| `--refresh-cache` | — | bỏ qua cache cũ, gọi lại LLM và ghi đè (cờ bật/tắt) |

### `run_agent_search.py`

Chạy agent search kiểu A (kho text thuần, `data/text_corpus`) trên một bộ con câu hỏi TimeQA. GỌI LLM THẬT (role `agent`).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--llm-profile` | rỗng | profile LLM trong `configs/config.dev.yaml` thay cho vai trò `agent` (ví dụ `surplus_deepseek_flash`); nên đặt `--cache-dir` riêng |
| `--subset` | str(ROOT / 'dataset/eval/tune_base_subset.json') | bộ con có `cases` (mỗi case: idx, page_id, question_hard, targets, gold_chunk_ids) |
| `--corpus` | str(ROOT / 'data/text_corpus') | đường dẫn kho văn bản |
| `--events-cap` | 50 | trần số mốc mỗi lần gọi timeline (mặc định 50) |
| `--compact-timeline` | — | dòng timeline gọn: bỏ phase/track/kind/tier, chunk id rút còn #n (cờ bật/tắt) |
| `--source-hint` | — | timeline: mô tả công cụ nói mỗi dòng có chunk nguồn mà read_chunk đọc được (cờ bật/tắt) |
| `--track-hint` | — | timeline: tiêu đề nêu số sự kiện mỗi track, mô tả công cụ nhắc lọc theo track (cờ bật/tắt) |
| `--normalize-page-names` | — | timeline: chuẩn hóa tên trang theo luật đặt tên của graph (cờ bật/tắt) |
| `--max-neighbors` | 5 | trần `neighbors` của read_chunk (mặc định 5) |
| `--kind` | 'A' | A = text thuần (grep/read_page); B = kho Qdrant (vector_search/read_chunk); C = B + text (đủ text, vector, và graph nếu thêm --graph) (chọn: ['A', 'B', 'C']) |
| `--collection` | '' | kiểu B: tên collection Qdrant; mặc định tam_chunks_dev_<split> theo split của các câu hỏi |
| `--k-cap` | 50 | kiểu B: trần cứng của k trong vector_search |
| `--graph` | — | kiểu B: thêm công cụ graph (timeline, events_of_chunk) trên Neo4j; graph hiện chỉ có 35 trang (cờ bật/tắt) |
| `--pages-file` | '' | file một tên trang (đã chuẩn hóa) mỗi dòng: text và graph chỉ thấy các trang này (cơ chế 3); mặc định không lọc |
| `--neo4j-url` | '' | kiểu B --graph: bolt URL thay cho graph_store.url của config (vd bolt://127.0.0.1:7688 cho Neo4j m3) |
| `--graph-only` | — | chỉ giữ công cụ graph (timeline, events_of_chunk) và list_pages (chỉ tên trang): câu trả lời chỉ phụ thuộc nút graph (đo trạng thái cơ chế 3); dùng --cache-dir riêng (cờ bật/tắt) |
| `--show-state` | — | graph: ẩn sự kiện invalidated_at, ghi (ended ...) cho sự kiện có end_time (cơ chế 3) (cờ bật/tắt) |
| `--temporal-mode` | 'range' | với --temporal-search (mặc định `range`, chốt 2026-11-25): legacy = một `t_req` (cuối kỳ), retriever range (bản đo đầu tiên của A4); point = `t_req` là ĐẦU khoảng, retriever point; range = agent nêu `t_start`, `t_end`; choice = `t_req` + `t_end` tùy chọn, agent tự quyết (chọn: ['legacy', 'point', 'range', 'choice']) |
| `--temporal-search` | — | kiểu B/C: thêm công cụ `temporal_search` (nguyên pipeline Cơ chế 1, cấu hình X, cross-encoder bge-v2-m3) cạnh `vector_search`; dùng --cache-dir riêng (cờ bật/tắt) |
| `--hide-time` | — | kiểu B: ẩn khoảng hiệu lực của chunk khỏi kết quả (agent chỉ dựa vào văn bản) (cờ bật/tắt) |
| `--n` | 1 | số câu lấy ngẫu nhiên |
| `--seed` | 1 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--per-type` | 0 | >0: lấy ngần này câu mỗi `type` (bộ v9), thay cho --n; --n lớn hơn tổng số câu thì lấy hết |
| `--question-field` | 'question_hard' | trường chứa câu hỏi |
| `--t-now` | '2026-11-03' | ngày hiện tại đưa vào prompt (như bộ test T_now ở docs/weekly_reports/week_6) |
| `--max-steps` | 5 | số lần gọi LLM tối đa mỗi câu |
| `--max-tokens` | 200000 | giới hạn token đầu ra |
| `--prompt` | 'v2' | phiên bản prompt: v1 = trung tính (P0), v2 = có hướng dẫn suy luận thời gian (P1) |
| `--no-cache` | — | không dùng cache lần gọi LLM (mặc định: tra rồi ghi vào --cache-dir) (cờ bật/tắt) |
| `--cache-dir` | str(ROOT / 'data/llm_cache/agent') | thư mục cache riêng của agent (cache.sqlite), tách khỏi data/llm_cache/cache.sqlite của pipeline |
| `--repeat-id` | '0' | đưa vào khóa cache: cùng số thì tái dùng kết quả, khác số thì gọi mới (dùng khi lặp để đo dao động) |
| `--refresh-cache` | — | bỏ qua mục đã có và ghi đè bằng lần gọi mới (cờ bật/tắt) |
| `--workers` | 1 | số câu chạy song song (mỗi câu một luồng, một mã phiên riêng) |
| `--no-budget-notice` | — | tắt báo số lượt còn lại và ép trả lời ở lượt cuối (cờ bật/tắt) |
| `--pick` | '' | chỉ chạy các câu này, theo số thứ tự 1-based trong mẫu --n/--seed (vd 12,15,16,18,19) |
| `--no-thinking` | — | tắt chế độ suy luận (extra_body thinking disabled); cache chuyển sang data/llm_cache/agent_nothink/ nếu --cache-dir để mặc định, vì khóa cache không chứa cờ này (cờ bật/tắt) |
| `--no-stream` | — | gọi thường, không streaming (mất TTFT và TPOT) (cờ bật/tắt) |
| `--log-prompts` | 'full' |  (chọn: ['full', 'delta', 'off']) |

### `score_agent_runs.py`

Chấm các lần chạy agent search ĐÃ CÓ (không gọi LLM): đọc output/<run>/results.jsonl và agent_calls.jsonl.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `runs` | — | tên thư mục trong output/ |
| `--detail` | — | in từng câu không đúng (cờ bật/tắt) |

### `summarize_runs.py`

Gom `metrics.json` của nhiều lần `evaluate.py` thành một bảng: CSV (dữ liệu) và bảng markdown xếp hạng theo `mrr`.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `runs` | — | TSV: nhãn<TAB>thư mục output<TAB>mã thoát (tùy chọn) |
| `--csv` | — | ghi dữ liệu ra CSV này |
