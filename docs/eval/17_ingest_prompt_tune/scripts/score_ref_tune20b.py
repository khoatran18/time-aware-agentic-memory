"""Chấm nhãn ingest cũ (M1, kho `tune`) và các lần chạy GPT-4o-mini mới theo nhãn tham chiếu do Claude tự đọc (reference_labels_tune20b.json).
Đạt: năm `start` trùng nhãn (hoặc nhãn thay thế) VÀ `end` không sớm hơn `ref_end_min`; chunk `ongoing` đạt mọi mức; nhãn "ongoing" thì chỉ `ongoing` mới đạt.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_ref_tune.py gpt_tq2 gpt_tq3"""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]; ROOT = D.parents[2]
ref = [r for r in json.load(open(D / "reference_labels_tune20b.json")) if r["ref_start"]]
old = {}
for l in open(ROOT / "dataset/organized/vector/tune/chunks.jsonl"):
    r = json.loads(l); old[r["chunk_id"]] = dict(start=r["start_time"], end=r["end_time"], status=r["end_status"])
def ym(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def check(x, r):
    if not x or not x["start"]: return False, False
    ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set())
    s_ok = x["start"][:4] in ys
    if x["status"] == "ongoing": e_ok = True
    elif r["ref_end_min"] == "ongoing": e_ok = False
    else: e_ok = bool(x["end"]) and ym(x["end"], True) >= ym(r["ref_end_min"])
    return s_ok, e_ok
def run(name, lab):
    ok = s = e = 0
    for r in ref:
        a, b = check(lab.get(r["chunk_id"]), r); s += a; e += b; ok += a and b
    print(f"{name}: đạt cả hai {ok}/{len(ref)}; start đúng {s}; end đủ {e}")
run("nhãn cũ (kho M1)", old)
for t in sys.argv[1:]:
    run(t, {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in map(json.loads, open(D / f"extractions/{t}_T20b_extractions.jsonl"))})
