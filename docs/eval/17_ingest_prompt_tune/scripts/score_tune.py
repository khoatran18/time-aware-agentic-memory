"""So nhãn ingest mới (GPT-4o-mini) với nhãn ingest M1 cũ trên 20 trang `tune`, và chấm chunk vàng của các câu tune.
Dùng: python local/tune_ingest/score_tune.py --tags gpt_tq2 gpt_tq3 [--show]"""
import argparse, json, re, ast, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("--tags", nargs="+", required=True); ap.add_argument("--show", action="store_true"); a = ap.parse_args()
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
def md(s):
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{4})\b", s)
    if m: return int(m.group(2)), MON[m.group(1)]
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s); return (int(m.group(1)), None) if m else None
def qtime(q):
    m = re.search(r"between (.+?) and (.+?)[?,.]?$", q)
    if m and md(m.group(1)) and md(m.group(2)): return md(m.group(1)), md(m.group(2))
    m = re.search(r"\bbefore (.+?)[?,.]?$", q)
    if m and md(m.group(1)): return None, md(m.group(1))
    m = re.search(r"\bafter (.+?)[?,.]?$", q)
    if m and md(m.group(1)): return md(m.group(1)), None
    m = re.search(r"\b(?:in|during|on|at) ((?:[A-Z][a-z]{2,8}\.? )?\d{4})[?,.]?\b", q)
    if m and md(m.group(1)): return md(m.group(1)), md(m.group(1))
    return None
def key(ym, last): y, m = ym; return (y, m or (12 if last else 1))
def ymd(s):
    if not s: return None
    return (int(s[:4]), int(s[5:7]))
old = {}
for l in open(ROOT / "dataset/organized/vector/tune/chunks.jsonl"):
    r = json.loads(l); old[r["chunk_id"]] = dict(start=r["start_time"], end=r["end_time"], status=r["end_status"])
pids = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_T20.txt") if l.strip()]
cases = json.load(open(ROOT / "local/tune_ingest/ref/tune20_cases.json"))
def load(tag): return {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in map(json.loads, open(ROOT / f"local/tune_ingest/out/{tag}_T20_extractions.jsonl"))}
def verdict(lab, qt):
    qs, qe = qt
    if not lab["start"]: return "no_time"
    s = ymd(lab["start"])
    if qe and s > key(qe, True): return "start sau mốc hỏi"
    return "ok"
def cover(lab, qt):
    qs, qe = qt; en = ymd(lab["end"]) if lab["end"] else None
    return not (qs and en and en < key(qs, False))
def gold_ids(c):
    g = c["gold_chunk_ids"]; return ast.literal_eval(g) if isinstance(g, str) else g
for tag in a.tags:
    new = load(tag); ids = [c for c in new if c.rsplit("#", 1)[0] in set(pids)]
    cnt = collections.Counter()
    for cid in ids:
        o, n = old.get(cid), new[cid]
        if not o: continue
        cnt["chunk"] += 1
        if (o["start"] is None) != (n["start"] is None): cnt["một bên có mốc, một bên không"] += 1
        elif o["start"] and n["start"]:
            cnt["cả hai có mốc"] += 1; cnt["start cùng năm"] += int(o["start"][:4] == n["start"][:4])
            if o["end"] and n["end"]: cnt["cả hai có end"] += 1; cnt["end cùng năm"] += int(o["end"][:4] == n["end"][:4])
            cnt["end_status giống"] += int(o["status"] == n["status"])
        else: cnt["cả hai không mốc"] += 1
    print(f"== {tag}: {cnt['chunk']} chunk; " + ", ".join(f"{k} {v}" for k, v in cnt.items() if k != "chunk"))
    res = {"old": collections.Counter(), "new": collections.Counter()}; rows = []
    for c in cases:
        qt = qtime(c["question_hard"])
        if not qt: res["old"]["không đọc được mốc"] += 1; continue
        gs = [g for g in gold_ids(c) if g in new and g in old]
        if not gs: res["old"]["không có chunk vàng"] += 1; continue
        for name, lab in (("old", old), ("new", new)):
            vs = [verdict(lab[g], qt) for g in gs]; best = "ok" if "ok" in vs else vs[0]
            res[name]["câu"] += 1; res[name]["lỗi lọc cứng"] += int(best != "ok")
            if best == "ok": res[name]["end phủ mốc (stored)"] += int(any(verdict(lab[g], qt) == "ok" and cover(lab[g], qt) for g in gs))
        rows.append((c["question_hard"][:70], [verdict(old[g], qt) for g in gs], [verdict(new[g], qt) for g in gs]))
    for name in ("old", "new"): print(f"   {name}: {dict(res[name])}")
    if a.show:
        for q, o, n in rows:
            if o != n: print("   khác:", q, "| cũ", o, "| mới", n)
