"""Quy tắc mã sau LLM: nếu `end` rỗng, chunk không `ongoing` (kể cả ongoing bị mã hạ) và `dates` của chính LLM có từ hai năm khác nhau thì end = mốc muộn nhất trong `dates` (known).
Đọc `dates` từ cache của lần chạy. Không gọi LLM. Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/end_from_dates.py"""
import json, re, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "src"))
from tam.ingestion.chunking import chunk_document
from tam.ingestion.loaders.timeqa import load_pages
D = ROOT / "docs/eval/17_ingest_prompt_tune"
N = lambda s: re.sub(r"\s+", " ", s)
def dates_by_chunk(cache, pids):
    chunks = {d.doc_id: chunk_document(d) for d in load_pages(ROOT / "dataset/full_dataset/pages.jsonl", pids)}
    c = sqlite3.connect(ROOT / f"data/llm_cache/{cache}/cache.sqlite")
    ents = [(N(p), json.loads(v)["items"]) for p, v in c.execute("select preview,value from cache") if v.startswith("{")]
    res = {}
    for d, cs in chunks.items():
        for lo in range(0, len(cs), 30):
            b = cs[lo:lo + 30]; h = N("[0] " + b[0].text)[:80]
            for p, items in ents:
                if p.startswith(h):
                    for it in items:
                        if it["index"] < len(b): res.setdefault(b[it["index"]].chunk_id, it.get("dates") or [])
    return res
def ym(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def ok(x, r):
    if not x or not x["start"] or not r.get("ref_start"): return False
    ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set())
    if x["start"][:4] not in ys: return False
    if x["status"] == "ongoing": return True
    if r["ref_end_min"] == "ongoing": return False
    return bool(x["end"]) and ym(x["end"], True) >= ym(r["ref_end_min"])
def run(name, extr, cache, pagefile, reffile, limit=20):
    rows = [json.loads(l) for l in open(D / f"extractions/{extr}")]
    ref = [r for r in json.load(open(D / reffile)) if r.get("ref_start")]
    pids = [l.strip() for l in open(ROOT / pagefile) if l.strip()][:limit]
    dts = dates_by_chunk(cache, pids)
    lab = {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in rows}
    base = sum(ok(lab.get(r["chunk_id"]), r) for r in ref); n = 0
    for cid, x in lab.items():
        ys = sorted({m for d in dts.get(cid, []) for m in re.findall(r"\d{4}(?:-\d{2})?", str(d))})
        if x["start"] and x["status"] != "ongoing" and not x["end"] or (x["start"] and x["end"] and x["status"] == "unknown"):
            if len({y[:4] for y in ys}) >= 2:
                lab[cid] = dict(start=x["start"], end=ys[-1], status="known"); n += 1
    print(f"{name}: chunk vàng {base}/{len(ref)} -> {sum(ok(lab.get(r['chunk_id']), r) for r in ref)}/{len(ref)}; chunk đổi `end`: {n}")
run("T20b q8", "gpt_tq8b_T20b_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_tq8b", "local/tune_ingest/pages_T20b.txt", "reference_labels_tune20b.json")
run("T20 q8", "gpt_tq8_T20_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_T20.txt", "reference_labels_tune20.json")
run("A20 q8", "gpt_q8_A_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_A.txt", "reference_labels.json")
