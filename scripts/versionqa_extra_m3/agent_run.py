"""Chạy agent M3 extra trên VersionQA-Software, chấm bằng judge v4 như pipeline (query_run.py).
    python scripts/versionqa_extra_m3/agent_run.py --agent a --set tune50 --out-dir local/versionqa/agent_a_tune50     # 50 câu cũ của pipeline (mẫu 20 + mẫu 30, hợp)
    python scripts/versionqa_extra_m3/agent_run.py --agent b --ids 0 100 200 300 --out-dir local/versionqa/agent_b_t4  # chỉ số dòng trong evaluation_set.csv
  --agent a: vector + graph (agent_tools.M3Tools, prompt chung agent_extra_m3.md); --agent c: chỉ vector (không graph: bỏ get_changes và section_history, giữ list_documents, list_versions, search_content); --agent b: file text thuần (FileTools, prompt chung agent_extra_m3.md). Agent chỉ nhận câu hỏi thô (không có bước phân loại của pipeline).
Model trả lời theo llm.roles.answer_extra_m3 (gpt-5.4-mini, thinking tắt), judge theo llm.roles.judge_extra_m3 (gpt-5.4) cùng prompt v4 và cache với pipeline; trần `--max-steps` 5 (chốt 2026-12-08), `max_total_tokens` 200.000.
Cache agent: data/llm_cache/agent_extra_m3_<agent>/. Ghi <out-dir>/results.jsonl (kèm vết công cụ) và in bảng theo loại cạnh pipeline (query_run_full_v8) trên cùng câu."""
import argparse, csv, json, sys, threading, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from tam.agents.loop import AgentLoop
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm_for_role
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured
from agent_tools import M3Tools, FileTools


def sample(rows, n):   # như query_run --sample: chia đều theo loại, cách đều; trả chỉ số dòng
    by = defaultdict(list); [by[r["Type"]].append(i) for i, r in enumerate(rows)]; ts = sorted(by); q = [n // len(ts) + (k < n % len(ts)) for k in range(len(ts))]
    return [i for t, m in zip(ts, q) for i in by[t][:: max(1, len(by[t]) // m)][:m]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", choices=["a", "b", "c"], required=True); ap.add_argument("--eval", default="dataset/external/versionqa/software/evaluation/evaluation_set.csv"); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--set", choices=["tune20", "tune50", "all"], help="tune20 = mẫu 20 câu của pipeline (query_run --sample 20); tune50 = hợp của mẫu 20 và mẫu 30 câu (50 câu cũ của pipeline)"); ap.add_argument("--ids", type=int, nargs="+"); ap.add_argument("--max-steps", type=int, default=5)
    ap.add_argument("--workers", type=int, default=20); ap.add_argument("--retries", type=int, default=3); ap.add_argument("--no-judge", action="store_true"); ap.add_argument("--cache-tag", default="")
    a = ap.parse_args(); rows = list(csv.DictReader(open(ROOT / a.eval, encoding="utf-8")))
    ids = a.ids if a.ids else sample(rows, 20) if a.set == "tune20" else sorted(set(sample(rows, 20)) | set(sample(rows, 30))) if a.set == "tune50" else list(range(len(rows))) if a.set == "all" else None
    if ids is None: ap.error("cần --set hoặc --ids")
    cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm_for_role(cfg, "answer_extra_m3"); jllm = get_llm_for_role(cfg, "judge_extra_m3"); prof = cfg.llm.profiles[cfg.llm.roles.to_dict()["answer_extra_m3"]] if hasattr(cfg.llm.roles, "to_dict") else {}
    if a.agent in ("a", "c"):
        import query_run as Q
        w = Q.World(cfg); tools = M3Tools(w, threading.Lock()).tools(graph=a.agent == "a"); system = prompt_path("agent_extra_m3").read_text(encoding="utf-8")
    else:
        tools = FileTools().tools(); system = prompt_path("agent_extra_m3").read_text(encoding="utf-8")
    cache = SqliteCache(ROOT / f"data/llm_cache/agent_extra_m3_{a.agent}{a.cache_tag}/cache.sqlite", threadsafe=True)
    agent = AgentLoop(llm, tools, system, budget_notice=True, cache=cache, cache_model="gpt-5.4-mini", cache_salt="0", max_steps=a.max_steps, max_total_tokens=200_000, stream=False, model_name="surplus_gpt_5_4_mini", log_prompts="off")
    from query_run import Verdict
    jc = jllm.with_structured_output(Verdict); sys_j = prompt_path("judge_extra_m3").read_text(encoding="utf-8"); jcache = SqliteCache(ROOT / "data/llm_cache/surplus_gpt54_judge_m3/cache.sqlite", threadsafe=True)
    (run_dir / "run_meta.json").write_text(json.dumps(dict(agent=a.agent, tools=[t.name for t in tools], max_steps=a.max_steps, n=len(ids), ids=ids, workers=a.workers, thinking="off (reasoning_effort none)"), indent=1))

    def one(i):
        r = rows[i]; q = r["Question"]; out = dict(i=i, type=r["Type"], question=q, gold=r["Answer"])
        run = agent.run(q, query_id=f"agent{a.agent}-{i}")
        for n in range(1, a.retries + 1):
            if run.stop_reason != "llm_error": break
            time.sleep(10 * n); run = agent.run(q, query_id=f"agent{a.agent}-{i}")
        out.update(answer=run.answer, stop=run.stop_reason, steps=run.steps, tool_calls=run.tool_calls, tin=run.input_tokens, tout=run.output_tokens, cached_in=run.cached_input_tokens, wall_s=round(run.wall_s, 2), llm_s=round(run.llm_time_s, 2), tool_s=round(run.tool_time_s, 2), agent_cache_hits=run.cache_hits, tools=[dict(step=e.get("step"), tool=e["tool"], args=e.get("args"), ok=e.get("ok"), error=e.get("error")) for e in run.trace if e.get("event") == "tool"], texts=[dict(step=s, text=t) for s, t in run.tool_texts], trace=run.trace)
        if not run.answer: out["error"] = f"stop={run.stop_reason}"; out["correct"] = False; return out
        if a.no_judge: return out
        with query_context(f"agentjudge-{i}"):
            for n in range(a.retries + 1):
                try:
                    v = invoke_structured(jllm, jc, Verdict, [("system", sys_j), ("human", f"Question: {q}\n\nReference answer: {r['Answer']}\n\nGenerated answer: {run.answer}")], cache=jcache)
                    if v is not None: out["correct"], out["reason"] = v.correct, v.reason; break
                except Exception as e: out["error"] = repr(e)[:120]
                time.sleep(10 * (n + 1))
        return out

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(one, ids))
    od = ROOT / a.out_dir; od.mkdir(parents=True, exist_ok=True); (od / "results.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in res) + "\n")
    pipe = {}
    pf = ROOT / "local/versionqa/query_run_full_v8/results.jsonl"
    if pf.exists(): pipe = {int(x["i"]): x for x in map(json.loads, pf.read_text().splitlines())}
    print(f"xong {len(res)} câu, {time.time() - t0:.0f}s | log {run_dir} | dừng: {dict(Counter(x['stop'] for x in res))} | lỗi: {dict(Counter(x.get('error') for x in res if x.get('error')))}")
    print(f"{'Loại':36} {'số câu':>6} {'agent':>6} {'pipeline':>9} {'bước':>5} {'công cụ':>8} {'token vào':>10} {'ra':>7}")
    for t in sorted({x["type"] for x in res}) + [None]:
        g = [x for x in res if t is None or x["type"] == t]; n = len(g); ok = sum(bool(x.get("correct")) for x in g); po = sum(bool(pipe.get(x["i"], {}).get("correct")) for x in g)
        print(f"{t or 'Tổng':36} {n:6} {ok / n:6.3f} {po / n:9.3f} {sum(x['steps'] for x in g) / n:5.2f} {sum(x['tool_calls'] for x in g) / n:8.2f} {sum(x['tin'] for x in g) / n:10.0f} {sum(x['tout'] for x in g) / n:7.0f}")
    print("công cụ được gọi:", dict(Counter(t["tool"] for x in res for t in x["tools"])), "| công cụ lỗi:", sum(1 for x in res for t in x["tools"] if not t["ok"]))
    import statistics as st
    def dist(v): v = sorted(v); return dict(mean=round(st.mean(v), 2), p50=round(v[len(v) // 2], 2), p90=round(v[int(len(v) * 0.9)], 2), max=round(v[-1], 2))
    tin, tout, tcache = sum(x["tin"] for x in res), sum(x["tout"] for x in res), sum(x["cached_in"] for x in res)
    by = {}
    for t in sorted({x["type"] for x in res}):
        g = [x for x in res if x["type"] == t]; by[t] = dict(n=len(g), agent_correct=sum(bool(x.get("correct")) for x in g), pipeline_correct=sum(bool(pipe.get(x["i"], {}).get("correct")) for x in g), steps=round(st.mean(x["steps"] for x in g), 2), tool_calls=round(st.mean(x["tool_calls"] for x in g), 2), tin=round(st.mean(x["tin"] for x in g)), tout=round(st.mean(x["tout"] for x in g)))
    summ = dict(agent=a.agent, n=len(res), correct=sum(bool(x.get("correct")) for x in res), pipeline_correct_same_questions=sum(bool(pipe.get(x["i"], {}).get("correct")) for x in res), max_steps=a.max_steps, wall_s=round(time.time() - t0, 1), by_type=by,
                stop=dict(Counter(x["stop"] for x in res)), hit_step_cap=sum(1 for x in res if x["steps"] >= a.max_steps), steps=dist([x["steps"] for x in res]), tool_calls=dist([x["tool_calls"] for x in res]), tools_used=dict(Counter(t["tool"] for x in res for t in x["tools"])),
                tool_errors=sum(1 for x in res for t in x["tools"] if not t["ok"]), tokens=dict(input=tin, output=tout, cached_input=tcache, input_mean=round(tin / len(res)), output_mean=round(tout / len(res))), latency_s=dict(wall=dist([x["wall_s"] for x in res]), llm=dist([x["llm_s"] for x in res]), tool=dist([x["tool_s"] for x in res])),
                agent_cache_hits=sum(x["agent_cache_hits"] for x in res), no_answer=sum(1 for x in res if not x["answer"]), judge_errors=sum(1 for x in res if x.get("error")), run_dir=str(run_dir), thinking="off (reasoning_effort none)", answer_model="gpt-5.4-mini", judge_model="gpt-5.4")
    (od / "summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False)); print(json.dumps({k: summ[k] for k in ("n", "correct", "pipeline_correct_same_questions", "hit_step_cap", "steps", "tool_calls", "tokens", "latency_s", "agent_cache_hits", "tool_errors")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
