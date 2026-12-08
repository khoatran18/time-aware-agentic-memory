"""Agent M2 trên ECT-QA Bảng III (tune trên 50 câu cũ): AgentLoop + công cụ search_events / timeline / coverage (agent_tools.py), chấm bằng judge j2 như pipeline.
    python scripts/ect_extra_m2/agent_run.py --tag v1 [--idx local/profiler/tune50_idx.json] [--max-steps 8] [--prompt extra_m2] [--limit N]
Không có profiler, không khớp công ty bằng mã: agent chỉ nhận câu hỏi thô; mã công ty, định dạng quý, định dạng event_id, track nằm trong prompt và mô tả công cụ.
GPT-4o-mini qua `surplus_gpt_4o_mini`; cache agent `data/llm_cache/agent_extra_m2_<tag>/`, judge `data/llm_cache/judge_extra_m2_elem` (chung với rejudge.py).
Ghi vào local/ect_run/agent_<tag>/: rows.jsonl (một câu một dòng, gồm vết công cụ), summary.json; bản so với pipeline K = 5 và K = 20 trên cùng các câu."""
import argparse, json, re, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from tam.agents.loop import AgentLoop, load_system_prompt
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured
from answer_run import f1, rouge_l, llm_stats, stage, llm_block, dist, PRICE_IN, PRICE_OUT
from rejudge import Elem, fr, agg
from agent_tools import EctTools
from ect_cfg import questions, PIPE_TAG


def parse(text):
    """'Checks: ... Refusal: yes|no  Answer: ...' -> (refusal, answer, checks)."""
    t = text or ""
    ans = re.search(r"Answer:\s*(.*)$", t, re.S | re.I); ref = re.search(r"Refusal:\s*(yes|no)", t, re.I); chk = re.search(r"Checks:\s*(.*?)(?:\n\s*Refusal:|$)", t, re.S | re.I)
    return (bool(ref and ref.group(1).lower() == "yes"), (ans.group(1) if ans else t).strip(), (chk.group(1).strip() if chk else None))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True); ap.add_argument("--idx", default="local/profiler/tune50_idx.json"); ap.add_argument("--prompt", default="extra_m2"); ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--workers", type=int, default=20); ap.add_argument("--limit", type=int); ap.add_argument("--profile", default="surplus_gpt_4o_mini"); ap.add_argument("--retries", type=int, default=8); ap.add_argument("--text", action="store_true", help="agent CHỈ TEXT: đọc thẳng transcript (agent_text_tools.TextTools: list_files, grep, read_file), không vector, không graph; dùng --prompt extra_m2_text (t3) hoặc extra_m2_text_t4 (t4)"); ap.add_argument("--no-timeline", action="store_true", help="ablation: bỏ công cụ timeline (dùng kèm --prompt extra_m2_v3_notimeline)")
    a = ap.parse_args(); t_run = time.perf_counter()
    cfg = load_config(); run_dir = setup_logging(cfg); out = ROOT / "local/ect_run" / f"agent_{a.tag}"; out.mkdir(parents=True, exist_ok=True)
    qs = questions(); ids = list(range(len(qs))) if a.idx == "all" else json.loads((ROOT / a.idx).read_text()); ids = ids[:a.limit]
    llm = get_llm(cfg, a.profile); prof = cfg.llm.profiles[a.profile]
    if a.text:
        from agent_text_tools import TextTools; T = TextTools()
    else: T = EctTools(cfg)
    tools = [t for t in T.tools() if not (a.no_timeline and t.name == "timeline")]
    cache = SqliteCache(ROOT / f"data/llm_cache/agent_extra_m2_{a.tag}/cache.sqlite", threadsafe=True)
    agent = AgentLoop(llm, tools, load_system_prompt("2026-12-04", a.prompt), budget_notice=True, cache=cache, cache_model=str(prof.get("cache_model") or prof.get("model_id") or a.profile), cache_salt="0",
                      max_steps=a.max_steps, max_total_tokens=200_000, stream=False, model_name=a.profile, log_prompts="off")
    (run_dir / "run_meta.json").write_text(json.dumps(dict(tag=a.tag, prompt=a.prompt, tools=[t.name for t in tools], model=str(prof.get("model_id")), max_steps=a.max_steps, n=len(ids), workers=a.workers, thinking="not applicable (gpt-4o-mini)"), indent=1))
    cj = llm.with_structured_output(Elem); sys_j = prompt_path("judge_extra_m2").read_text(encoding="utf-8"); cache_j = SqliteCache(ROOT / "data/llm_cache/judge_extra_m2_elem/cache.sqlite", threadsafe=True)

    def run(i):
        q = qs[i]; r = agent.run(q["question"], query_id=f"agent-{i}")
        for n in range(1, a.retries + 1):             # Surplus lúc có lúc không (404 minimum_discount_not_met): lượt đã xong nằm trong cache nên chạy lại chỉ gọi tiếp phần còn thiếu
            if r.stop_reason != "llm_error": break
            time.sleep(15 * n); r = agent.run(q["question"], query_id=f"agent-{i}")
        refusal, ans, chk = parse(r.answer); row = dict(idx=i, question=q["question"], question_type=q["question_type"], reasoning_type=q["reasoning_type"], gold=q["answer"],
            group="ans" if q["evidence_list"] else "unans", subset="all" if a.idx == "all" else "tune50", answer=ans, refusal_flag=refusal, checks=chk, raw=r.answer, stop=r.stop_reason, steps=r.steps, tool_calls=r.tool_calls, tin=r.input_tokens, tout=r.output_tokens,
            cached_in=r.cached_input_tokens, llm_s=round(r.llm_time_s, 2), tool_s=round(r.tool_time_s, 2), wall_s=round(r.wall_s, 2), agent_cache_hits=r.cache_hits, n_chunks=len(r.chunk_ids),
            trace=[dict(step=s, text=t) for s, t in r.tool_texts])
        row["rouge_l"] = rouge_l(ans, q["answer"]); row["f1"] = f1(ans, q["answer"])
        if r.stop_reason != "answer" or not r.answer: row["error"] = f"stop={r.stop_reason}"; return row
        with query_context(f"agentjudge-{i}"):
            for n in range(a.retries + 1):                # judge cũng dính 404 của Surplus: thử lại có chờ
                try:
                    v = invoke_structured(llm, cj, Elem, [("system", sys_j), ("human", f"Question: {q['question']}\nGold answer: {q['answer']}\nModel answer: {'(refused) ' if refusal else ''}{ans}")], cache=cache_j)
                    row["e"] = v.model_dump(); row["f"] = fr(row["e"], row["group"]); row.pop("error", None); break
                except Exception as ex: row["error"] = repr(ex)[:150]; time.sleep(15 * (n + 1))
        return row
    with ThreadPoolExecutor(a.workers) as ex: rows = list(ex.map(run, ids))
    (out / "rows.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    ok = [r for r in rows if "f" in r]; bad = [r for r in rows if "f" not in r]
    for r in bad: r.setdefault("e", dict(n_correct=0, n_incorrect=1, n_correct_refusal=0, n_wrong_refusal=0, n_missing=0)); r["f"] = fr(r["e"], r["group"])   # không có câu trả lời hợp lệ: tính sai (1 yếu tố sai)
    sel = lambda g: [r for r in rows if g is None or r["group"] == g]
    res = lambda rs: None if not rs else dict(**agg(rs), rouge_l=round(st.mean(r["rouge_l"] for r in rs), 4), f1=round(st.mean(r["f1"] for r in rs), 4))
    pipe = {}
    for K in (5, 20):
        P = [json.loads(l) for l in (ROOT / f"local/ect_run/{PIPE_TAG}/k{K}_j2.jsonl").read_text().splitlines()]; P = [p for p in P if p["idx"] in set(ids)]
        pipe[f"k{K}"] = dict(all=res(P), answerable=res([p for p in P if p["group"] == "ans"]), unanswerable=res([p for p in P if p["group"] == "unans"]))
    S = llm_stats(run_dir); mean = lambda k: round(st.mean(r[k] for r in rows), 2)
    tin, tout = sum(r["tin"] for r in rows), sum(r["tout"] for r in rows)
    summ = dict(tag=a.tag, prompt=a.prompt, n=len(rows), judge_failed_or_no_answer=len(bad), stop={s: sum(1 for r in rows if r["stop"] == s) for s in {r["stop"] for r in rows}}, wall_s=round(time.perf_counter() - t_run, 1),
                agent=dict(all=res(rows), answerable=res(sel("ans")), unanswerable=res(sel("unans"))), pipeline_same_questions=pipe,
                cost=dict(steps_mean=mean("steps"), tool_calls_mean=mean("tool_calls"), tin_mean=mean("tin"), tout_mean=mean("tout"), llm_s_mean=mean("llm_s"), tool_s_mean=mean("tool_s"), wall_s=dist([r["wall_s"] for r in rows]),
                          est_usd_list_price=round(tin * PRICE_IN / 1e6 + tout * PRICE_OUT / 1e6, 4), tools_called=T.stats),
                refusals=dict(agent_refused=sum(1 for r in rows if r["refusal_flag"]), unans_refused=sum(1 for r in sel("unans") if r["refusal_flag"]), ans_refused=sum(1 for r in sel("ans") if r["refusal_flag"])), run_dir=str(run_dir))
    (out / "summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False)); print(json.dumps({k: summ[k] for k in ("n", "judge_failed_or_no_answer", "stop", "agent", "pipeline_same_questions", "cost", "refusals")}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
