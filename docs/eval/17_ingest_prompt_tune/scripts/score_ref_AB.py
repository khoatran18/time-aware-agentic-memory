"""So Qwen q2 với GPT-4o-mini q2 trên 90 trang (A60 + B30) theo nhãn tham chiếu Claude tự đọc cho 144 chunk vàng của A21-60 và B1-30 (reference_labels_A21_B30.json), cộng McNemar ghép cặp.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_ref_AB.py"""
import json, math
from pathlib import Path
D = Path(__file__).resolve().parents[1]
ref = [r for r in json.load(open(D / "reference_labels_A21_B30.json")) if r["ref_start"]]
def load(n): return {r["chunk_id"]: r for f in (f"{n}_A90_extractions.jsonl", f"{n}_B90_extractions.jsonl") for r in map(json.loads, open(D / "extractions" / f))}
def ym(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def chk(x, r):
    if not x or not x["start"]: return False, False
    ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set())
    s = x["start"][:4] in ys
    if x["end_status"] == "ongoing": e = True
    elif r["ref_end_min"] == "ongoing": e = False
    else: e = bool(x["end"]) and ym(x["end"], True) >= ym(r["ref_end_min"])
    return s, e
Q, G = load("q2"), load("gpt_q2")
def sc(L, grp=None):
    rr = [r for r in ref if grp is None or r["group"] == grp]; both = s = e = nul = 0; flags = []
    for r in rr:
        a, b = chk(L.get(r["chunk_id"]), r); s += a; e += b; both += a and b; nul += not (L.get(r["chunk_id"]) or {}).get("start"); flags.append(a and b)
    return len(rr), both, s, e, nul, flags
for grp in (None, "A", "B"):
    n, qb, qs, qe, qn, qf = sc(Q, grp); _, gb, gs, ge, gn, gf = sc(G, grp)
    b = sum(1 for x, y in zip(qf, gf) if x and not y); c = sum(1 for x, y in zip(qf, gf) if y and not x); m = b + c
    p = min(1.0, 2 * sum(math.comb(m, k) for k in range(0, min(b, c) + 1)) / 2 ** m) if m else 1.0
    print(f"{grp or 'A21-60 + B1-30'}: {n} chunk | Qwen đạt cả hai {qb}, start {qs}, end {qe}, không mốc {qn} | GPT {gb}, start {gs}, end {ge}, không mốc {gn} | chỉ Qwen đúng {b}, chỉ GPT đúng {c}, McNemar p = {p:.3f}")
