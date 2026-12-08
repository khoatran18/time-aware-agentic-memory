"""Agent A2 / A4 của M1 trên bộ extra (docs/eval/17 mục 38). Không sửa script M1: dùng lại AgentLoop và VectorTools.
Cấu hình lấy y nguyên M1 (scripts/run_agent_search.py, kiểu B): công cụ `vector_search` (hybrid dense + BM25, k_cap 50), `read_chunk` (neighbors ≤ 5), A4 thêm `temporal_search`
(`temporal_mode=range`: agent tự nêu t_start, t_end; KHÔNG có profiler, agent chỉ nhận câu hỏi thô), `max_steps` 5, budget notice, `max_total_tokens` 200000, prompt không nêu tên công cụ.
Khác M1 (bắt buộc để cùng kho extra): collection BGE-M3 (`tam_chunks_extra_c80_m3`), `temporal_search` dùng `retrieval_extra` (TinyBERT replace top 20, X của M1), LLM GPT-4o-mini, prompt `agent_extra`.
Câu: 90 câu dev.hard (50 cũ seed 42 + 40 mới seed 7, như answer_run_par.py). Chấm bằng Evaluator của DyG-RAG, gold = các targets nối bằng " | " (như số pipeline 60,0 / 64,7).
    python docs/eval/17_ingest_prompt_tune/scripts/agent_run.py --agent A4 --tag v0 --prompt extra_m1_v2
"""
import argparse, json, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent.parent / "dyg_code"))
from tam.agents.loop import AgentLoop, load_system_prompt
from tam.config.loader import load_config
from tam.config.logging import setup_logging
from tam.embedding.factory import get_embedder_named
from tam.llm import metrics as llm_metrics
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.retrieval.temporal.rerank_st import STCrossEncoderReranker
from tam.retrieval.temporal.retriever import TemporalRetriever
from tam.stores.vector.qdrant_store import QdrantStore
from tam.tools.vector_tools import VectorTools
import pandas
from evaluate_dygrag import Evaluator

ap = argparse.ArgumentParser()
ap.add_argument("--agent", choices=["A2", "A4", "A5"], required=True); ap.add_argument("--tag", required=True); ap.add_argument("--prompt", default="extra_m1_v2")
ap.add_argument("--profile", default="surplus_gpt_4o_mini"); ap.add_argument("--collection", default="")
ap.add_argument("--n", type=int, default=0, help="0 = cả 90 câu; >0 = n câu đầu (chạy thử)"); ap.add_argument("--workers", type=int, default=20)
ap.add_argument("--no-refuse", action="store_true", help="đổi dòng báo lượt cuối của vòng lặp (BUDGET_LAST, bảo nói cannot be determined) thành luôn đưa đáp án; chỉ trong script này, loop.py và M1 không đổi")
ap.add_argument("--fix-read-chunk", action="store_true", help="mô tả read_chunk nói rõ chunk_id là chuỗi sau số thứ hạng (vd /wiki/Trang#3), không phải số thứ hạng; chỉ trong script này, vector_tools.py và M1 không đổi")
ap.add_argument("--corpus", default="data/text_corpus_extra", help="A5: kho văn bản thuần của 174 trang extra (grep, list_pages, read_page); dựng bằng build_corpus, không dùng data/text_corpus của M1")
ap.add_argument("--set", choices=["dev90", "new100", "testhard"], default="dev90", help="testhard = 2.613 câu của DyG-RAG (Question.json, gold = answer, kho tam_chunks_extra_dygtest); dev90 = 90 câu đã dùng tune agent; new100 = 100 câu dev.hard mới (questions_n100.jsonl), chưa dùng để tune agent")
ap.add_argument("--preset", choices=["v2"], default="", help="v2 = cấu hình chốt cho extra: prompt agent_extra_m1_v2 (= nội dung agent_extra_m1_v0 trong archive), --no-refuse và --fix-read-chunk bật sẵn")
ap.add_argument("--max-steps", type=int, default=5); ap.add_argument("--no-stream", action="store_true")
a = ap.parse_args()
if a.preset == "v2": a.prompt, a.no_refuse, a.fix_read_chunk = "extra_m1_v2", True, True
a.collection = a.collection or ("tam_chunks_extra_dygtest" if a.set == "testhard" else "tam_chunks_extra_c80_m3")
T_NOW = "2026-12-02"
OUT = ROOT / "local/tune_ingest/out"; OUT.mkdir(parents=True, exist_ok=True)
if a.no_refuse:
    import tam.agents.loop as _loop
    _loop.BUDGET_LAST = ("[This is your last call and tools are no longer available. Answer now from the passages you have read, citing their ids and a short quote. "
                         "Always give an answer: if they do not state the asked time exactly, give the nearest state that holds or the entity connected to the thing asked about; never say it cannot be determined.]")
cfg = load_config(); run_dir = setup_logging(cfg)
import faulthandler; _fh = open(run_dir / 'stacks.log', 'w'); faulthandler.dump_traceback_later(600, repeat=True, file=_fh)   # nếu treo, cứ 10 phút ghi ngăn xếp mọi luồng để chẩn đoán
llm = get_llm(cfg, a.profile); E = cfg.retrieval_extra.to_dict(masked=False); r = cfg.retrieval

# 1. 90 câu: 50 cũ (seed 42) + 40 mới (loại 50 cũ, seed 7), như answer_run_par.py
pids = {l.strip() for l in open(ROOT / "local/tune_ingest/pages_C80.txt") if l.strip()}
seen, uniq = set(), []
for q in (json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")):
    if q["page_id"] in pids and q["question"] not in seen: seen.add(q["question"]); uniq.append(q)
old = random.Random(42).sample(uniq, 50); oldq = {q["question"] for q in old}
new = random.Random(7).sample([q for q in uniq if q["question"] not in oldq], 40)
assert not ({q["question"] for q in new} & oldq)
qs = old + new
if a.set == "new100": qs = [json.loads(l) for l in open(ROOT / "local/tune_ingest/questions_n100.jsonl")]
if a.set == "testhard":   # câu hỏi và đáp án của DyG-RAG (một đáp án mỗi câu), mẫu ngẫu nhiên seed 1 khi --n > 0 như dyg_run.py
    qs = [dict(question=q["question"], targets=[q["answer"]], id=q["id"]) for q in json.load(open(ROOT / "dataset/external/dyg_rag/TimeQA/Question.json"))]
    if a.n: qs = random.Random(1).sample(qs, a.n)
elif a.n: qs = qs[:a.n]
def gold(q):
    t = q["targets"]; t = t if isinstance(t, list) else json.loads(t.replace("'", '"'))
    return " | ".join(t)

# 2. công cụ: y nguyên M1 (vector_search, read_chunk; A4 thêm temporal_search, mode range)
store = QdrantStore.from_config(cfg, get_embedder_named(cfg, E["dense"]), a.collection)
import threading; _slock = threading.Lock(); _search = store.search   # embedder BGE-M3 trên GPU: tuần tự hóa (50 luồng)
def _locked_search(*x, **k):
    with _slock: return _search(*x, **k)
store.search = _locked_search
retr = None
if a.agent in ("A4", "A5"):
    st = dict(w1=E["w1"], w2=E["w2"], w3=0.0, decay_lambda=E["decay_lambda"], rrf_k=r.rrf_k, top_n=E["top_n"], top_k=50, end_mode=E["end_mode"], open_decay=E["open_decay"],
              neighbor_window=0, t_unknown=E["t_unknown"], sparse_weight=E["sparse_weight"], decay_from=E["decay_from"], time_mode=E["time_mode"], overlap=E["overlap"],
              page_expand="none", page_top=3, page_per=2, rerank_top=E["rerank_top"], rerank_mode=E["rerank_mode"], rerank_alpha=0.5, rerank_pool=E["rerank_pool"],
              rerank_time=E["rerank_time"], rerank_norm=E["rerank_norm"], rerank_temporal=E["rerank_temporal"], inferred_factor=1.0)
    retr = TemporalRetriever(store, reranker=STCrossEncoderReranker(E["reranker"], cache_dir=r.get("rerank_cache_dir"), score_cache=None), **st)   # như M1: không cache điểm
    import threading; _lock = threading.Lock(); _ret = retr.retrieve   # GPU và sqlite của reranker không an toàn đa luồng: tuần tự hóa truy xuất
    def _locked(q, _ret=_ret):
        with _lock: return _ret(q)
    retr.retrieve = _locked
tools = VectorTools(store, retr, k_cap=50, show_time=True, max_neighbors=5, temporal_mode="range").tools()
if a.fix_read_chunk:   # kết quả hiển thị "1. /wiki/X#0 (...)": agent hay lấy số thứ hạng "1." làm chunk_id (115/155 lệnh read_chunk của A4 v0nr)
    from pydantic import BaseModel as _BM, Field as _F
    from tam.tools.base import AgentTool as _AT
    class ReadChunkFixed(_BM):
        chunk_id: str = _F(description="Chunk id exactly as printed in the search results after the rank number, for example /wiki/Some_Page#3 (the whole text up to the first space). Never the rank number alone.")
        neighbors: int = _F(default=0, ge=0, description="Also return this many chunks before and after it in the same page.")
    tools = [(_AT(t.name, t.description + " The chunk id is the page path and number, such as /wiki/Some_Page#3, not the rank 1, 2, 3.", ReadChunkFixed, t.fn) if t.name == "read_chunk" else t) for t in tools]
if a.agent == "A5":   # như M1: A5 = kiểu C = công cụ kho vector (kèm temporal_search) + công cụ văn bản (list_pages, grep, read_page)
    from tam.tools.text_corpus import TextCorpus
    from tam.tools.text_tools import text_tools
    tools = tools + text_tools(TextCorpus.load(ROOT / a.corpus))
cache = SqliteCache(ROOT / f"data/llm_cache/agent_extra_{a.agent}_{a.tag}/cache.sqlite", threadsafe=True)
prof = cfg.llm.profiles[a.profile]
agent = AgentLoop(llm, tools, load_system_prompt(T_NOW, a.prompt), budget_notice=True, cache=cache, cache_model=str(prof.get("cache_model") or prof.get("model_id") or a.profile),
                  cache_salt="0", max_steps=a.max_steps, max_total_tokens=200_000, stream=not a.no_stream, model_name=a.profile, log_prompts="off")
(run_dir / "run_meta.json").write_text(json.dumps(dict(agent=a.agent, tag=a.tag, prompt=a.prompt, tools=[t.name for t in tools], model=str(prof.get("model_id")), collection=a.collection,
                                                        max_steps=a.max_steps, n=len(qs), workers=a.workers, t_now=T_NOW), indent=1))

# 3. chạy
def parse(ans):
    if not ans: return ""
    m = re.search(r"Answer:\s*(.*?)(?:\n\s*Basis:|$)", ans, re.S | re.I)
    return (m.group(1) if m else ans).strip()
def run_one(i):
    t0 = time.perf_counter(); run = agent.run(qs[i]["question"], query_id=f"q{i:03d}")
    return run, time.perf_counter() - t0
t_all = time.perf_counter()
with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run_one, range(len(qs))))
wall = time.perf_counter() - t_all

# 4. chấm + chỉ số
df = pandas.DataFrame([{"output": parse(run.answer), "answer": gold(q)} for q, (run, _) in zip(qs, res)])
sc, df = Evaluator().short_eval(df)
rows = []
for i, (q, (run, w)) in enumerate(zip(qs, res)):
    g = Evaluator().normalize_answer(gold(q)); seen_gold = any(g and g in Evaluator().normalize_answer(t) for _, t in (run.tool_texts or []))
    rows.append(dict(i=i, q=q["question"], gold=gold(q), pred=parse(run.answer), raw=run.answer, acc=int(df.iloc[i]["accuracy"]), stop=run.stop_reason, steps=run.steps, tool_calls=run.tool_calls,
                     tin=run.input_tokens, tout=run.output_tokens, cached_in=run.cached_input_tokens, llm_s=round(run.llm_time_s, 2), tool_s=round(run.tool_time_s, 2), wall_s=round(w, 2),
                     saw_gold_text=seen_gold, ttft_s=[round(t, 3) for t in run.ttft_s], cache_hits=run.cache_hits, retry_wait_s=round(run.retry_wait_s, 3), attempts=run.attempts,
                     gold_text_step=next((st for st, t in (run.tool_texts or []) if g and g in Evaluator().normalize_answer(t)), None)))
with (run_dir / 'tool_texts.jsonl').open('w', encoding='utf-8') as f:   # văn bản công cụ trả về, như M1
    for q, (run, _) in zip(qs, res): f.write(json.dumps(dict(question=q['question'], tool_texts=run.tool_texts), ensure_ascii=False) + '\n')
n = len(qs); lp = run_dir / llm_metrics.FILE_NAME
def mean(k): return round(sum(x[k] for x in rows) / n, 2)
summary = dict(agent=a.agent, tag=a.tag, prompt=a.prompt, n=n, accuracy=round(sc["accuracy"], 2), recall=round(sc["recall"], 2), precision=round(sc["precision"], 2), f1=round(sc["f1"], 2), em=round(sc["em"], 2),
               saw_gold_text=round(100 * sum(x["saw_gold_text"] for x in rows) / n, 1), stop_reasons={s: sum(1 for x in rows if x["stop"] == s) for s in {x["stop"] for x in rows}},
               steps_mean=mean("steps"), tool_calls_mean=mean("tool_calls"), tin_mean=mean("tin"), tout_mean=mean("tout"), cached_in_mean=mean("cached_in"), llm_s_mean=mean("llm_s"), tool_s_mean=mean("tool_s"), wall_s_mean=mean("wall_s"),
               wall_total_s=round(wall, 1), cache=[cache.hits, cache.misses], llm=llm_metrics.summarize(lp) if lp.exists() else None, run_dir=str(run_dir))
json.dump(dict(summary=summary, rows=rows), open(OUT / f"agent_{a.agent}_{a.tag}.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in summary.items() if k != "llm"}, indent=1, ensure_ascii=False))
