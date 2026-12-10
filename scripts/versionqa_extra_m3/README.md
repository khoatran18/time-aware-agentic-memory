# `scripts/versionqa_extra_m3/`: M3 extra (VersionQA-Software)

Ingest docs/changelog vào Qdrant + Neo4j, pipeline `query_run.py`, agent A/B/C `agent_run.py`, đo recall. Neo4j: `tam-neo4j-versionqa` (bolt 7688).

## Mục lục

| File | Việc làm |
|---|---|
| `agent_run.py` | Chạy agent M3 extra trên VersionQA-Software, chấm bằng judge v4 như pipeline (query_run.py). |
| `agent_tools.py` | Công cụ cho hai agent trên VersionQA-Software (M3 extra). Chỉ đọc. Agent A (`M3Tools`): |
| `build_registry.py` | Gom kết quả trích metadata theo (category, document) thành sổ Category -> Document -> phiên bản (không LLM). Đầu vào: local/versionqa/extract_metadata.jsonl (từ extract_metadata.py). Đầu ra: |
| `check_docs_run.py` | Kiểm một lần chạy ingest docs (không gọi LLM): so với bản tham chiếu (cùng tập tài liệu), recall note, chuỗi, link, node thiếu. |
| `corpus_meta.py` | Đọc lineage, doc_type, version của từng file VersionQA-Software bằng mã (không LLM). |
| `extract_metadata.py` | Trích category, document (title), version, doc_type của từng file VersionQA-Software bằng LLM, như bước attribute extraction của VersionRAG. |
| `ingest_changelog.py` | Ingest changelog của M3 mới (VersionQA-Software): mỗi file release notes của một phiên bản được LLM đọc trực tiếp, không so với phiên bản khác. - File ≤ --cap token: một lần gọi. File lớn hơn: |
| `ingest_docs.py` | Ingest docs của M3 mới (VersionQA-Software): theo thứ tự phiên bản của từng document, từ rỗng đến phiên bản cuối. - Phiên bản đầu: mỗi section là một node `op=add`, không gọi LLM. - Phiên bản sau: |
| `measure_recall.py` | Đo recall ingest M3 bằng đáp án của bộ câu hỏi (không gọi LLM). Với mỗi câu, lấy token đặc trưng của ĐÁP ÁN (CVE, #số, tên có dấu chấm/gạch dưới, `mã`). Tìm các file thô chứa ≥ 60% token (và ≥ 2 token): |
| `note_detail.py` | Viết lại `note` chi tiết cho node docs `modify` (VersionQA M3): mã tạo diff dòng giữa text node trước và node này, LLM liệt kê từng thay đổi một câu. Không đổi prompt ingest (`update_extra_m3` v4) và cache cũ; |
| `query_run.py` | Truy vấn, trả lời và chấm bộ câu hỏi VersionQA-Software (M3 mới), cùng khung với VersionRAG; chỉ phần dữ liệu đưa vào ngữ cảnh là của mình. Chép từ VersionRAG (jofulab/versionrag, MIT): |
| `sections.py` | Chia file thành section theo tiêu đề (mã, không LLM) và ghép section của hai phiên bản liên tiếp. Quy tắc (chốt 2026-12-05): bỏ dòng `Source:`/`Version:` đầu file; tiêu đề trong khối code không tính; |
| `trial_ingest.py` | Thử hai prompt ingest của M3 mới trên mẫu nhỏ (không ghi graph, chỉ ghi kết quả để đọc tay): --kind docs update_extra_m3: mỗi mẫu là một cặp phiên bản liên tiếp của một document docs; |
| `versionrag_utils.py` | Hàm chuẩn hóa metadata chép từ VersionRAG (jofulab/versionrag, src/versionrag/utils.py), giấy phép MIT, bản quyền "the VersionRAG authors". |

## Tùy chọn từng script

### `agent_run.py`

Chạy agent M3 extra trên VersionQA-Software, chấm bằng judge v4 như pipeline (query_run.py).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--agent` | — |  (chọn: ['a', 'b', 'c']) |
| `--eval` | 'dataset/external/versionqa/software/evaluation/evaluation_set.csv' | file bộ câu hỏi đánh giá |
| `--out-dir` | — | thư mục kết quả |
| `--set` | — | tune20 = mẫu 20 câu của pipeline (query_run --sample 20); tune50 = hợp của mẫu 20 và mẫu 30 câu (50 câu cũ của pipeline) (chọn: ['tune20', 'tune50', 'all']) |
| `--ids` | — | danh sách id câu |
| `--max-steps` | 5 | số bước tối đa của agent |
| `--workers` | 20 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 3 | số lần thử lại khi gọi LLM lỗi |
| `--no-judge` | — |  (cờ bật/tắt) |
| `--cache-tag` | '' | hậu tố tên cache để tách lần lấy mẫu |

### `agent_tools.py`

Công cụ cho hai agent trên VersionQA-Software (M3 extra). Chỉ đọc. Agent A (`M3Tools`):

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `build_registry.py`

Gom kết quả trích metadata theo (category, document) thành sổ Category -> Document -> phiên bản (không LLM). Đầu vào: local/versionqa/extract_metadata.jsonl (từ extract_metadata.py). Đầu ra:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--inp` | 'local/versionqa/extract_metadata.jsonl' | file đầu vào |
| `--out` | 'local/versionqa/registry.json' | đường dẫn file hoặc thư mục kết quả |

### `check_docs_run.py`

Kiểm một lần chạy ingest docs (không gọi LLM): so với bản tham chiếu (cùng tập tài liệu), recall note, chuỗi, link, node thiếu.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--new` | — | bản mới |
| `--ref` | — | lần chạy/bản tham chiếu để so |
| `--base` | 'local/versionqa/docs_ingest' | bản cơ sở để so |
| `--output` | — | file kết quả |

### `corpus_meta.py`

Đọc lineage, doc_type, version của từng file VersionQA-Software bằng mã (không LLM).

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--corpus` | 'dataset/external/versionqa/software/corpus' | đường dẫn kho văn bản |
| `--out` | 'local/versionqa/meta.jsonl' | đường dẫn file hoặc thư mục kết quả |

### `extract_metadata.py`

Trích category, document (title), version, doc_type của từng file VersionQA-Software bằng LLM, như bước attribute extraction của VersionRAG.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--corpus` | 'dataset/external/versionqa/software/corpus' | đường dẫn kho văn bản |
| `--meta` | 'local/versionqa/meta.jsonl' | file metadata |
| `--out` | 'local/versionqa/extract_metadata.jsonl' | đường dẫn file hoặc thư mục kết quả |
| `--prompt` | 'metadata_extract_extra_m3' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--profile` | PROFILE | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--cache` | 'surplus_gpt54mini_metadata_extract_m3' | thư mục con cache LLM trong `data/llm_cache/` (đổi khi đổi prompt/thinking) |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 4 | số lần thử lại khi gọi LLM lỗi |
| `--limit` | — | chỉ chạy N phần tử đầu (thử nhanh) |
| `--dry-run` | — |  (cờ bật/tắt) |

### `ingest_changelog.py`

Ingest changelog của M3 mới (VersionQA-Software): mỗi file release notes của một phiên bản được LLM đọc trực tiếp, không so với phiên bản khác. - File ≤ --cap token: một lần gọi. File lớn hơn:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--stage` | [] |  (chọn: ['llm', 'neo4j', 'qdrant']) |
| `--only` | — | chỉ chạy phần tử/bước này |
| `--dry-run` | — |  (cờ bật/tắt) |
| `--registry` | 'local/versionqa/registry.json' | đường dẫn sổ phiên bản `registry.json` |
| `--prompt` | 'changelog_extra_m3' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--profile` | 'surplus_gpt_5_4_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--cache` | 'surplus_gpt54mini_changelog_m3' | thư mục con cache LLM trong `data/llm_cache/` (đổi khi đổi prompt/thinking) |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 3 | số lần thử lại khi gọi LLM lỗi |
| `--cap` | CAP | trần số lượng |
| `--sample` | 0 | chỉ chạy N file mẫu của trial_ingest (vd 20) |
| `--neo4j-url` | D.NEO4J_URL | địa chỉ bolt của Neo4j |
| `--collection` | COLLECTION | tên collection Qdrant |
| `--embed-profile` | 'bge_m3' | profile embedding |
| `--max-seq-length` | 1536 | độ dài chuỗi tối đa khi nhúng |
| `--embed-batch` | 8 | kích thước batch khi nhúng |

### `ingest_docs.py`

Ingest docs của M3 mới (VersionQA-Software): theo thứ tự phiên bản của từng document, từ rỗng đến phiên bản cuối. - Phiên bản đầu: mỗi section là một node `op=add`, không gọi LLM. - Phiên bản sau:

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--stage` | [] |  (chọn: ['llm', 'neo4j', 'qdrant']) |
| `--only` | — | chỉ chạy phần tử/bước này |
| `--dry-run` | — |  (cờ bật/tắt) |
| `--registry` | 'local/versionqa/registry.json' | đường dẫn sổ phiên bản `registry.json` |
| `--prompt` | 'update_extra_m3' | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--profile` | 'surplus_gpt_5_4_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--cache` | 'surplus_gpt54mini_update_docs_m3' | thư mục con cache LLM trong `data/llm_cache/` (đổi khi đổi prompt/thinking) |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 3 | số lần thử lại khi gọi LLM lỗi |
| `--neo4j-url` | NEO4J_URL | địa chỉ bolt của Neo4j |
| `--collection` | COLLECTION | tên collection Qdrant |
| `--embed-profile` | 'bge_m3' | profile embedding |
| `--out-dir` | — | thư mục kết quả |
| `--max-seq-length` | 1536 | độ dài chuỗi tối đa khi nhúng |
| `--embed-batch` | 8 | kích thước batch khi nhúng |

### `measure_recall.py`

Đo recall ingest M3 bằng đáp án của bộ câu hỏi (không gọi LLM). Với mỗi câu, lấy token đặc trưng của ĐÁP ÁN (CVE, #số, tên có dấu chấm/gạch dưới, `mã`). Tìm các file thô chứa ≥ 60% token (và ≥ 2 token):

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `note_detail.py`

Viết lại `note` chi tiết cho node docs `modify` (VersionQA M3): mã tạo diff dòng giữa text node trước và node này, LLM liệt kê từng thay đổi một câu. Không đổi prompt ingest (`update_extra_m3` v4) và cache cũ;

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--nodes` | 'local/versionqa/docs_ingest/nodes.jsonl' | file/danh sách node |
| `--out` | 'local/versionqa/note_detail/pages20' | đường dẫn file hoặc thư mục kết quả |
| `--pages` | 20 | danh sách trang |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--dry-run` | — |  (cờ bật/tắt) |

### `query_run.py`

Truy vấn, trả lời và chấm bộ câu hỏi VersionQA-Software (M3 mới), cùng khung với VersionRAG; chỉ phần dữ liệu đưa vào ngữ cảnh là của mình. Chép từ VersionRAG (jofulab/versionrag, MIT):

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--eval` | 'dataset/external/versionqa/software/evaluation/evaluation_set.csv' | file bộ câu hỏi đánh giá |
| `--out-dir` | 'local/versionqa/query_run' | thư mục kết quả |
| `--profile` | None | ghi đè profile trả lời; mặc định theo llm.roles.answer_extra_m3 |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 3 | số lần thử lại khi gọi LLM lỗi |
| `--limit` | — | N câu mỗi loại, cách đều |
| `--sample` | — | tổng N câu, chia đều theo loại, cách đều |
| `--dry-run` | — |  (cờ bật/tắt) |
| `--ids` | — | chỉ chạy các câu có chỉ số dòng này (0-based, trong evaluation_set.csv) |
| `--no-change` | — | ablation: câu Change đi đường Content (top-K chunk gốc, lọc document và phiên bản), không note, không chuỗi graph (cờ bật/tắt) |
| `--cache-tag` | '' | hậu tố thư mục cache trả lời (ablation dùng cache riêng) |
| `--no-judge` | — | không gọi judge, chỉ lưu câu trả lời (cờ bật/tắt) |
| `--k-content` | K_CONTENT | số chunk cho câu Content/Version-Specific (mặc định 5) |

### `sections.py`

Chia file thành section theo tiêu đề (mã, không LLM) và ghép section của hai phiên bản liên tiếp. Quy tắc (chốt 2026-12-05): bỏ dòng `Source:`/`Version:` đầu file; tiêu đề trong khối code không tính;

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `trial_ingest.py`

Thử hai prompt ingest của M3 mới trên mẫu nhỏ (không ghi graph, chỉ ghi kết quả để đọc tay): --kind docs update_extra_m3: mỗi mẫu là một cặp phiên bản liên tiếp của một document docs;

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--kind` | — |  (chọn: ['docs', 'changelog']) |
| `--n` | 20 | số mẫu/phần tử |
| `--seed` | 0 | hạt giống ngẫu nhiên (lấy mẫu cố định) |
| `--max-tok` | 15000 | số token tối đa |
| `--workers` | 10 | số luồng song song (quy ước dự án: tổng ~20 luồng) |
| `--retries` | 3 | số lần thử lại khi gọi LLM lỗi |
| `--profile` | 'surplus_gpt_5_4_mini' | profile LLM trong `configs/config.dev.yaml` (đọc `extra_body`: thinking tắt) |
| `--registry` | 'local/versionqa/registry.json' | đường dẫn sổ phiên bản `registry.json` |
| `--prompt` | — | tên file prompt (trong `src/tam/llm/prompts/`, không đuôi) hoặc phiên bản prompt |
| `--cache` | — | thư mục con cache LLM trong `data/llm_cache/` (đổi khi đổi prompt/thinking) |
| `--same-as` | — | dùng cùng cấu hình với lần chạy này |
| `--dry-run` | — |  (cờ bật/tắt) |

### `versionrag_utils.py`

Hàm chuẩn hóa metadata chép từ VersionRAG (jofulab/versionrag, src/versionrag/utils.py), giấy phép MIT, bản quyền "the VersionRAG authors".

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.
