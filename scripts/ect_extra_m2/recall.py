"""Đo độ sót: câu evidence chuẩn trong file câu hỏi (cho các transcript đã ingest) có được sự kiện đã trích phủ không. Không gọi API."""
import json, re, sys, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]
VER = sys.argv[1] if len(sys.argv) > 1 else "v3"
out = json.load(open(R / f"local/ect_trial/out_{VER}.json"))
files = {n + ".json": n for n in out}
def norm(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.%$ ]", " ", s.lower().replace(",", ""))).strip()
def nums(s): return set(re.findall(r"\d+(?:\.\d+)?", s.replace(",", "")))
gold = {}   # (file, evidence) -> danh sách câu hỏi
for part in ("old", "new"):
    d = json.load(open(R / f"dataset/external/ect_qa/questions/local_questions_{part}.json")); d = d if isinstance(d, list) else list(d.values())
    for q in d:
        ev = q["evidence_list"]
        if isinstance(ev, str): ev = json.loads(ev) if ev.strip().startswith("[") else []
        for e in ev:
            if e["ect_filename"] in files: gold.setdefault((e["ect_filename"], e["evidence"]), []).append(q["question"])
print("câu evidence chuẩn thuộc 6 bài:", len(gold), "| số câu hỏi liên quan:", len({x for v in gold.values() for x in v}))
res = {"cover_text": 0, "cover_num": 0, "no_num": 0, "miss": []}
for (f, g), qs in gold.items():
    ev = out[files[f]]["events"] or []
    gn = nums(g); gt = set(norm(g).split())
    text_hit = any(len(gt & set(norm(e["evidence"]).split())) / max(1, len(gt)) >= 0.7 or norm(e["evidence"]) in norm(g) and len(norm(e["evidence"])) > 25 for e in ev)
    en = set().union(*[nums(e["value"] + " " + e["claim"] + " " + e["evidence"]) for e in ev]) if ev else set()
    num_hit = bool(gn) and gn <= en
    if not gn: res["no_num"] += 1
    res["cover_text"] += text_hit; res["cover_num"] += num_hit
    if not (text_hit or num_hit): res["miss"].append((files[f], g, qs[0]))
n = len(gold)
print(f"[{VER}] phủ theo câu trích (>=70% từ trùng): {res['cover_text']}/{n}; phủ theo số (mọi số của câu chuẩn có trong sự kiện): {res['cover_num']}/{n}; câu chuẩn không có số: {res['no_num']}")
print("sót (không phủ theo cả hai):", len(res["miss"]))
for m in res["miss"]: print(" -", m[0][-22:], "|", m[1][:170], "| Q:", m[2][:90])
