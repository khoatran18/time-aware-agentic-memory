"""Thời gian công cụ của agent, tách khỏi LLM, từ `agent_trace.jsonl` (sự kiện `tool`: e2e_s mỗi lệnh gọi, gồm cả chờ khóa GPU) và `run.log` (dòng `temporal_search timings_ms=...`:
thời gian truy xuất thật từng bước embed, search, fuse_score, rerank, neighbors, total, do chính TemporalRetriever đo). Không gọi LLM. Ghi local/tune_ingest/out/agent_<A>_<tag>_timing.json.
    python docs/eval/17_ingest_prompt_tune/scripts/agent_timing.py A4 full
Chờ khóa ≈ e2e_s của temporal_search (đo ở lớp công cụ) trừ `total` (đo trong retriever, không có chờ khóa); đây là ước lượng theo từng câu, tổng hợp bên dưới."""
import ast, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
agent, tag = sys.argv[1], sys.argv[2]
d = json.load(open(ROOT / f"local/tune_ingest/out/agent_{agent}_{tag}.json")); run = Path(d["summary"]["run_dir"])
def pct(v, q):
    v = sorted(v)
    if not v: return None
    k = (len(v) - 1) * q / 100; f = int(k); c = min(f + 1, len(v) - 1)
    return round(v[f] + (v[c] - v[f]) * (k - f), 4)
def stat(v): return dict(n=len(v), p50=pct(v, 50), p90=pct(v, 90), p99=pct(v, 99), max=round(max(v), 4) if v else None, total=round(sum(v), 2))
tool = {}; tool_err = {}; tool_per_q = {}
for l in open(run / "agent_trace.jsonl"):
    r = json.loads(l)
    if r.get("event") != "tool": continue
    tool.setdefault(r["tool"], []).append(r["e2e_s"]); tool_per_q.setdefault((r["query_id"], r["tool"]), []).append(r["e2e_s"])
    if not r.get("ok", True): tool_err[r["tool"]] = tool_err.get(r["tool"], 0) + 1
stages = {}; per_q_total = {}
rx = re.compile(r"\| (q\d+) \| tam\.tools\.vector_tools \| temporal_search timings_ms=(\{.*\})")
for l in open(run / "run.log", errors="ignore"):
    m = rx.search(l)
    if not m: continue
    t = ast.literal_eval(m.group(2))
    for k, v in t.items(): stages.setdefault(k, []).append(v / 1000)
    per_q_total.setdefault(m.group(1), []).append(t["total"] / 1000)
wait = []   # chờ khóa ước lượng: e2e_s tool - total retriever, theo từng câu có temporal_search
for (q, name), v in tool_per_q.items():
    if name == "temporal_search" and q in per_q_total: wait.append(max(0.0, sum(v) - sum(per_q_total[q])))
out = dict(agent=agent, tag=tag, run_dir=str(run), tool_call_s={k: stat(v) for k, v in tool.items()}, tool_errors=tool_err,
           retrieval_stage_s={k: stat(v) for k, v in stages.items()}, lock_wait_per_question_s=stat(wait),
           note="tool_call_s gồm chờ khóa GPU; retrieval_stage_s chỉ thời gian truy xuất thật của temporal_search (A4); vector_search (embed + search) không có số từng bước")
json.dump(out, open(ROOT / f"local/tune_ingest/out/agent_{agent}_{tag}_timing.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
