"""Báo cáo đầy đủ chỉ số của một lần chạy agent_run.py, theo bộ chỉ số của agent M1 (docs/eval/16 mục 3): chất lượng, lượt gọi/câu, token vào/cache/ra, USD, thời gian (E2E, LLM, công cụ,
chờ thử lại), TTFT, lượt đầu thấy chuỗi đáp án, p50/p90/max/tổng. Đọc local/tune_ingest/out/agent_<A>_<tag>.json và llm_calls.jsonl của run_dir; không gọi LLM.
    python docs/eval/17_ingest_prompt_tune/scripts/agent_report.py A4 v0
USD theo giá niêm yết OpenAI GPT-4o-mini (0,15 vào, 0,075 token trúng cache, 0,60 ra, USD/1M token); giá thật qua Surplus không có trong phản hồi nên chưa biết."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
PRICE = dict(inp=0.15, cache=0.075, out=0.60)
def pct(v, q):
    v = sorted(v)
    if not v: return None
    k = (len(v) - 1) * q / 100; f = int(k); c = min(f + 1, len(v) - 1)
    return round(v[f] + (v[c] - v[f]) * (k - f), 3)
def usd(tin, cached, tout): return ((tin - cached) * PRICE["inp"] + cached * PRICE["cache"] + tout * PRICE["out"]) / 1e6
agent, tag = sys.argv[1], sys.argv[2]
d = json.load(open(ROOT / f"local/tune_ingest/out/agent_{agent}_{tag}.json")); s, rows = d["summary"], d["rows"]; n = len(rows)
calls = [json.loads(l) for l in open(Path(s["run_dir"]) / "llm_calls.jsonl")]
calls = [c for c in calls if c.get("kind") == "llm_call"]
ok = [c for c in calls if c.get("ok")]
tin, tout, cached = sum(r["tin"] for r in rows), sum(r["tout"] for r in rows), sum(r["cached_in"] for r in rows)
out = dict(agent=agent, tag=tag, n=n, accuracy=s["accuracy"], recall=s["recall"], precision=s["precision"], f1=s["f1"], em=s["em"], stop=s["stop_reasons"],
           saw_gold_text_pct=s["saw_gold_text"], gold_text_step=dict(p50=pct([r["gold_text_step"] for r in rows if r.get("gold_text_step")], 50), p90=pct([r["gold_text_step"] for r in rows if r.get("gold_text_step")], 90)),
           llm_calls=len(calls), failed=len(calls) - len(ok), llm_calls_per_q=round(len(ok) / n, 2), retries=sum(max(0, (c.get("attempts") or 1) - 1) for c in calls), retry_wait_s=round(sum(c.get("retry_wait_s") or 0 for c in calls), 1),
           tokens=dict(input=tin, cached=cached, cached_pct=round(100 * cached / max(tin, 1), 1), output=tout, in_per_q=round(tin / n), cached_per_q=round(cached / n), out_per_q=round(tout / n)),
           usd_list=dict(total=round(usd(tin, cached, tout), 4), per_q=round(usd(tin, cached, tout) / n, 5)),
           e2e_call_s=dict(p50=pct([c["e2e_s"] for c in ok], 50), p90=pct([c["e2e_s"] for c in ok], 90), p99=pct([c["e2e_s"] for c in ok], 99)),
           tok_per_s_p50=pct([c["tokens_per_s"] for c in ok if c.get("tokens_per_s")], 50),
           ttft_s=dict(p50=pct([t for r in rows for t in r["ttft_s"]], 50), p90=pct([t for r in rows for t in r["ttft_s"]], 90), n=sum(len(r["ttft_s"]) for r in rows)),
           per_question={k: dict(p50=pct([r[k] for r in rows], 50), p90=pct([r[k] for r in rows], 90), max=max(r[k] for r in rows), total=round(sum(r[k] for r in rows), 1)) for k in ("steps", "tool_calls", "tin", "tout", "llm_s", "tool_s", "wall_s")},
           cache_hits_llm=[sum(r.get("cache_hits", 0) for r in rows), sum(r["steps"] for r in rows)], wall_total_s=s["wall_total_s"], workers=json.load(open(Path(s['run_dir']) / 'run_meta.json')).get('workers'))
json.dump(out, open(ROOT / f"local/tune_ingest/out/agent_{agent}_{tag}_report.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
