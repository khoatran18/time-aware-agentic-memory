"""Tìm chunk vàng cho các trang mới (A 21-60, B 1-30): cùng cách định vị bằng offset như score.py. Ghi ref/gold_A21_B30.json."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from tam.ingestion.chunking import chunk_document
from tam.ingestion.loaders.timeqa import load_pages
A = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_A.txt") if l.strip()][:60]; B = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_B.txt") if l.strip()][:30]
new = A[20:60] + B; grp = {p: ("A" if p in A else "B") for p in new}
def L(v): return v if isinstance(v, list) else json.loads(v.replace("'", '"'))
pages = {json.loads(l)["page_id"]: json.loads(l) for l in open(ROOT / "dataset/full_dataset/pages.jsonl") if json.loads(l)["page_id"] in set(new)}
def starts(page):
    c, pos, out = page["context"], 0, []
    for p in page["paragraphs"]:
        t = p["text"].strip(); probe = t[:30]; i = c.find(probe, pos) if probe else -1
        out.append(i if i >= 0 else None)
        if i >= 0: pos = i + 1
    return out
txt = {c.chunk_id: c.text for d in load_pages(ROOT / "dataset/full_dataset/pages.jsonl", new) for c in chunk_document(d)}
res = {}
for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl"):
    x = json.loads(l)
    if x["page_id"] not in grp: continue
    st = starts(pages[x["page_id"]]); f0 = L(x["from"])[0]; cand = [i for i, s in enumerate(st) if s is not None and s <= f0]
    if not cand: continue
    cid = f"{x['page_id']}#{cand[-1]}"
    if cid not in txt: continue
    r = res.setdefault(cid, dict(chunk_id=cid, group=grp[x["page_id"]], questions=[], text=txt[cid]))
    r["questions"].append(x["question"])
out = sorted(res.values(), key=lambda r: (r["group"], r["chunk_id"].rsplit("#", 1)[0], int(r["chunk_id"].rsplit("#", 1)[1])))
json.dump(out, open(ROOT / "local/tune_ingest/ref/gold_A21_B30.json", "w"), ensure_ascii=False, indent=1)
print(len(out), "chunk vàng;", sum(1 for r in out if r["group"] == "A"), "A,", sum(1 for r in out if r["group"] == "B"), "B;", "tổng ký tự", sum(len(r["text"]) for r in out))
