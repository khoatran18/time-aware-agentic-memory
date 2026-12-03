"""Chấm các lần chạy ingest với nhãn tham chiếu do Claude tự đọc 39 chunk vàng (reference_labels.json).
Đạt khi: năm `start` đúng nhãn VÀ `end` không sớm hơn mốc muộn nhất trong chunk (`ref_end_min`), hoặc ongoing.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_ref.py base q1 q2 gpt_q2 gpt_q3"""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
ref = json.load(open(D / "reference_labels.json"))
def ym(s, last=False):
    if not s: return None
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
for tag in sys.argv[1:]:
    ext = {json.loads(l)["chunk_id"]: json.loads(l) for l in open(D / f"extractions/{tag}_A_extractions.jsonl")}
    ok_s = ok_e = ok = n = 0; fails = []
    for r in ref:
        if r["ref_start"] is None: continue
        n += 1; x = ext.get(r["chunk_id"])
        s_ok = bool(x and x["start"] and int(x["start"][:4]) == int(r["ref_start"][:4]))
        e_ok = False
        if x and x["start"]:
            if x["end_status"] == "ongoing": e_ok = True
            elif x["end"]: e_ok = ym(x["end"], True) >= ym(r["ref_end_min"])
        ok_s += s_ok; ok_e += e_ok; ok += s_ok and e_ok
        if not (s_ok and e_ok): fails.append((r["chunk_id"].split("/wiki/")[1], "S" if not s_ok else "", "E" if not e_ok else ""))
    print(f"{tag}: đạt cả hai {ok}/{n}; start đúng {ok_s}/{n}; end đủ {ok_e}/{n}")
