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
res = {k: dict(n=0, hard=0, nocase=0, dist=0, cs=0, sm=0) for k in ("q2", "q9", "q9+end_from_dates")}
paired = []
for x in Q:
    p = pages[x["page_id"]]; st = para_starts(p); f0 = L(x["from"])[0]
    cand = [i for i, s in enumerate(st) if s is not None and s <= f0]; qt = qtime(x["question"])
    if not cand or qt is None: continue
    gid = f"{x['page_id']}#{cand[-1]}"
    if gid not in L2 or gid not in L9: continue
    qs, qe = qt; others = [c for c in L9 if c.startswith(x["page_id"] + "#") and c != gid]
    gs = re.search(r"\d{4}", str(x["time_start"])); row = []
    for name, lab in (("q2", L2), ("q9", L9), ("q9+end_from_dates", L9e)):
        r, g = res[name], lab[gid]; r["n"] += 1
        hard = (not g["start"]) or bool(qe and ym2(g["start"]) > key(qe, True)); c1 = case1(g, qs, qe)
        r["hard"] += hard; r["nocase"] += not c1; r["dist"] += sum(case1(lab[c], qs, qe) for c in others if c in lab)
        if gs and g["start"]: r["cs"] += 1; r["sm"] += int(gs.group()) == int(g["start"][:4])
        row.append(not c1)
    paired.append(row)
for name, r in res.items():
    n = r["n"]; print(f"{name}: {n} câu | lỗi lọc cứng {100*r['hard']/n:.1f}% | chunk vàng ngoài Case 1 {100*r['nocase']/n:.1f}% | nhiễu {r['dist']/n:.2f} chunk/câu | start khớp năm vàng {100*r['sm']/max(r['cs'],1):.1f}%")
from math import comb
def mc(i, j):
    b = sum(1 for r in paired if r[i] and not r[j]); c = sum(1 for r in paired if r[j] and not r[i]); n = b + c
    return b, c, (min(1, 2 * sum(comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n) if n else 1)
print("chunk vàng ngoài Case 1, q2 so với q9+end_from_dates: chỉ q2 sai %d, chỉ q9 sai %d, McNemar p = %.4f" % mc(0, 2))
