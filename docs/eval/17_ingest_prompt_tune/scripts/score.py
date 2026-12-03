"""Chấm lại extractions.jsonl không gọi LLM. Định vị chunk vàng bằng offset: context = các đoạn nối lại, nên tìm vị trí bắt đầu của từng đoạn trong context rồi lấy đoạn chứa from[0].
Dùng: python local/tune_ingest/score.py --tag base --pages A"""
import argparse, json, re
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--pages", default="A"); a = ap.parse_args()
ext = {}
for l in open(ROOT / f"local/tune_ingest/out/{a.tag}_{a.pages}_extractions.jsonl"):
    r = json.loads(l); ext[r["chunk_id"]] = r
pids = {k.rsplit("#", 1)[0] for k in ext}
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
def md(s):
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{4})\b", s)
    if m: return int(m.group(2)), MON[m.group(1)]
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s); return (int(m.group(1)), None) if m else None
def qtime(q):
    m = re.search(r"between (.+?) and (.+?)\??$", q)
    if m and md(m.group(1)) and md(m.group(2)): return md(m.group(1)), md(m.group(2))
    m = re.search(r"\bbefore (.+?)\??$", q)
    if m and md(m.group(1)): return None, md(m.group(1))
    m = re.search(r"\bafter (.+?)\??$", q)
    if m and md(m.group(1)): return md(m.group(1)), None
    m = re.search(r"\b(?:in|during|on|at) ((?:[A-Z][a-z]{2,8}\.? )?\d{4})\??$", q)
    if m and md(m.group(1)): return md(m.group(1)), md(m.group(1))
    return None
def L(v): return v if isinstance(v, list) else json.loads(v.replace("'", '"'))
def key(ym, last): y, m = ym; return (y, m or (12 if last else 1))
def para_starts(page):
    c, pos, out = page["context"], 0, []
    for p in page["paragraphs"]:
        t = p["text"].strip(); probe = t[:30]
        i = c.find(probe, pos) if probe else -1
        out.append(i if i >= 0 else None)
        if i >= 0: pos = i + 1
    return out
pages = {}
for l in open(ROOT / "dataset/full_dataset/pages.jsonl"):
    p = json.loads(l)
    if p["page_id"] in pids: pages[p["page_id"]] = p
Q = [x for x in (json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")) if x["page_id"] in pids]
cnt, bad, scored = Counter(), [], []
for x in Q:
    p = pages[x["page_id"]]; st = para_starts(p); f0 = L(x["from"])[0]; cnt["câu"] += 1
    cand = [i for i, s in enumerate(st) if s is not None and s <= f0]
    gi = cand[-1] if cand else None
    if gi is None or any(s is None for s in st[: gi + 1]) and False: cnt["không định vị chunk vàng"] += 1; continue
    r = ext.get(f"{x['page_id']}#{gi}")
    if r is None: cnt["chunk vàng rỗng/bị gộp"] += 1; continue
    qt = qtime(x["question"])
    if qt is None: cnt["không đọc được mốc câu hỏi"] += 1; continue
    cnt["đã chấm"] += 1; scored.append((x["question"], x["page_id"], gi))
    if r["start"] is None:
        k = "llm_error" if r["reason"] == "llm_error" else "no_time"; cnt["chunk vàng bị loại: " + k] += 1; cnt["lọc nhầm"] += 1; bad.append((x["question"], k)); continue
    s = (int(r["start"][:4]), int(r["start"][5:7])); en = (int(r["end"][:4]), int(r["end"][5:7])) if r["end"] else None
    qs, qe = qt; why = None
    if qe and s > key(qe, True): why = "start sau mốc hỏi"
    if not why and qs and en and en < key(qs, False): why = "end trước mốc hỏi"
    cnt["end_status=" + r["end_status"]] += 1
    if why == "end trước mốc hỏi": cnt["end_trước (stored)"] += 1; cnt["end_trước (open: chỉ known)"] += int(r["end_status"] == "known")
    if why: cnt["lọc nhầm"] += 1; cnt["lọc nhầm: " + why] += 1; bad.append((x["question"], why, f"{r['start'][:10]}→{(r['end'] or 'None')[:10]}", f"gold {x['time_start']}→{x['time_end']}", gi))
    gs, ge = re.search(r"\d{4}", str(x["time_start"])), re.search(r"\d{4}", str(x["time_end"]))
    if gs: cnt["start khớp năm vàng"] += int(int(gs.group()) == s[0]); cnt["start có nhãn"] += 1
    if ge and en: cnt["end khớp năm vàng"] += int(int(ge.group()) == en[0]); cnt["end có nhãn"] += 1
n = cnt["đã chấm"] or 1
print(json.dumps(dict(cnt), ensure_ascii=False, indent=1))
print(f"HARD-FILTER LỖI (start sau mốc hỏi + no_time + llm_error): {cnt['lọc nhầm: start sau mốc hỏi']+cnt['chunk vàng bị loại: no_time']+cnt['chunk vàng bị loại: llm_error']}/{n}")
print(f"END TRƯỚC MỐC HỎI: stored {cnt['end_trước (stored)']}/{n}; open {cnt['end_trước (open: chỉ known)']}/{n}")
print(f"LỌC NHẦM: {cnt['lọc nhầm']}/{n} = {100*cnt['lọc nhầm']/n:.1f}%")
json.dump(bad, open(ROOT / f"local/tune_ingest/out/{a.tag}_{a.pages}_errors2.json", "w"), ensure_ascii=False, indent=1)
if __import__("os").environ.get("SHOW"):
    for b in bad:
        print(b)
        if len(b) > 4:
            pid = [x for x in Q if x["question"] == b[0]][0]["page_id"]; r = ext.get(f"{pid}#{b[4]}")
            print("   TEXT:", (r.get("text") or r.get("chunk_text") or "")[:300].replace("\n", " ") if isinstance(r, dict) else "", "| REASON:", str(r.get("reason"))[:200])

if __import__("os").environ.get("DUMP"):
    badq = {b[0]: (b[1] if len(b) > 1 else "") for b in bad}
    rows = [dict(question=q, page_id=pg, gold_chunk=gi, misfiltered=q in badq, reason=badq.get(q, "")) for q, pg, gi in scored]
    json.dump(rows, open(__import__("os").environ["DUMP"], "w"), ensure_ascii=False, indent=1)
