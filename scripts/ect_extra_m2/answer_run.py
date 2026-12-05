"""Chạy đủ pipeline M2 trên Bảng III (656 câu): khớp công ty -> profiler -> truy xuất (Qdrant + Neo4j) -> trả lời -> chấm; đo đủ metric.
    python scripts/ect_extra_m2/answer_run.py --stage profile              # profiler cho 656 câu (dùng chung cho mọi K)
    python scripts/ect_extra_m2/answer_run.py --stage answer --k 5         # truy xuất + trả lời + chấm cho K = 5 (rồi --k 20)
Ghi vào local/ect_run/<tag>/: profiles.jsonl, k<K>.jsonl (một câu một dòng), summary_k<K>.json (số tổng hợp), summary_profile.json.
Metric mỗi câu: nhãn judge (correct/incorrect/refusal), ROUGE-L và F1 (token) so đáp án vàng (câu trả lời được), số sự kiện, token ngữ cảnh,
thời gian từng bước (khớp công ty, profiler, nhúng câu hỏi, Qdrant, Neo4j mở rộng/lấy trường, trả lời, chấm), token vào/ra/cache của từng lần gọi LLM, trúng cache cục bộ.
Dòng trúng cache cục bộ của một bước LLM thì token/thời gian của bước đó để trống (là của lần chạy gốc, không phải lần này), và không tính vào thống kê thời gian.
Mọi lần gọi LLM đi qua cache (data/llm_cache/profiler_extra_m2, answer_extra_m2, judge_extra_m2); GPT-4o-mini qua `surplus_gpt_4o_mini`, thinking không áp dụng."""
import argparse, json, re, statistics as st, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured
from company_match import build_aliases, load_companies, match
from profile_tune import Profile
from answer_tune import Ans, Verdict, header
from retrieve import Retriever
from ect_cfg import questions

PRICE_IN, PRICE_OUT = 0.15, 0.60          # USD / 1M token, giá niêm yết GPT-4o-mini (ước lượng, không phải hóa đơn Surplus)


def f1(pred, gold):
    """F1 mức token như paper (khớp Bảng XII: 0,500 và 0,632): chữ thường, tách theo khoảng trắng, không bỏ dấu câu."""
    p, g = (pred or "").lower().split(), (gold or "").lower().split()
    c = sum((Counter(p) & Counter(g)).values())
    if not p or not g or c == 0: return 0.0
    pr, rc = c / len(p), c / len(g); return 2 * pr * rc / (pr + rc)


def rouge_l(pred, gold):
    """ROUGE-L F như thư viện rouge của Google (khớp Bảng XII: 0,583 và 0,720): chữ thường, ký tự không phải chữ-số thành khoảng trắng, độ dài chuỗi con chung dài nhất."""
    p, g = re.sub(r"[^a-z0-9]+", " ", (pred or "").lower()).split(), re.sub(r"[^a-z0-9]+", " ", (gold or "").lower()).split()
    if not p or not g: return 0.0
    dp = [[0] * (len(g) + 1) for _ in range(len(p) + 1)]
    for i in range(len(p)):
        for j in range(len(g)): dp[i + 1][j + 1] = dp[i][j] + 1 if p[i] == g[j] else max(dp[i][j + 1], dp[i + 1][j])
    l = dp[-1][-1]
    if l == 0: return 0.0
    pr, rc = l / len(p), l / len(g); return 2 * pr * rc / (pr + rc)


def llm_stats(run_dir):
    """query_id -> {cache_hit, wall_s, input_tokens, output_tokens, cached_input_tokens, llm_time_s, attempts} đọc từ llm_calls.jsonl của lần chạy."""
    d = defaultdict(lambda: dict(cache_hit=None, wall_s=None, input_tokens=0, output_tokens=0, cached_input_tokens=0, llm_time_s=0.0, attempts=0, n_calls=0))
    f = Path(run_dir) / "llm_calls.jsonl"
    if not f.exists(): return d
    for l in open(f):
        o = json.loads(l); t = d[o["query_id"]]
        if o.get("kind") == "invoke": t["cache_hit"] = bool(o.get("cache_hit")); t["wall_s"] = o.get("e2e_s")
        elif o.get("kind") == "llm_call":
            t["input_tokens"] += o.get("input_tokens") or 0; t["output_tokens"] += o.get("output_tokens") or 0; t["cached_input_tokens"] += o.get("cached_input_tokens") or 0
            t["llm_time_s"] += o.get("e2e_s") or 0.0; t["attempts"] += o.get("attempts") or 0; t["n_calls"] += 1
    return d


def stage(t):
    """Một bước LLM: trúng cache cục bộ thì để trống token/thời gian."""
    if t is None or t["cache_hit"] is None: return dict(cache_hit=None, wall_s=None, input_tokens=None, output_tokens=None, cached_input_tokens=None, llm_time_s=None, attempts=None)
    if t["cache_hit"]: return dict(cache_hit=True, wall_s=None, input_tokens=None, output_tokens=None, cached_input_tokens=None, llm_time_s=None, attempts=0)
    return dict(cache_hit=False, **{k: t[k] for k in ("wall_s", "input_tokens", "output_tokens", "cached_input_tokens", "llm_time_s", "attempts")})


def dist(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs: return None
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return dict(n=len(xs), mean=round(st.mean(xs), 4), p50=round(q(.5), 4), p90=round(q(.9), 4), p99=round(q(.99), 4), max=round(xs[-1], 4))


def llm_block(rows, key):
    s = [r[key] for r in rows if r.get(key)]; nc = [x for x in s if x["cache_hit"] is False]
    ti, to = sum(x["input_tokens"] for x in nc), sum(x["output_tokens"] for x in nc)
    return dict(questions=len(s), cache_hit=sum(1 for x in s if x["cache_hit"]), fresh_calls=len(nc), input_tokens=ti, output_tokens=to, cached_input_tokens=sum(x["cached_input_tokens"] for x in nc),
                est_cost_usd_list_price=round(ti * PRICE_IN / 1e6 + to * PRICE_OUT / 1e6, 4), attempts=sum(x["attempts"] for x in nc), retried=sum(1 for x in nc if (x["attempts"] or 0) > 1),
                wall_s=dist([x["wall_s"] for x in nc]), input_tokens_per_q=dist([x["input_tokens"] for x in nc]), output_tokens_per_q=dist([x["output_tokens"] for x in nc]))


def rates(rows):
    n = len(rows); c = Counter(r["label"] for r in rows)
    ans = [r for r in rows if r["group"] == "ans"]; un = [r for r in rows if r["group"] == "unans"]
    ca = Counter(r["label"] for r in ans); cu = Counter(r["label"] for r in un)
    return dict(n=n, answerable=len(ans), unanswerable=len(un),
                overall=dict(correct=c["correct"], refusal=c["refusal"], incorrect=c["incorrect"], correct_rate=round(c["correct"] / n, 4) if n else None, refusal_rate=round(c["refusal"] / n, 4) if n else None, incorrect_rate=round(c["incorrect"] / n, 4) if n else None),
                answerable_only=dict(correct=ca["correct"], refusal=ca["refusal"], incorrect=ca["incorrect"], correct_rate=round(ca["correct"] / len(ans), 4) if ans else None, refusal_rate=round(ca["refusal"] / len(ans), 4) if ans else None, incorrect_rate=round(ca["incorrect"] / len(ans), 4) if ans else None,
                                     rouge_l=round(st.mean(r["rouge_l"] for r in ans), 4) if ans else None, f1=round(st.mean(r["f1"] for r in ans), 4) if ans else None),
                unanswerable_only=dict(refused_correctly=cu["refusal"], answered=cu["correct"] + cu["incorrect"], refuse_rate=round(cu["refusal"] / len(un), 4) if un else None))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", choices=["profile", "answer"], required=True); ap.add_argument("--k", type=int, default=5); ap.add_argument("--tag", default="t3_old")
    ap.add_argument("--merge-from", help="tag cũ: câu KHÔNG nằm trong --idx lấy nguyên dòng kết quả cũ (không gọi API), để summary đủ cả tập"); ap.add_argument("--workers", type=int, default=16); ap.add_argument("--retries", type=int, default=8); ap.add_argument("--idx", help="file JSON liệt kê chỉ số câu cần chạy (mặc định: cả 656)"); ap.add_argument("--no-graph", action="store_true", help="ablation: bỏ bước mở rộng [TIẾP_THEO] của Neo4j, giữ vector + bộ lọc"); ap.add_argument("--limit", type=int); ap.add_argument("--budget", type=int, default=12000)
    a = ap.parse_args()
    cfg = load_config(); run_dir = setup_logging(cfg); out_dir = ROOT / "local/ect_run" / a.tag; out_dir.mkdir(parents=True, exist_ok=True)
    qs = questions(); ids = (json.loads((ROOT / a.idx).read_text()) if a.idx else list(range(len(qs))))[:a.limit]
    comp = load_companies(); al = build_aliases(comp); g91 = set(json.loads((ROOT / "local/profiler/group91_idx.json").read_text()))
    llm = get_llm(cfg, "surplus_gpt_4o_mini"); t_run = time.perf_counter()
    def dev_doc(f): return f.startswith("energy-EOG-") or any(f.startswith(f"{p}-2021-q{q}") for p in ("real_estate-SPG", "information_technology-ADSK_US") for q in (2, 3))

    if a.stage == "profile":
        sys_p = prompt_path("profiler_extra_m2").read_text(encoding="utf-8"); cp = llm.with_structured_output(Profile)
        cache = SqliteCache(ROOT / "data/llm_cache/profiler_extra_m2/cache.sqlite", threadsafe=True)
        def run(i):
            t0 = time.perf_counter(); codes = match(qs[i]["question"], al); m_s = time.perf_counter() - t0
            with query_context(f"prof-{i}"):
                try: p = invoke_structured(llm, cp, Profile, [("system", sys_p), ("human", qs[i]["question"])], cache=cache); err = None
                except Exception as e: p, err = Profile(), repr(e)[:150]
            return dict(idx=i, companies=codes, match_s=m_s, period_start=p.period_start, period_end=p.period_end, tracks=p.tracks, error=err)
        with ThreadPoolExecutor(a.workers) as ex: rows = list(ex.map(run, ids))
        S = llm_stats(run_dir)
        for r in rows: r["profiler"] = stage(S.get(f"prof-{r['idx']}"))
        (out_dir / "profiles.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
        summ = dict(questions=len(rows), wall_s=round(time.perf_counter() - t_run, 1), workers=a.workers, errors=sum(1 for r in rows if r["error"]), no_company=sum(1 for r in rows if not r["companies"]),
                    no_period=sum(1 for r in rows if not r["period_start"] and not r["period_end"]), empty_tracks=sum(1 for r in rows if not r["tracks"]), match_s=dist([r["match_s"] for r in rows]), profiler=llm_block(rows, "profiler"), run_dir=str(run_dir))
        (out_dir / "summary_profile.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False)); print(json.dumps(summ, indent=1, ensure_ascii=False)); return

    prof = {r["idx"]: r for r in map(json.loads, (out_dir / "profiles.jsonl").read_text().splitlines())}
    sys_a = prompt_path("answer_extra_m2").read_text(encoding="utf-8"); sys_j = prompt_path("judge_extra_m2").read_text(encoding="utf-8")
    ca = llm.with_structured_output(Ans); cj = llm.with_structured_output(Verdict)
    cache_a = SqliteCache(ROOT / "data/llm_cache/answer_extra_m2/cache.sqlite", threadsafe=True); cache_j = SqliteCache(ROOT / "data/llm_cache/judge_extra_m2/cache.sqlite", threadsafe=True)
    R = Retriever(cfg, k=a.k, union=False, budget_tokens=a.budget, expand_by="metric", expand=not a.no_graph); K = a.k
    def run(i):                                       # Surplus lúc có lúc không (404 minimum_discount_not_met): thử lại có chờ; bước đã xong nằm trong cache
        for n in range(a.retries + 1):
            row = run_once(i)
            if row.get("label") != "error": return row
            time.sleep(15 * (n + 1))
        return row
    def run_once(i):
        q = qs[i]; pr = prof[i]; names = pr.get("company_names") or [comp[c] for c in pr["companies"]]; n_other = len(pr.get("unresolved") or []); p = dict(period_start=pr["period_start"], period_end=pr["period_end"], tracks=pr["tracks"])
        row = dict(idx=i, question=q["question"], question_type=q["question_type"], reasoning_type=q["reasoning_type"], num_hops=q["num_hops"], gold=q["answer"], group="ans" if q["evidence_list"] else "unans",
                   subset="tuned91" if i in g91 else ("rest_dev_docs" if any(dev_doc(e["ect_filename"]) for e in q["evidence_list"]) else "no_dev"), companies=pr["companies"], unresolved=pr.get("unresolved") or [], period_start=p["period_start"], period_end=p["period_end"], tracks=p["tracks"], k=K, error=None)
        try:
            t0 = time.perf_counter(); out = R.retrieve(q["question"], p["period_start"], p["period_end"], p["tracks"], names, n_other=n_other); row["retrieval_wall_s"] = time.perf_counter() - t0
            row.update(timing=out["timing"], n_pool=out["n_pool"], n_graph=out["n_graph"], n_candidates=len(out["event_ids_all"]), n_events=len(out["events"]), context_tokens_est=out["tokens"], context_tokens_all_est=out["tokens_all"], flags=out["flags"], events_over_budget=out["tokens_all"] > a.budget)
            with query_context(f"ans-k{K}-{i}"):
                r = invoke_structured(llm, ca, Ans, [("system", sys_a), ("human", header(q["question"], names, p, out))], cache=cache_a)
            with query_context(f"judge-k{K}-{i}"):
                v = invoke_structured(llm, cj, Verdict, [("system", sys_j), ("human", f"Question: {q['question']}\nGold answer: {q['answer']}\nModel answer: {'(refused) ' if r.refusal else ''}{r.answer}")], cache=cache_j)
            row.update(answer=r.answer, refusal_flag=r.refusal, label=v.label if v else "invalid", judge_reason=v.reason if v else "judge j1 returned invalid JSON 3 times (answer kept; j2 is the headline judge)", checks=[c.model_dump() for c in r.checks])
            if row["group"] == "ans": row.update(rouge_l=rouge_l("" if r.refusal else r.answer, q["answer"]), f1=f1("" if r.refusal else r.answer, q["answer"]))
        except Exception as e: row.update(error=repr(e)[:200], label="error", answer=None)
        return row
    with ThreadPoolExecutor(a.workers) as ex: rows = list(ex.map(run, ids))
    S = llm_stats(run_dir)
    for r in rows:
        r["answer_llm"] = stage(S.get(f"ans-k{K}-{r['idx']}")); r["judge_llm"] = stage(S.get(f"judge-k{K}-{r['idx']}")); r["profiler"] = prof[r["idx"]]["profiler"]; r["match_s"] = prof[r["idx"]]["match_s"]
        t = r.get("timing") or {}
        fresh = r["answer_llm"]["cache_hit"] is False and r["profiler"]["cache_hit"] is False
        r["query_latency_s"] = (r["match_s"] + r["profiler"]["wall_s"] + t["total_s"] + r["answer_llm"]["wall_s"]) if fresh and t else None   # từ câu hỏi đến đáp án (không gồm chấm), chỉ khi cả hai bước LLM không trúng cache
    if a.merge_from:                                  # câu không chạy lại: giữ dòng cũ (đã có đủ trường timing/token/chấm)
        done = {r["idx"] for r in rows}; keep = [json.loads(l) for l in (ROOT / "local/ect_run" / a.merge_from / f"k{K}.jsonl").read_text().splitlines()]
        rows = sorted(rows + [r for r in keep if r["idx"] not in done], key=lambda r: r["idx"])
    (out_dir / f"k{K}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    ok = [r for r in rows if r["label"] != "error"]; T = [r["timing"] for r in ok]
    ix = {}
    try:
        ij = json.loads(next(Path(ROOT / "output").glob("20261203_181429/summary_ect_ingest.json")).read_text()); ix = dict(ingest_run="output/20261203_181429", cost_usd=ij.get("cost_usd"), llm=ij.get("llm"), events_raw=ij.get("events_raw"), events_pf=ij.get("events_pf"))
    except Exception: pass
    summ = dict(config=dict(k=K, candidates_per_company=3 * K, graph_expand="metric", track_bonus=0.03, union=False, budget_tokens=a.budget, quota_per_company_quarter=2, answer_prompt="answer_extra_m2 (a3)", judge="judge_extra_m2", model="gpt-4o-mini", embed="text-embedding-3-small"),
                questions=len(rows), errors=len(rows) - len(ok), wall_s=round(time.perf_counter() - t_run, 1), workers=a.workers, run_dir=str(run_dir),
                results=dict(all=rates(ok), by_subset={s: rates([r for r in ok if r["subset"] == s]) for s in sorted({r["subset"] for r in ok})},
                             by_question_type={s: rates([r for r in ok if r["question_type"] == s]) for s in sorted({r["question_type"] for r in ok})},
                             by_reasoning_type={s: rates([r for r in ok if r["reasoning_type"] == s]) for s in sorted({r["reasoning_type"] for r in ok})}),
                retrieval=dict(n_events=dist([r["n_events"] for r in ok]), n_pool=dist([r["n_pool"] for r in ok]), n_graph=dist([r["n_graph"] for r in ok]), n_candidates=dist([r["n_candidates"] for r in ok]),
                               context_tokens_est=dist([r["context_tokens_est"] for r in ok]), context_tokens_all_est=dist([r["context_tokens_all_est"] for r in ok]), questions_over_budget=sum(1 for r in ok if r["events_over_budget"]),
                               flags=dict(Counter(f for r in ok for f in r["flags"])), no_company_filter=sum(1 for r in ok if not r["companies"]),
                               time_s=dict(total=dist([t["total_s"] for t in T]), embed_question=dist([t["embed_s"] for t in T]), qdrant=dist([t["qdrant_s"] for t in T]), neo4j_expand=dist([t["neo4j_expand_s"] for t in T]), neo4j_fetch=dist([t["neo4j_fetch_s"] for t in T])),
                               qdrant_queries_per_q=dist([t["n_qdrant"] for t in T]), embed_cache=dict(hits=getattr(R.emb._cache, "hits", None), misses=getattr(R.emb._cache, "misses", None))),
                llm=dict(profiler=llm_block(ok, "profiler"), answer=llm_block(ok, "answer_llm"), judge=llm_block(ok, "judge_llm")),
                latency=dict(query_s=dist([r["query_latency_s"] for r in ok]), note="khớp công ty + profiler + truy xuất + trả lời; chỉ tính câu mà profiler và trả lời không trúng cache cục bộ; không gồm bước chấm"),
                index_cost=ix)
    (out_dir / f"summary_k{K}.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False)); print(json.dumps(dict(results_all=summ["results"]["all"], by_subset={k: v["answerable_only"] | v["unanswerable_only"] for k, v in summ["results"]["by_subset"].items()}, wall_s=summ["wall_s"], errors=summ["errors"]), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
