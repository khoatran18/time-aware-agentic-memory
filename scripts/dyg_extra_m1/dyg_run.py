"""Chạy hệ extra trên TimeQA hard của DyG-RAG (Question.json, 2.613 câu) và chấm bằng Evaluator của họ (docs/eval/17 mục 37).
Đường ống = cấu hình chốt: profile `profiler_extra_m1.md` (repair_before, use_facets=False), truy vấn `retrieval_extra` (top-20, BGE-M3 + TinyBERT), trả lời `answer_extra_m1.md`
(a4, bỏ null, MỘT câu mỗi lệnh gọi). Câu hỏi và đáp án lấy từ dataset/external/dyg_rag/TimeQA/Question.json (một đáp án mỗi câu, như họ chấm).

Mọi lệnh gọi LLM đều được ghi vào `output/<thời điểm>/llm_calls.jsonl` (E2E, token vào/ra, thử lại, lỗi) với query_id = `p<id>` (profile) hoặc `a<id>` (trả lời);
thời gian truy xuất (embed/search/rerank) ghi theo từng câu. Chạy từ gốc repo:
    python docs/eval/17_ingest_prompt_tune/scripts/dyg_run.py --tag pilot --n 20 --collection tam_chunks_extra_dygtest
Mỗi tag một cache riêng (data/llm_cache/{profiler,answer}_extra_dyg_<tag>); ghi kết quả vào local/tune_ingest/out/dyg_<tag>.json.
"""
import argparse, json, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent.parent / "dyg_code"))
from pydantic import BaseModel, Field
from tam.config.loader import load_config
from tam.config.logging import get_run_dir, query_context, setup_logging
from tam.embedding.factory import get_embedder_named
from tam.llm import metrics as llm_metrics
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.structured import invoke_structured
from tam.query.range_profiler import RangeProfiler
from tam.retrieval.temporal.rerank_st import STCrossEncoderReranker
from tam.retrieval.temporal.retriever import TemporalRetriever
from tam.stores.vector.qdrant_store import QdrantStore
import pandas
from evaluate_dygrag import Evaluator

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True); ap.add_argument("--n", type=int, default=0, help="0 = cả 2.613 câu; >0 = mẫu ngẫu nhiên (seed 1)")
ap.add_argument("--collection", default="tam_chunks_extra_dygtest"); ap.add_argument("--profile", default="surplus_gpt_4o_mini")
ap.add_argument("--prompt", default="src/tam/llm/prompts/answer_extra_m1.md"); ap.add_argument("--profiler-prompt", default="src/tam/llm/prompts/profiler_extra_m1.md")
ap.add_argument("--k", type=int, default=20); ap.add_argument("--workers", type=int, default=20)
a = ap.parse_args()
T_NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
OUT = ROOT / "local/tune_ingest/out"; OUT.mkdir(parents=True, exist_ok=True)
cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm(cfg, a.profile)
E = cfg.retrieval_extra.to_dict(masked=False); r = cfg.retrieval

# 1. câu hỏi của DyG-RAG
qs = json.load(open(ROOT / "dataset/external/dyg_rag/TimeQA/Question.json"))
if a.n: qs = random.Random(1).sample(qs, a.n)

# 2. profile (song song; query_id p<id>)
pcache = SqliteCache(ROOT / f"data/llm_cache/profiler_extra_dyg_{a.tag}/cache.sqlite", threadsafe=True)
P = RangeProfiler(llm, prompt=(ROOT / a.profiler_prompt).read_text(), cache=pcache, repair_before=True, use_facets=False)
def do_profile(q):
    with query_context(f"p{q['id']}"):
        t0 = time.perf_counter()
        try: o = P.extract(q["question"], T_NOW); pq = P.build(o, q["question"], T_NOW)
        except Exception as exc: return None, None, time.perf_counter() - t0, repr(exc)[:200]
        return o, pq, time.perf_counter() - t0, None
t_stage = time.perf_counter()
with ThreadPoolExecutor(a.workers) as ex: prof = list(ex.map(do_profile, qs))
t_prof = time.perf_counter() - t_stage
def asked(o):
    if o is None: return ""
    if o.bound == "after": return f"after {o.t_start}"
    if o.bound == "before": return f"before {o.t_start or o.t_end}"
    return f"{o.t_start} to {o.t_end}" if o.t_end else f"{o.t_start}"

# 3. truy vấn (tuần tự: GPU, đo thời gian từng câu)
st = dict(w1=E["w1"], w2=E["w2"], w3=0.0, decay_lambda=E["decay_lambda"], rrf_k=r.rrf_k, top_n=E["top_n"], top_k=a.k, end_mode=E["end_mode"], open_decay=E["open_decay"],
          neighbor_window=0, t_unknown=E["t_unknown"], sparse_weight=E["sparse_weight"], decay_from=E["decay_from"], time_mode=E["time_mode"], overlap=E["overlap"],
          page_expand="none", page_top=3, page_per=2, rerank_top=E["rerank_top"], rerank_mode=E["rerank_mode"], rerank_alpha=0.5, rerank_pool=E["rerank_pool"],
          rerank_time=E["rerank_time"], rerank_norm=E["rerank_norm"], rerank_temporal=E["rerank_temporal"], inferred_factor=1.0)
store = QdrantStore.from_config(cfg, get_embedder_named(cfg, E["dense"]), a.collection)
R = TemporalRetriever(store, reranker=STCrossEncoderReranker(E["reranker"], cache_dir=r.get("rerank_cache_dir"), score_cache=r.get("rerank_score_cache")), **st)
ctx, rtime = [], []
t_stage = time.perf_counter()
for q, (o, pq, _, err) in zip(qs, prof):
    if pq is None: ctx.append([]); rtime.append({}); continue
    t0 = time.perf_counter(); res = R.retrieve(pq)
    ctx.append(res.chunks); rtime.append({**(res.trace.timings_ms or {}), "wall_ms": (time.perf_counter() - t0) * 1000})
t_retr = time.perf_counter() - t_stage

# 4. trả lời (song song; query_id a<id>; một câu một lệnh gọi; schema bỏ null như a3/a4)
class ItemNN(BaseModel):
    n: int = Field(description="Question number as given")
    answer: str = Field(min_length=1, description="The answer phrase copied from the passages, ' | ' between several answers; always give one, never empty")
    evidence: list[int] = Field(default_factory=list, description="Numbers of the passages used")
class BatchNN(BaseModel):
    items: list[ItemNN]
def yr(d): return str(d.year) if d else "?"
def passage(i, sc):
    c = sc.chunk
    if c.start_time is None: per = "no date"
    else: per = f"{yr(c.start_time)} – " + ("present" if c.end_status == "ongoing" else ("?" if c.end_status == "unknown" else yr(c.end_time)))
    return f"[{i}] ({per}) {c.text}"
system = (ROOT / a.prompt).read_text()
cache = SqliteCache(ROOT / f"data/llm_cache/answer_extra_dyg_{a.tag}/cache.sqlite", threadsafe=True)
chain = llm.with_structured_output(BatchNN)
def do_answer(i):
    q, (o, _, _, _) = qs[i], prof[i]
    body = "\n".join(passage(p, sc) for p, sc in enumerate(ctx[i][:a.k], 1))
    msg = f"Question 1\nAsked time: {asked(o)}\n{q['question']}\nPassages:\n{body}"
    with query_context(f"a{q['id']}"):
        t0 = time.perf_counter()
        res = invoke_structured(llm, chain, BatchNN, [("system", system), ("human", msg)], cache=cache)
        it = next((x for x in res.items if x.n == 1), None) if res else None
        return it, time.perf_counter() - t0
t_stage = time.perf_counter()
with ThreadPoolExecutor(a.workers) as ex: ans = list(ex.map(do_answer, range(len(qs))))
t_ans = time.perf_counter() - t_stage

# 5. chấm bằng Evaluator của DyG-RAG + chỉ số ngữ cảnh
def norm(s): return Evaluator().normalize_answer(s)
def parts(g): return Evaluator().parse_multiple_answers(g) if hasattr(Evaluator(), "parse_multiple_answers") else [g]
df = pandas.DataFrame([{"output": (it.answer if it else ""), "answer": q["answer"]} for q, (it, _) in zip(qs, ans)])
res, df = Evaluator().short_eval(df)
calls = {}   # token và thời gian theo query_id từ llm_calls.jsonl (chỉ các lệnh gọi thật, cache hit không có)
lp = run_dir / llm_metrics.FILE_NAME
if lp.exists():
    for line in lp.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("kind") == "llm_call" and row.get("ok") and row.get("query_id"):
            c = calls.setdefault(row["query_id"], dict(n=0, tin=0, tout=0, e2e=0.0)); c["n"] += 1; c["tin"] += row.get("input_tokens") or 0; c["tout"] += row.get("output_tokens") or 0; c["e2e"] += row.get("e2e_s") or 0.0
rows, hit, mrr = [], 0, 0.0
for i, (q, (o, pq, ps, perr)) in enumerate(zip(qs, prof)):
    it, a_s = ans[i]; text = " ".join(sc.chunk.text for sc in ctx[i]); g = Evaluator().normalize_answer(q["answer"])
    has = bool(g) and g in norm(text); hit += has
    rk = next((k for k, sc in enumerate(ctx[i], 1) if g and g in norm(sc.chunk.text)), 0); mrr += (1 / rk) if rk else 0
    pc, ac = calls.get(f"p{q['id']}", {}), calls.get(f"a{q['id']}", {})
    rows.append(dict(id=q["id"], q=q["question"], asked=asked(o), gold=q["answer"], pred=(it.answer if it else None), evidence=(it.evidence if it else None),
                     acc=int(df.iloc[i]["accuracy"]), ctx_has=has, first_gold_rank=rk, n_chunks=len(ctx[i]), ctx_chars=len(text), profile_error=perr,
                     profile_s=round(ps, 3), retrieval_ms=rtime[i], answer_s=round(a_s, 3),
                     profile_tokens=[pc.get("tin"), pc.get("tout")], answer_tokens=[ac.get("tin"), ac.get("tout")], answer_llm_calls=ac.get("n", 0)))
n = len(qs)
summary = dict(n=n, accuracy=round(res["accuracy"], 2), recall=round(res["recall"], 2), precision=round(res["precision"], 2), f1=round(res["f1"], 2), em=round(res["em"], 2),
               context_has_answer=round(100 * hit / n, 1), ctx_mrr=round(mrr / n, 3), profile_errors=sum(1 for p in prof if p[3]), empty_answers=sum(1 for it, _ in ans if it is None),
               stage_wall_s=dict(profile=round(t_prof, 1), retrieval=round(t_retr, 1), answer=round(t_ans, 1)),
               cache=dict(profiler=[pcache.hits, pcache.misses], answer=[cache.hits, cache.misses]),
               llm=llm_metrics.summarize(lp) if lp.exists() else None, run_dir=str(run_dir))
json.dump(dict(summary=summary, rows=rows), open(OUT / f"dyg_{a.tag}.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False))
