"""Thử suy mốc bằng mã (src/tam/ingestion/infer_time.py) trên đầu ra GPT-4o-mini rồi chấm lại. Không gọi LLM."""
import json, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from tam.ingestion.infer_time import infer_page, group_pages
D = ROOT / "docs/eval/17_ingest_prompt_tune"
old = {}
for l in open(ROOT / "dataset/organized/vector/tune/chunks.jsonl"):
    r = json.loads(l); old[r["chunk_id"]] = r
ref_t = [r for r in json.load(open(D / "reference_labels_tune20.json")) if r["ref_start"]]
ref_a = json.load(open(D / "reference_labels.json"))
def ym(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def check(x, r):
    if not x or not x["start"]: return False, False
    ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set())
    s_ok = x["start"][:4] in ys
    if x["status"] == "ongoing": e_ok = True
    elif r.get("ref_end_min") == "ongoing": e_ok = False
    else: e_ok = bool(x["end"]) and ym(x["end"], True) >= ym(r["ref_end_min"])
    return s_ok, e_ok
def apply(rows, sr, er):
    rows = [dict(r, undated=(r["start"] is None and r["reason"] == "no_time")) for r in rows]
    lab = {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in rows}
    n = 0
    for pg, rs in group_pages(rows).items():
        for cid, inf in infer_page(rs, start_rule=sr, end_rule=er).items():
            lab[cid] = dict(start=inf.start.isoformat() if inf.start else None, end=inf.end.isoformat() if inf.end else None, status=inf.end_status); n += 1
    return lab, n
def score(lab, ref):
    ok = 0
    for r in ref:
        if not r.get("ref_start"): continue
        a, b = check(lab.get(r["chunk_id"]), r); ok += a and b
    return ok, sum(1 for r in ref if r.get("ref_start"))
tag_t, tag_a = sys.argv[1], sys.argv[2]
rows_t = [json.loads(l) for l in open(D / f"extractions/{tag_t}_T20_extractions.jsonl")]
rows_a = [json.loads(l) for l in open(D / f"extractions/{tag_a}_A_extractions.jsonl")]
for sr, er in [("none", "none"), ("prev_start", "none"), ("prev_end", "none"), ("prev_end_cap", "none"), ("prev_start", "next_start"), ("prev_end_cap", "next_start")]:
    lab, n = apply(rows_t, sr, er)
    agree = tot = 0
    for cid, o in old.items():
        if cid in lab and o["start_time"] and rows_t and next((r for r in rows_t if r["chunk_id"] == cid), None) and next(r for r in rows_t if r["chunk_id"] == cid)["start"] is None:
            tot += 1; x = lab[cid]; agree += bool(x["start"]) and x["start"][:4] == o["start_time"][:4]
    labA, nA = apply(rows_a, sr, er)
    print(f"{sr:13s} + {er:10s}: suy {n:3d} chunk tune; trong {tot} chunk (cũ có mốc, GPT null) khớp năm start với cũ {agree}; chunk vàng tune {score(lab, ref_t)[0]}/{score(lab, ref_t)[1]}; dev.hard A {score(labA, ref_a)[0]}/{score(labA, ref_a)[1]} (suy {nA})")
