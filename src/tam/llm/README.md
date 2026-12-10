# `tam.llm`: tạo chat model theo profile và role, kèm prompt

**Vị trí trong pipeline:** hạ tầng cho mọi chỗ gọi LLM. Hiện có 2 chỗ dùng: `query/profiler.py` (Query Processing, role `time_extractor`) và `ingestion/time_extraction.py` (Ingestion, role `ingestion_time`). Sau này: `router`, `generation`, `judge`. Module này **chỉ tạo** model; nó không gọi `invoke`.

## Các file

| File | Việc |
|---|---|
| `registry.py` | `LLM_PROVIDERS` (tên provider → **hàm** `build(profile)`); decorator `@register_llm("tên")` |
| `factory.py` | `get_llm(cfg, profile_name)`, `get_llm_for_role(cfg, role)` |
| `providers/__init__.py` | Import `anthropic, ollama, openai` để decorator chạy |
| `providers/anthropic.py`, `openai.py`, `ollama.py` | Mỗi file một hàm `build` → `ChatAnthropic` / `ChatOpenAI` / `ChatOllama` |
| `providers/_common.py` | `require(profile, key, hint)` (thiếu/rỗng thì báo lỗi), `model_id(profile)` (từ chối giá trị mẫu `<điền ...>`) |
| `prompt_files.py` | `prompt_path(stem)`: tìm file prompt trong `prompts/`, rồi `prompts/archive/`; bảng `ALIASES` ánh xạ tên cũ (`agent_v5`, `ingestion_time_v3`...) sang file đang dùng |
| `prompts/` | Mọi prompt LLM của đồ án, đặt tên `<vai trò>_<cơ chế>.md` (vd `agent_m1.md`, `ingest_m1.md`, `profiler_m1.md`); bản cũ ở `prompts/archive/`. Bảng đầy đủ, ánh xạ tên cũ và lịch sử: `prompts/README.md`. (`time_extractor_v1` nay là `archive/time_extractor_v1.md`; `ingestion_time_v1` là `archive/ingestion_time_v1.md`) |

## Thứ tự vận hành

Quy ước: mỗi khối = một file (đánh số); node = `Class.hàm` hoặc tên hàm; mũi tên có **số thứ tự** và **tên dữ liệu** truyền đi; `↻` = lặp; một node có thể có nhiều mũi tên vào/ra.

```mermaid
flowchart TD
    subgraph B1["1. providers/__init__.py"]
        P0["import anthropic, ollama, openai"]
    end
    subgraph B2["2. registry.py"]
        R1["register_llm"]
        R2["register_llm.deco"]
        R3["LLM_PROVIDERS"]
    end
    subgraph B3["3. factory.py"]
        F1["get_llm_for_role"]
        F2["get_llm"]
    end
    subgraph B4["4. providers/anthropic.py (openai.py, ollama.py cùng dạng)"]
        A1["build"]
    end
    subgraph B5["5. providers/_common.py"]
        C1["require"]
        C2["model_id"]
    end
    USE["6. nơi dùng: Profiler.__init__, TimeExtractor.__init__"]

    P0 -->|"1. import file provider"| R1
    R1 -->|"2. tên provider, rồi hàm build"| R2
    R2 -->|"3. ghi HÀM vào dict (chưa gọi)"| R3

    F1 -->|"4. cfg.llm.roles[role] = tên profile"| F2
    F2 -->|"5. tra LLM_PROVIDERS[provider]"| R3
    R3 -->|"6. hàm build"| F2
    F2 -->|"7. build(profile dict)"| A1
    A1 -->|"8. profile"| C2
    C2 -->|"9. require(profile, model_id), từ chối giá trị mẫu"| C1
    A1 -->|"10. require(profile, api_key)"| C1
    A1 -->|"11. BaseChatModel (ChatAnthropic)"| F2
    F2 -->|"12. BaseChatModel"| F1
    F1 -->|"13. llm tiêm qua constructor"| USE
```

- Bước 1-3 lúc import; bước 4-13 chạy khi điểm vào lắp ráp, mỗi role một lần.
- `ValueError` ở bước 8-10 được `get_llm` bọc lại với tiền tố `llm.profiles.<tên>`.
- Prompt `prompts/*.md` không đi qua factory: `Profiler`, `TimeExtractor` tự đọc file và thay `{t_now}` / `{doc_title}`.

## Pattern

**Registry + Factory**, giống `embedding/` nhưng đăng ký **hàm** chứ không phải class, và không có `base.py`: kết quả `build` đã là `BaseChatModel` của langchain-core, nên `with_structured_output` / `bind_tools` dùng được bất kể provider.
- **Tiêm phụ thuộc:** `Profiler`, `TimeExtractor` nhận `llm` qua tham số. Chỉ chỗ lắp ráp (sau này `pipeline/builder.py`, `scripts/*`) mới gọi `get_llm_for_role`. Test truyền LLM giả.
- **Prompt là file `.md`** với placeholder thay bằng `str.replace` (không dùng `format` vì prompt có thể chứa `{}`). Prompt viết tiếng Anh vì dataset TimeQA tiếng Anh.
- **9router** (proxy tương thích OpenAI) dùng lại provider `openai` với `base_url`, không cần code mới.
- Đọc nội dung trả lời bằng `message.text`, không dùng `.content` (có thể là danh sách khối).

**Thêm provider mới:** file `providers/<tên>.py` với hàm `build` + `@register_llm("<tên>")`, một dòng import vào `providers/__init__.py`, thêm profile vào yaml.

## Input / Output

| Hàm | Vào | Ra |
|---|---|---|
| `get_llm(cfg, name)` | `Config`, tên profile | `BaseChatModel` |
| `get_llm_for_role(cfg, role)` | `Config`, tên role (`time_extractor`, `ingestion_time`, `router`, `generation`, `judge`, `agent`) | `BaseChatModel` |
| Prompt `time_extractor_v1.md` | `{t_now}` = ngày `T_now` | system message cho Profiler |
| Prompt `ingestion_time_v1.md` | `{doc_title}` | system message cho TimeExtractor |

**Đo hiệu năng (`metrics.py`, 2026-11-10):** `get_llm` gắn callback `LlmMetrics`; mỗi lần model được gọi thật ghi một dòng `llm_call` (E2E, token vào/ra, tokens/s, lỗi kèm mã HTTP) vào `llm_calls.jsonl`; `invoke_structured` ghi thêm dòng `invoke` (E2E cả lần gọi hàm gồm thử lại và backoff, số lần thử, cache hit). Nơi ghi: `get_run_dir()/llm_calls.jsonl` nếu đã `setup_logging()`, hoặc đường dẫn trong biến `TAM_LLM_METRICS_FILE`, không có cả hai thì tắt. `stream_collect(llm, messages)` gọi streaming và trả (các chunk, số đo TTFT/TPOT/tokens/s/E2E/token vào/ra/cache; lượt chỉ gọi công cụ cũng tính token đầu ra); `measure_stream` = `stream_collect` + ghi một dòng `stream`. `tam/agents/loop.py` dùng `stream_collect` cho mỗi lượt agent. Profile `openai` có khóa tùy chọn `stream_usage: true` để streaming qua `base_url` tùy chỉnh trả kèm `usage` (langchain-openai mặc định tắt). `python3 scripts/common/llm_stats.py <llm_calls.jsonl>` in p50/p90/p99, throughput, RPM/TPM trung bình và đỉnh (cửa sổ 60 giây), số lỗi theo mã, số lần thử lại. Đã chạy trên DeepSeek thật (`deepseek_flash`, 2026-11-10): API trả `usage_metadata` (token vào/ra) và `input_token_details.cache_read` (token vào trúng cache tiền tố của DeepSeek), được ghi thành `cached_input_tokens` và cộng trong `summarize`; chưa có số TTFT/TPOT thật. `SqliteCache` giữ kết nối SQLite theo luồng tạo nên không dùng được từ `ThreadPoolExecutor`; script nhiều luồng nên dùng cache riêng có khóa; giới hạn TPM/RPM của nhà cung cấp phải đọc từ tài liệu của họ, không suy ra từ log.

**Cache lần gọi của agent (2026-11-12):** `tam/agents/loop.py` (`AgentLoop(cache=...)`) ghi mỗi lượt LLM thành công vào một `SqliteCache(threadsafe=True)` riêng, mặc định `data/llm_cache/agent/cache.sqlite` (tách khỏi `data/llm_cache/cache.sqlite` của `invoke_structured`); khóa có `cache_salt` (`--repeat-id`) để lặp lấy mẫu độc lập; trúng cache thì giữ số đo của lần gọi thật và đánh dấu `cache_hit`. Chi tiết: `docs/planning/02_AGENT_SEARCH_BASELINE.md` mục 11.6.
