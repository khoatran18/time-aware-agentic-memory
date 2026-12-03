"""Chấm 50 trang chưa dùng để tune (A21-40 + B1-30, nhãn reference_labels_A21_B30.json): q2 (có sẵn) so với q9 và q9 + end_from_dates. Không gọi LLM.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_h50.py"""
import json, re, sys
from pathlib import Path
S = Path(__file__).parent; sys.path.insert(0, str(S))
import heading_run_rule as H
D, ROOT, ok = H.D, H.ROOT, H.ok
pids = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_H50.txt") if l.strip()]
pset = set(pids)
ref = [r for r in json.load(open(D / "reference_labels_A21_B30.json")) if r.get("ref_start") and r["chunk_id"].rsplit("#", 1)[0] in pset]
def load(files):
    rows = []
    for f in files: rows += [json.loads(l) for l in open(D / "extractions" / f)]
    return {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"], text=r["text"], row=r) for r in rows if r["chunk_id"].rsplit("#", 1)[0] in pset}
def n_ok(lab): return sum(ok(lab.get(r["chunk_id"]), r) for r in ref)
def parts(lab):
    s = e = 0
    for r in ref:
        x = lab.get(r["chunk_id"])
        if not x or not x["start"]: continue
        ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set()); s += x["start"][:4] in ys
        e += x["status"] == "ongoing" or (r["ref_end_min"] != "ongoing" and bool(x["end"]) and H.ym(x["end"], True) >= H.ym(r["ref_end_min"]))
    return s, e
q2 = load(["gpt_q2_A90_extractions.jsonl", "gpt_q2_B90_extractions.jsonl"])
q9 = load(["gpt_q9h_H50_extractions.jsonl"])
import copy; q9e = copy.deepcopy(q9); H.efd(q9e, H.ns["dates_by_chunk"]("ingest_surplus_gpt_4o_mini_gpt_q9h", pids))
print(f"chunk vàng chấm được: {len(ref)}")
for name, lab in [("q2", q2), ("q9", q9), ("q9 + end_from_dates", q9e)]:
    s, e = parts(lab); nm = sum(1 for r in ref if not (lab.get(r["chunk_id"]) or {}).get("start"))
    print(f"{name}: đạt cả hai {n_ok(lab)}/{len(ref)} | start đúng {s} | end đủ {e} | không mốc {nm}")
a = [ok(q2.get(r["chunk_id"]), r) for r in ref]; b = [ok(q9e.get(r["chunk_id"]), r) for r in ref]
only_b = sum(y and not x for x, y in zip(a, b)); only_a = sum(x and not y for x, y in zip(a, b))
from math import comb
n = only_a + only_b; p = min(1, 2 * sum(comb(n, k) for k in range(0, min(only_a, only_b) + 1)) / 2 ** n) if n else 1
print(f"q2 so với q9+end_from_dates: chỉ q2 {only_a}, chỉ q9 {only_b}, McNemar p ≈ {p:.3f}")
