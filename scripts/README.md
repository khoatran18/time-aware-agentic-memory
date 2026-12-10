# Quy hoạch `scripts/` (2026-12-08)

Chạy từ gốc repo: `python scripts/<nhóm>/<tên>.py`. Mỗi script tự thêm `src/` (và các nhóm lõi) vào `sys.path`; `ROOT = parents[2]`.

| Thư mục | Nội dung |
|---|---|
| `m1_temporal/` | M1 (TimeQA gốc): `ingest`, `profile_eval`, `evaluate`, `generate_answers`, `judge_answers`, `summarize_runs`, `funnel_real`, `plot_results`, `ingestion_report`, `infer_neighbor_time`, agent text kiểu A (`build_text_corpus`, `run_agent_search`, `score_agent_runs`) |
| `m2_timeline/` | M2 (timeline): `build_timeline_gold`, `make_v9_graph_subset`, `v9_eval/` (chấm v9, agent, chunk, cấu hình cố định) |
| `m3_update/` | M3 (cập nhật/xung đột, bản gốc): `m3_*` (pilot, diff, window/diff-replace, LLM update, chấm), `make_past*`, `validate_past_questions`, `regen_e_pilot` |
| `data_prep/` | Dựng/kiểm dữ liệu: `make_splits`, `make_eval_subset`, `extend_tune_with_real`, `build_clean_questions`, `audit_questions`, `crawl_wiki_revisions`, `analyze_revision_comments`, `measure_*`, `verify_timeqa_chunking` |
| `organize/` | Xuất bản chuẩn vào `dataset/organized/`, `runs/` (`organize_data`, `organize_results[_m23]`, `organize_runs[_m23]`) |
| `common/` | Dùng chung: `llm_stats` (tóm tắt `llm_calls.jsonl`) |
| `dyg_extra_m1/` | M1 extra (DyG-RAG: TimeQA, TempReason, ComplexTR) |
| `ect_extra_m2/` | M2 extra (ECT-QA, hai bộ t3/t4, agent có chỉ mục và agent chỉ text) |
| `versionqa_extra_m3/` | M3 extra (VersionQA-Software: ingest, `query_run` pipeline, `agent_run` A/B/C, ablation `--no-change`) |

Ba thư mục `*_extra_*` giữ mô hình riêng: mỗi bộ có `agent_run.py`, `answer_run.py`, `agent_tools.py`, `ect_cfg.py`… cùng tên nhưng độc lập, không import chéo ngoại trừ `ect_extra_m2/agent_run.py` dùng `dyg_extra_m1/answer_run`. Nhớ quy tắc cache/thinking trong `CLAUDE.md` trước khi chạy script gọi LLM.
