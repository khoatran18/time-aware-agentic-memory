"""Thử `frequency_penalty` nhỏ trên các đầu vào đã bị model lặp đến hết token (finish_reason=length). Một lần chạy mỗi đầu vào, cache riêng data/llm_cache/ect_freqpen_<giá trị>/.
    python scripts/ect_extra_m2/freqpen_trial.py 0.1 <raw_log.jsonl>...   (đầu vào lấy từ các phản hồi `length` trong raw log; tin nhắn gửi đi giữ nguyên)"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from ect_schema import Out, norm, post
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.structured import invoke_structured

fp = float(sys.argv[1]); logs = sys.argv[2:]
cfg = load_config(); run_dir = setup_logging(cfg)
llm = get_llm(cfg, "surplus_gemini_25_flash_lite_flex"); llm.max_tokens = 16000; llm.frequency_penalty = fp; chain = llm.with_structured_output(Out)
cache = SqliteCache(ROOT / f"data/llm_cache/ect_freqpen_{fp}/cache.sqlite", threadsafe=True)
cases = {}
for f in logs:
    for line in open(f):
        r = json.loads(line); msgs = [(m["role"], m["content"]) for m in r["messages"]]
        if any((o.get("response_metadata") or {}).get("finish_reason") == "length" for o in r.get("outputs") or []):
            first = next(c for role, c in msgs if role == "human"); cases[first] = [m for m in msgs if not (m[0] == "human" and m[1] != first)]   # bỏ tin nhắn schema của lần thử dự phòng
print("đầu vào đã từng bị length:", len(cases), "| frequency_penalty", fp, "| thinking: không có | Flex")
def run(item):
    first, m = item; t0 = time.perf_counter(); tag = first.split("\n")[0][:50] + " | " + first.split("\n")[1][:12]
    with query_context("fp-" + tag[:30]):
        try: r = invoke_structured(llm, chain, Out, m, cache=cache, max_attempts=1)
        except Exception as e: return tag, None, repr(e)[:80], time.perf_counter() - t0
    return tag, r, "", time.perf_counter() - t0
with ThreadPoolExecutor(8) as ex: res = list(ex.map(run, cases.items()))
for tag, r, err, s in res:
    n = len(r.events) if r else None; d = len({(e.claim, e.value) for e in r.events}) if r else None
    print(f"{tag:70s} {'OK' if r else 'LỖI'} sự kiện {n} khác nhau {d} {s:.0f}s {err}")
print("log", run_dir)
