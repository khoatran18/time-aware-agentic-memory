"""Bản song song 20 luồng của answer_run.py (không sửa script cũ). Profile -> truy vấn (Qdrant, rerank) -> trả lời bằng LLM -> chấm theo hàm của DyG-RAG, trên 50 câu của 80 trang C80 (docs/eval/17 mục 36).
Câu: dev.hard của các trang C80, lấy ngẫu nhiên n câu (seed cố định). Kho: collection `tam_chunks_extra_c80` (nạp bằng scripts/ingest_extra.py).
Truy vấn cấu hình M1 đã chốt (docs/eval/09: range, decay_from end, t_unknown 0.2) nhưng embedding và rerank theo DyG-RAG: BAAI/bge-m3 (dense) và cross-encoder/ms-marco-TinyBERT-L-2-v2 (replace, top 20).
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/answer_run.py --tag a1 --prompt src/tam/llm/prompts/answer_extra_m1.md
Một lần truy vấn lấy top-max(ks); mặc định chỉ top-5 (mục 36). Chỉ số: Accuracy, Recall, Precision, F1, EM (hàm DyG-RAG) + ctx_has_answer, ctx_mrr (chunk đầu chứa đáp án), số câu null, số lần trúng cache. Mỗi (prompt, k) gọi LLM một lần, cache riêng data/llm_cache/answer_extra_<tag>.
"""
import argparse, json, random, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent.parent / "dyg_code"))
from pydantic import BaseModel, Field
from tam.config.loader import load_config
from tam.embedding.factory import get_embedder_named
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.structured import invoke_structured
from tam.query.range_profiler import RangeProfiler
from tam.retrieval.temporal.rerank import CrossEncoderReranker
from tam.retrieval.temporal.rerank_st import STCrossEncoderReranker
from tam.retrieval.temporal.retriever import TemporalRetriever
from tam.stores.vector.qdrant_store import QdrantStore
import pandas  # noqa: F401  (evaluate_dygrag cần pandas)
from evaluate_dygrag import Evaluator

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True); ap.add_argument("--prompt", default="src/tam/llm/prompts/answer_extra_m1.md")
ap.add_argument("--n", type=int, default=50); ap.add_argument("--seed", type=int, default=42); ap.add_argument("--profile", default="surplus_gpt_4o_mini")
ap.add_argument("--collection"); ap.add_argument("--embed"); ap.add_argument("--reranker"); ap.add_argument("--ks", default="5"); ap.add_argument("--batch", type=int, default=5)
ap.add_argument("--no-null", action="store_true", help="schema bắt buộc `answer` là chuỗi (không có đường null), như prompt DyG-RAG"); ap.add_argument("--exclude-first", type=int, default=0, help="loại 50 câu đã dùng (seed 42) rồi mới lấy mẫu --n câu từ phần còn lại bằng --seed"); ap.add_argument("--neighbor", type=int, default=0, help="top-5 cộng chunk liền kề mỗi phía (cửa sổ W), xếp sau top-5"); ap.add_argument("--qfile", help="jsonl câu hỏi có sẵn (bỏ lấy mẫu C80)"); ap.add_argument("--pcache", default="profiler_extra_new40", help="thư mục cache profiler"); ap.add_argument("--no-rerank", action="store_true"); ap.add_argument("--profiler-prompt", default="src/tam/llm/prompts/profiler_extra_m1.md")
a = ap.parse_args(); KS = [int(k) for k in a.ks.split(",")]
T_NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
OUT = ROOT / "local/tune_ingest/out"; OUT.mkdir(exist_ok=True)
cfg = load_config(); llm = get_llm(cfg, a.profile)
_E = cfg.retrieval_extra; a.collection = a.collection or _E.collection; a.embed = a.embed or _E.dense; a.reranker = a.reranker or _E.reranker  # mặc định lấy từ config retrieval_extra

# 1. câu hỏi
pids = {l.strip() for l in open(ROOT / "local/tune_ingest/pages_C80.txt") if l.strip()}
allq = [json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")]
allq = [q for q in allq if q["page_id"] in pids]
seen, uniq = set(), []
for q in allq:
    if q["question"] not in seen: seen.add(q["question"]); uniq.append(q)
if a.exclude_first:
    used = {q["question"] for q in random.Random(42).sample(uniq, a.exclude_first)}
    uniq = [q for q in uniq if q["question"] not in used]
qs = [json.loads(l) for l in open(ROOT / a.qfile)] if a.qfile else random.Random(a.seed).sample(uniq, a.n)
def gold(q):
    t = q["targets"]; t = t if isinstance(t, list) else json.loads(t.replace("'", '"'))
    return " | ".join(t)

# 2. profile
pcache = SqliteCache(ROOT / f"data/llm_cache/{a.pcache}/cache.sqlite", threadsafe=True)
P = RangeProfiler(llm, prompt=Path(ROOT / a.profiler_prompt).read_text(), cache=pcache, repair_before=True, use_facets=False)
def asked(o):
    if o.bound == "after": return f"after {o.t_start}"
    if o.bound == "before": return f"before {o.t_start or o.t_end}"
    return f"{o.t_start} to {o.t_end}" if o.t_end else f"{o.t_start}"
prof = []
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(20) as ex: os_ = list(ex.map(lambda q: P.extract(q["question"], T_NOW), qs))
for q, o in zip(qs, os_): prof.append((o, P.build(o, q["question"], T_NOW)))

# 3. truy vấn
r = cfg.retrieval
E = cfg.retrieval_extra.to_dict(masked=False)   # khối retrieval_extra của config (tách khỏi `retrieval` của M1)
settings = dict(w1=E["w1"], w2=E["w2"], w3=0.0, decay_lambda=E["decay_lambda"], rrf_k=r.rrf_k, top_n=E["top_n"], top_k=(5 if a.neighbor else max(KS)), end_mode=E["end_mode"],
                open_decay=E["open_decay"], neighbor_window=a.neighbor, t_unknown=E["t_unknown"], sparse_weight=E["sparse_weight"], decay_from=E["decay_from"],
                time_mode=E["time_mode"], overlap=E["overlap"], page_expand="none", page_top=3, page_per=2, rerank_top=E["rerank_top"],
                rerank_mode=E["rerank_mode"], rerank_alpha=0.5, rerank_pool=E["rerank_pool"], rerank_time=E["rerank_time"],
                rerank_norm=E["rerank_norm"], rerank_temporal=E["rerank_temporal"], inferred_factor=1.0)
store = QdrantStore.from_config(cfg, get_embedder_named(cfg, a.embed), a.collection)
RR = STCrossEncoderReranker if a.reranker.startswith("cross-encoder/") else CrossEncoderReranker  # TinyBERT của DyG-RAG chạy qua sentence-transformers
rr = None if a.no_rerank else RR(a.reranker, cache_dir=r.get("rerank_cache_dir"), score_cache=r.get("rerank_score_cache"))
R = TemporalRetriever(store, reranker=rr, **settings)
from types import SimpleNamespace as _NS
def _get(pq):
    res = R.retrieve(pq); return list(res.chunks) + [_NS(chunk=c) for c in res.neighbors]
ctx = [_get(pq) for _, pq in prof]   # --neighbor: top-5 rồi chunk liền kề

# 4. trả lời
class Item(BaseModel):
    n: int = Field(description="Question number as given")
    answer: str | None = Field(default=None, description="The answer phrase copied from the passages, ' | ' between several answers; always give one")
    evidence: list[int] = Field(default_factory=list, description="Numbers of the passages used")
class Batch(BaseModel):
    items: list[Item]
class ItemNN(BaseModel):
    n: int = Field(description="Question number as given")
    answer: str = Field(min_length=1, description="The answer phrase copied from the passages, ' | ' between several answers; always give one, never empty")
    evidence: list[int] = Field(default_factory=list, description="Numbers of the passages used")
class BatchNN(BaseModel):  # tên schema khác Batch nên khóa cache không lẫn với các lần chạy cho phép null
    items: list[ItemNN]
if a.no_null: Batch = BatchNN
def yr(d): return str(d.year) if d else "?"
def passage(i, sc):
    c = sc.chunk
    if c.start_time is None: per = "no date"
    else:
        end = "present" if c.end_status == "ongoing" else ("?" if c.end_status == "unknown" else yr(c.end_time))
        per = f"{yr(c.start_time)} – {end}"
    return f"[{i}] ({per}) {c.text}"
system = Path(ROOT / a.prompt).read_text()
cache = SqliteCache(ROOT / f"data/llm_cache/answer_extra_{a.tag}/cache.sqlite", threadsafe=True)
chain = llm.with_structured_output(Batch)
def answer(k, workers=20):   # song song 20 luồng; mỗi lô độc lập, cache SqliteCache(threadsafe=True)
    from concurrent.futures import ThreadPoolExecutor
    def run(b):
        idx = list(range(b, min(b + a.batch, len(qs)))); blocks = []; out = {}
        for j, i in enumerate(idx, 1):
            body = "\n".join(passage(p, sc) for p, sc in enumerate(ctx[i][:k], 1))
            blocks.append(f"Question {j}\nAsked time: {asked(prof[i][0])}\n{qs[i]['question']}\nPassages:\n{body}")
        res = invoke_structured(llm, chain, Batch, [("system", system), ("human", "\n\n".join(blocks))], cache=cache)
        got = {it.n: it for it in res.items} if res else {}
        for j, i in enumerate(idx, 1): out[i] = got.get(j)
        if res is None:   # lô hỏng JSON: hỏi lại từng câu
            for i in idx:
                one = blocks[i - b].replace(f"Question {i - b + 1}", "Question 1", 1)
                r1 = invoke_structured(llm, chain, Batch, [("system", system), ("human", one)], cache=cache)
                out[i] = next((it for it in r1.items if it.n == 1), None) if r1 else None
        return out
    outs = {}
    with ThreadPoolExecutor(workers) as ex:
        for o in ex.map(run, range(0, len(qs), a.batch)): outs.update(o)
    return outs

# 5. chấm
def norm(s): return Evaluator().normalize_answer(s)
rows = []; summary = {}
for k in KS:
    o = answer(k); df = pandas.DataFrame([{"output": (o[i].answer or "") if o[i] else "", "answer": gold(q)} for i, q in enumerate(qs)])
    res, df = Evaluator().short_eval(df)
    hit = sum(all(norm(g) in norm(" ".join(sc.chunk.text for sc in ctx[i][:k])) for g in gold(q).split(" | ")) for i, q in enumerate(qs))
    nulls = sum(1 for i in range(len(qs)) if not o[i] or o[i].answer is None)
    mrr = sum(next((1 / r for r, sc in enumerate(ctx[i][:k], 1) if all(norm(g) in norm(sc.chunk.text) for g in gold(q).split(" | "))), 0) for i, q in enumerate(qs)) / len(qs)
    summary[k] = dict(accuracy=round(res["accuracy"], 1), recall=round(res["recall"], 1), precision=round(res["precision"], 1), f1=round(res["f1"], 1), em=round(res["em"], 1),
                      ctx_mrr=round(mrr, 3),
                      context_has_answer=round(100 * hit / len(qs), 1), null_answers=nulls)
    for i, q in enumerate(qs):
        rows.append(dict(k=k, q=q["question"], asked=asked(prof[i][0]), gold=gold(q), pred=(o[i].answer if o[i] else None),
                         evidence=(o[i].evidence if o[i] else None), acc=int(df.iloc[i]["accuracy"]), ctx_has=bool(all(norm(g) in norm(" ".join(sc.chunk.text for sc in ctx[i][:k])) for g in gold(q).split(" | ")))))
json.dump(dict(summary=summary, rows=rows), open(OUT / f"answer_{a.tag}.json", "w"), indent=1, ensure_ascii=False)
summary["cache"] = dict(profiler=[pcache.hits, pcache.misses], answer=[cache.hits, cache.misses])
print(json.dumps(summary, indent=1))
