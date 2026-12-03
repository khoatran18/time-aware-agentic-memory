"""Chạy tách khối (cộng dồn đến --min-tokens) cho một danh sách bài; ghi `local/ect_trial/out_<tag>.json` cùng dạng `out_v10.json` (dùng được với recall.py và postfilter.py <tag>).
    python scripts/ect_extra_m2/ect_split_run.py split600 --min-tokens 600 energy-EOG-2021-q2 ...    (Flex, cache data/llm_cache/ect_split_v10)"""
import argparse, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from ect_schema import Out, norm, post
from ect_split import chunk_messages, merge_small
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("names", nargs="+"); ap.add_argument("--min-tokens", type=int, default=600); ap.add_argument("--workers", type=int, default=12)
a = ap.parse_args()
cfg = load_config(); run_dir = setup_logging(cfg); system = prompt_path("ingest_extra_m2").read_text(encoding="utf-8")
llm = get_llm(cfg, "surplus_gemini_25_flash_lite_flex"); llm.max_tokens = 16000; chain = llm.with_structured_output(Out)
cache = SqliteCache(ROOT / "data/llm_cache/ect_split_v10/cache.sqlite", threadsafe=True)
docs = {n: json.loads(next(p for p in (ROOT / f"dataset/external/ect_qa/data/{x}/{n}.json" for x in ("old", "new")) if p.exists()).read_text()) for n in a.names}
jobs = []
for n, d in docs.items():
    ch = merge_small(d["cleaned_content"], d["token_count"], a.min_tokens)
    for i, m in enumerate(chunk_messages(system, d, ch)): jobs.append((n, i, len(ch), m, len(ch[i])))
print("bài", len(docs), "| lần gọi", len(jobs), {n: sum(1 for j in jobs if j[0] == n) for n in docs})
def run(j):
    n, i, k, m, L = j; t0 = time.perf_counter()
    with query_context(f"split-{n}-{i}"):
        for r in range(1, 5):
            try: return j, invoke_structured(llm, chain, Out, m, cache=cache), time.perf_counter() - t0
            except Exception as e: print("lỗi", n, i, repr(e)[:90]); time.sleep(30 * r)
    return j, None, time.perf_counter() - t0
with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run, jobs))
out = {}
for n, d in docs.items():
    rs = sorted([(j[1], r, s, j[4]) for j, r, s in res if j[0] == n]); evs = [e for _, r, _, _ in rs if r for e in r.events]
    kept, n_esg, n_dup, bad = post(evs, norm(d["cleaned_content"]))
    out[n] = dict(tokens=d["token_count"], secs=round(sum(s for _, _, s, _ in rs), 1), tier="surplus_flex", chunks=len(rs), chunk_events=[len(r.events) if r else None for _, r, _, _ in rs], events=[dict(e.model_dump(), start_unknown=not e.period_start) for e in kept],
                  raw_events=len(evs), dropped_esg=n_esg, dropped_dup=n_dup, dropped_ungrounded=len(bad), ungrounded=[dict(metric=b.metric, value=b.value, claim=b.claim, evidence=b.evidence) for b in bad])
    print(n[-24:], "chunks", len(rs), "sự kiện/chunk", out[n]["chunk_events"], "thô", len(evs), "giữ", len(kept), "ungr", len(bad))
(ROOT / f"local/ect_trial/out_{a.tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); print("ghi out_%s.json | log %s" % (a.tag, run_dir))
