# Quy hoạch dữ liệu (file tham chiếu duy nhất), cập nhật 2026-11-29

## 0. Dữ liệu không nằm trong git: tải từ Hugging Face

Từ commit `d163fc9` (2026-11-29) thư mục `dataset/` **bị ignore và không còn được git theo dõi** (lịch sử cũ vẫn giữ bản đã đẩy trước đó). Clone repo từ GitHub chỉ có mã, doc và cấu hình; muốn chạy lại hoặc đọc kết quả phải tải dữ liệu về đúng chỗ:

| Bộ | Quyền | Nội dung | Đặt vào |
|---|---|---|---|
| `<tài khoản>/tam-bench` (**dự kiến**) | công khai sau khi kiểm giấy phép Wikipedia/TimeQA | dữ liệu đã quy hoạch: câu hỏi Cơ chế 1, 2, 3 và gold, chunk nguồn, nhãn thời gian chunk, gold timeline, graph, bản quá khứ giả lập, văn bản gốc `full_dataset` | `dataset/` (cả `organized/`, `eval/`, `full_dataset/`) |
| `<tài khoản>/tam-runs` (**dự kiến**, private) | private cho tới khi nộp | kết quả từng câu, dấu vết agent, `llm_calls`, judge thô, cấu hình và bản chụp prompt của các lượt chuẩn | `dataset/organized/results/` (kết quả) và `runs/` (dấu vết, ngoài git) |

Tải bằng `huggingface_hub`:
```
pip install huggingface_hub
huggingface-cli login            # chỉ bộ private
huggingface-cli download <tài khoản>/tam-bench --repo-type dataset --local-dir dataset
huggingface-cli download <tài khoản>/tam-runs  --repo-type dataset --local-dir runs
```
**Trạng thái:** hai bộ này **chưa được đăng** (chưa có tên và đường dẫn thật). Cho tới khi đăng, dữ liệu chỉ có trên máy tác giả (`dataset/`, `output/`, `local/`) và trong lịch sử git cũ. Cập nhật tên thật vào mục này khi đăng.

Dữ liệu cần dựng lại từ nguồn khác (không nằm trong hai bộ): cache LLM (`data/llm_cache`), model embedding và reranker (`data/model`, tải bằng `local/scripts/dl_rerankers.py` và fastembed), Qdrant (nạp từ `source/<tập>/chunks` + `vector/` bằng `scripts/m1_temporal/ingest.py`), Neo4j (nạp từ `graph/<tập>/nodes`).

Thay cho bản đồ cũ `11_DATA_MAP.md` (giữ làm lịch sử, ghi hiện trạng 2026-11-18). Tra ở đây trước: dữ liệu nào nằm đâu, cái nào là **bản chuẩn**, cái nào là đợt cũ.

## 1. Quy tắc "bản chuẩn"

- **Kết quả Cơ chế 1 chuẩn = kết quả của prompt cuối `m1_v4`** (top-5, `time_mode=range`, `decay_from=end`, judge `judge_m1`, GLM-5.3). Các phiên bản prompt/tham số khác (`m1_v1..v6`, các lượt tune, thử Z.ai, thử judge) là đợt cũ, không dùng để báo cáo.
- `scripts/organize/organize_results.py` xuất bản chuẩn và **kiểm trường `prompt` của từng thư mục chạy** (`metrics.json` / `run_meta.json`); `manifest.json` ghi thư mục nào đã dùng. Đợt này cả 3 tập × 15 hệ đều `m1_v4` (0 thư mục khác prompt). `answer_m1.md`, `agent_m1.md` hiện tại giống `archive/*_m1_v4.md`; judge dùng `judge_m1.md` hiện tại (sửa 2026-11-26 00:21, trước mọi lần chấm của `tune` 595, `valid`, `test_clean`).
- **Cấu hình truy xuất thật** không đọc được từ `config.resolved.yaml` (không ghi cờ dòng lệnh); đã đối chiếu với lệnh gọi trong `local/scripts/run_{rest2,valid,test}.py` và `pm_retrieval.py`: mọi hệ `range` + `end`, top-5 (P1 là dense, không dùng thời gian).
- Không xóa `output/`; đợt cũ giữ nguyên chỗ (người dùng chốt 2026-11-29: không chuyển archive; copy quá lớn, nhiều doc và script trỏ đường dẫn cũ), chỉ được **đánh dấu** ở mục 3.

## 2. Bản chuẩn nằm đâu (`dataset/organized/`; không còn trong git, xem mục 0)

| Loại | Vị trí | Ghi chú |
|---|---|---|
| Trang theo tập | `pages_{tune,valid,test_clean}.txt` | 203 / 167 / 186 trang |
| Văn bản gốc, chunk (đầu vào ingest) | `source/<tập>/{text,chunks}/` | |
| Nhãn thời gian chunk (kết quả LLM profile/ingest cho vector) | `vector/<tập>/chunks.jsonl` | payload Qdrant, không có vector; 5.995 / 5.063 / 5.682 chunk |
| Gold timeline | `timeline_gold/<tập>/` | |
| Graph (mốc ingest 10b, verdict, nút sau gộp) | `graph/<tập>/{ingest_10b,verdicts,nodes}/` | nạp vào Neo4j từ `nodes` |
| Câu hỏi Cơ chế 1 | `questions/mech1/<tập>/` | tập đầy đủ `*_subset.json` (595 / 399 / 400) + các phần đã dùng khi chạy: `valid/part1..4`, `test_clean/part1..4`, `tune/{tune100,tune100c,rest_part1..4}`; `_real/`, `_probe/` là bộ phụ |
| Câu hỏi Cơ chế 2 (timeline, v9) | `questions/mech2/` | |
| Câu hỏi Cơ chế 3 + bản quá khứ giả lập | `questions/mech3/`, `past/`, `m3_state*` | |
| **Kết quả đo Cơ chế 1** (15 hệ × 3 tập, từng câu) | `results/<tập>/<hệ>.jsonl`, `manifest.json`, `summary.md` | mới, xem `results/README.md` |
| **Kết quả đo Cơ chế 2, 3** (từng câu) | `results/mech2/<tập>/<hệ>.jsonl`, `results/mech3/<tập>/<bước>.jsonl` | `scripts/organize/organize_results_m23.py`; mô tả ở `results/README.md` |
| **Kiểm judge bằng đọc tay** (100 câu) | `results/judge_check/` | `check100.md` để người chấm; `opencode_vs_surplus_10/` |

Đã đối chiếu tự động: EM, strict, lenient của cả 45 ô (15 hệ × 3 tập) khớp bảng ở `docs/eval/14`, `15`, `16`; các phần câu hỏi (`part*`, `tune100*`, `rest_part*`) ghép lại đúng bằng tập đầy đủ, không trùng.

## 3. Đợt cũ / thử nghiệm: để nguyên chỗ, không dùng cho báo cáo

| Cái gì | Ở đâu | Lý do để nguyên |
|---|---|---|
| Mọi lượt chạy `output/<ngày_giờ>/` (~5.800 thư mục, 17 GB), kể cả lượt thử, dừng dở | `output/` | doc 14, 15, 16 trỏ tên thư mục; bản chuẩn liệt ở `results/<tập>/manifest.json` |
| Cache LLM: lượt tune prompt (`ds_*_m1_v1..v6`, `ds_agent_tune50_*`, `ds_pm_*`...), cache `xjudge_*` | `data/llm_cache/` (243 MB) | khóa cache không gồm tham số, cần cache riêng; giữ để chạy lại trúng cache |
| Thử nghiệm ingest/graph: 73 thư mục `out_p*` ngoài `out_p10b_ds_{T,VN,TC}` (bản chuẩn của ba tập, đã tracked) | `dataset/eval/timeline_pilot/outline_trial/` | doc 10, pending 02 trỏ tới |
| Kết quả vòng đầu (EM, replay, rangegrid, probe...) | `dataset/eval/results_*.csv`, `local/results/*.tsv` | doc 04, 05, 07, 09, 12 trỏ tới |
| Log từng lượt chạy | `local/logs/` (796 MB) | trạng thái và log điều phối |
| Neo4j: `data/neo4j` (chính, cổng 7687), `neo4j_m3` (7688, Cơ chế 3), `neo4j_old` (7689), `neo4j_dr` (7690), `neo4j_wr` | `data/` | `neo4j_wr` không có container và không được doc nào nhắc (không dùng, giữ nguyên chỗ). `docker/neo4j/neo4j_data` (2,2 MB) là mount của `docker-compose.yml`, khác `data/neo4j` đang chạy |

## 4. Tái tạo

- Kết quả: `python scripts/organize/organize_results.py [valid|test_clean|tune]` (ghi đè, không gọi LLM; cần `local/logs/` và `output/` còn nguyên).
- Gom dữ liệu nguồn/graph/câu hỏi: `python scripts/organize/organize_data.py`.
- Sao lưu Qdrant, Neo4j, cache: `~/backups_tam/2026-11-25/` (xem `docs/planning/03` mục 9).

## 5. Việc còn mở

- **Dấu vết lượt chạy (`runs/`, ngoài git, bộ `tam-runs`):** đã gom cả ba cơ chế (~160 MB nén): Cơ chế 1 `scripts/organize/organize_runs.py` (49 MB: profile, ingest, đáp án, truy xuất, dấu vết agent, `llm_calls`, judge thô, prompt và script chụp), Cơ chế 2 và 3 `scripts/organize/organize_runs_m23.py` (41 MB và 70 MB). Mục lục và danh sách lượt chuẩn: `runs/README.md`. Quy ước: chỉ **ghi lại dữ liệu đã sinh**, không đồng bộ model giữa các lượt (bản quá khứ giả lập của Cơ chế 3 do `hy4-flash-free` sinh). Đã quét khóa API và tên cá nhân: không có. Kết quả chấm từng câu của Cơ chế 2, 3: xem dưới.
- **Kết quả chấm từng câu Cơ chế 2, 3** (`scripts/organize/organize_results_m23.py` → `dataset/organized/results/mech2`, `mech3`): đã xuất, không gọi LLM; mọi ô khớp `local/m3/final_mech3.py` và `docs/eval/12`. Mô tả cột ở `results/README.md`.
- **Token vào / cache / ra từng câu** nằm trong `results/` của cả ba cơ chế, **để trống ở dòng trúng cache cục bộ** (không điền token của lần chạy gốc), nên tổng thấp hơn doc 15, 16 mục 3 (các bảng đó cộng cả token phát lại): số cụ thể ở `results/README.md`. Judge không có token theo câu.

## 6. Bộ ngoài (`dataset/external/`, gitignore; thêm 2026-12-08)

| Thư mục | Bộ | Dùng cho | Nội dung |
|---|---|---|---|
| `dataset/external/dyg_rag/` | DyG-RAG (TimeQA, TempReason, ComplexTR) | M1 extra | Câu hỏi, kho trang của bài DyG-RAG (so với Qwen2.5-14B, 2.613 câu `test.hard`) |
| `dataset/external/ect_qa/` | ECT-QA (TG-RAG) | M2 extra | `data/old` 384 transcript (2020–2023), `data/new` 96 (2024), `questions/{local,global}_questions_{old,new}.json`; 38 MB |
| `dataset/external/versionqa/software/` | VersionQA-Software (VersionRAG, arXiv 2510.08109) | M3 extra | `corpus` (882 file: 313 docs + 569 changelog, 40 tài liệu, 10 bộ changelog, 16 category), `chunks`, `evaluation/evaluation_set.csv` (869 câu, 6 nhóm), `gold_audit` (120 câu, 60 software); `LICENSES.md`, `SOURCES.md`; 30 MB |

Kho dựng từ bộ ngoài (không nằm trong `dataset/`, gitignore): Qdrant `versionqa_docs_extra_m3` (3.260 điểm) và `versionqa_changelog_extra_m3` (38.633), Neo4j `tam-neo4j-versionqa` (bolt 7688, thư mục `local/neo4j_versionqa`), `local/ect_text/{t3,t4}/` (kho text cho agent chỉ text M2 extra, dựng từ `cleaned_content`). Kết quả chạy: `local/versionqa/<tên lượt>/` (agent A, B, C, ablation bỏ Change, pipeline) và `local/ect_run/agent_text_{t3,t4}/`; cache LLM ở `data/llm_cache/<việc>/`. Bảng độ phủ ablation: `docs/eval/18_ABLATION_COVERAGE.md`.
