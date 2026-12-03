"""Lưu ngữ cảnh top-5 của 50 câu (cùng truy vấn với answer_run.py) cùng kết quả a3, để đọc từng câu sai (docs/eval/17 mục 36.2).
Không gọi LLM: profile và truy vấn trúng cache. Chạy KHÔNG nạp khóa API để lỡ trượt cache thì báo lỗi thay vì tốn tiền.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/answer_context_dump.py --tag a3  -> local/tune_ingest/out/context_<tag>.json"""
import argparse, json, random, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "src"))
from tam.config.loader import load_config
from tam.embedding.factory import get_embedder_named
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.query.range_profiler import RangeProfiler
from tam.retrieval.temporal.rerank_st import STCrossEncoderReranker
from tam.retrieval.temporal.retriever import TemporalRetriever
from tam.stores.vector.qdrant_store import QdrantStore
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="a3"); ap.add_argument("--n", type=int, default=50); ap.add_argument("--seed", type=int, default=42); ap.add_argument("--qfile"); ap.add_argument("--pcache", default="profiler_extra_ans50"); ap.add_argument("--k", type=int, default=5); a = ap.parse_args()
T_NOW = datetime(2026, 12, 2, tzinfo=timezone.utc); cfg = load_config(); llm = get_llm(cfg, "surplus_gpt_4o_mini")
pids = {l.strip() for l in open(ROOT / "local/tune_ingest/pages_C80.txt") if l.strip()}
allq = [q for q in map(json.loads, open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")) if q["page_id"] in pids]
seen, uniq = set(), []
for q in allq:
    if q["question"] not in seen: seen.add(q["question"]); uniq.append(q)
qs = [json.loads(l) for l in open(ROOT / a.qfile)] if a.qfile else random.Random(a.seed).sample(uniq, a.n)
pcache = SqliteCache(ROOT / f"data/llm_cache/{a.pcache}/cache.sqlite", threadsafe=True)
P = RangeProfiler(llm, prompt=(ROOT / "src/tam/llm/prompts/profiler_extra_m1.md").read_text(), cache=pcache, repair_before=True, use_facets=False)
prof = [(o := P.extract(q["question"], T_NOW), P.build(o, q["question"], T_NOW), o) for q in qs]
E = cfg.retrieval_extra.to_dict(masked=False); r = cfg.retrieval
st = dict(w1=E["w1"], w2=E["w2"], w3=0.0, decay_lambda=E["decay_lambda"], rrf_k=r.rrf_k, top_n=E["top_n"], top_k=a.k, end_mode=E["end_mode"], open_decay=E["open_decay"], neighbor_window=0,
          t_unknown=E["t_unknown"], sparse_weight=E["sparse_weight"], decay_from=E["decay_from"], time_mode=E["time_mode"], overlap=E["overlap"], page_expand="none", page_top=3, page_per=2,
          rerank_top=E["rerank_top"], rerank_mode=E["rerank_mode"], rerank_alpha=0.5, rerank_pool=E["rerank_pool"], rerank_time=E["rerank_time"], rerank_norm=E["rerank_norm"], rerank_temporal=E["rerank_temporal"], inferred_factor=1.0)
store = QdrantStore.from_config(cfg, get_embedder_named(cfg, E["dense"]), E["collection"])
R = TemporalRetriever(store, reranker=STCrossEncoderReranker(E["reranker"], cache_dir=r.get("rerank_cache_dir"), score_cache=r.get("rerank_score_cache")), **st)
def asked(o):
    if o.bound == "after": return f"after {o.t_start}"
    if o.bound == "before": return f"before {o.t_start or o.t_end}"
    return f"{o.t_start} to {o.t_end}" if o.t_end else f"{o.t_start}"
ans = {x["q"]: x for x in json.load(open(ROOT / f"local/tune_ingest/out/answer_{a.tag}.json"))["rows"]}
out = []
for q, (o, pq, _) in zip(qs, prof):
    x = ans[q["question"]]; cs = R.retrieve(pq).chunks[:a.k]
    out.append(dict(q=q["question"], page=q["page_id"], asked=asked(o), gold=x["gold"], pred=x["pred"], acc=x["acc"], evidence=x["evidence"], ctx_has=x["ctx_has"],
                    chunks=[dict(rank=i, start=str(c.chunk.start_time)[:10], end=str(c.chunk.end_time)[:10], status=c.chunk.end_status, score=round(getattr(c, "score", 0) or 0, 3), text=c.chunk.text) for i, c in enumerate(cs, 1)]))
json.dump(out, open(ROOT / f"local/tune_ingest/out/context_{a.tag}.json", "w"), indent=1, ensure_ascii=False)
print("profiler cache", pcache.hits, pcache.misses, "| sai:", sum(1 for x in out if not x["acc"]))
