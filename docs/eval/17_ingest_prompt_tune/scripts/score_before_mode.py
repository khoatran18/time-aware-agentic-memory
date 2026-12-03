"""Chấm theo câu (không cần nhãn đọc tay) 80 trang mới: q2 so với q9 và q9 + end_from_dates. Câu từ dev.hard (nhãn thời gian của bộ dữ liệu).
Chỉ số: lỗi lọc cứng (chunk vàng không có start hoặc start sau mốc hỏi), chunk vàng vào Case 1, chunk khác cùng trang vào Case 1 (nhiễu), start khớp năm vàng.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_c80.py"""
import json, re, sys
from pathlib import Path
S = Path(__file__).parent; sys.path.insert(0, str(S))
src = open(S / "end_rule_precision.py").read().split('run("A20 q8"')[0]
ns = {"__file__": str(S / "end_rule_precision.py"), "__name__": "x"}; exec(compile(src, "erp", "exec"), ns)
ROOT = ns["ROOT"]; case1, qtime, key, ym2, para_starts, L = (ns[k] for k in "case1 qtime key ym2 para_starts L".split())
pids = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_C80.txt") if l.strip()]
def load(tag):
    return [json.loads(l) for l in open(ROOT / f"local/tune_ingest/out/{tag}_C80_extractions.jsonl")]
def labs(rows, dts=None):
    out = ns["apply_rule"](rows, dts) if dts is not None else {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in rows}
    return out
q9r, q2r = load("gpt_q9c"), load("gpt_q2c")
dts = ns["ns"]["dates_by_chunk"]("ingest_surplus_gpt_4o_mini_gpt_q9c", pids)
L2, L9, L9e = labs(q2r), labs(q9r), labs(q9r, dts)
pages = {}
for l in open(ROOT / "dataset/full_dataset/pages.jsonl"):
    p = json.loads(l)
    if p["page_id"] in set(pids): pages[p["page_id"]] = p
Q = [x for x in (json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")) if x["page_id"] in pages]

import re as _re
r = {m: dict(n=0, gold=0, noise=0, pool=0) for m in ("point [X,X]", "min [-inf,X]")}
for x in Q:
    if not _re.search(r"\bbefore \w{3} \d{4}\??$", x["question"]): continue
    p = pages[x["page_id"]]; st = para_starts(p); f0 = L(x["from"])[0]
    cand = [i for i, s in enumerate(st) if s is not None and s <= f0]; qt = qtime(x["question"])
    if not cand or qt is None: continue
    gid = f"{x['page_id']}#{cand[-1]}"
    if gid not in L9e: continue
    X = qt[1]; others = [c for c in L9e if c.startswith(x["page_id"] + "#") and c != gid]
    for name, (a, b) in (("point [X,X]", (X, X)), ("min [-inf,X]", (None, X))):
        m = r[name]; m["n"] += 1; m["gold"] += case1(L9e[gid], a, b); m["noise"] += sum(case1(L9e[c], a, b) for c in others); m["pool"] += len(others)
for k, m in r.items():
    n = m["n"]; print(f"{k}: {n} câu before | chunk vàng vào Case 1 {100*m['gold']/n:.1f}% | nhiễu {m['noise']/n:.2f} chunk/câu (trên {m['pool']/n:.1f} chunk khác cùng trang)")
