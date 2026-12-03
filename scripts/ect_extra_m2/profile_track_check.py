"""So track dự đoán (local/profiler/last_run.json) với track của event trong kho khớp evidence vàng (độ trùng token >= 0,6), chỉ câu có evidence.
    python scripts/ect_extra_m2/profile_track_check.py [run.json]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
qs = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text())
r = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "local/profiler/last_run.json").read_text()); ev = json.loads((ROOT / "local/ect_ingest/t3_old/events_pf.json").read_text())
tok = lambda s: set(re.findall(r"[a-z0-9$.%]+", s.lower())); idx = lambda s: int(s[:4]) * 4 + int(s[-1]) - 1
def best(e):
    g = tok(e["evidence"]); b = (0, None)
    for x in ev.get(e["ect_filename"][:-5], {}).get("events", []):
        t = tok(x["evidence"]); s = len(g & t) / max(1, min(len(g), len(t)))
        if s > b[0]: b = (s, x)
    return b
tot = hit = nomatch = win_ok = 0
for k, p in r.items():
    q = qs[int(k)]
    if not q["evidence_list"]: continue
    tot += 1; qe = [int(e["year"]) * 4 + int(e["quarter"][1]) - 1 for e in q["evidence_list"]]
    lo = idx(p["period_start"]) if p["period_start"] else -10**6; hi = idx(p["period_end"]) if p["period_end"] else 10**6
    exact = (lo, hi) == (min(qe), max(qe)); win_ok += exact
    gt = []
    for e in q["evidence_list"]:
        s, x = best(e)
        if s < 0.6: nomatch += 1
        else: gt.append(x["track"])
    ok = [t in p["tracks"] for t in gt]; hit += bool(ok) and all(ok)
    if not exact or (ok and not all(ok)): print(k, "cửa sổ", p["period_start"], p["period_end"], "| track dự đoán", p["tracks"], "| track event", sorted(set(gt)), "|", q["question"][:80])
print(f"có evidence {tot}: cửa sổ khớp đúng quý đầu-cuối của evidence {win_ok}; mọi event khớp được nằm trong track dự đoán {hit}; evidence không khớp event {nomatch}")
