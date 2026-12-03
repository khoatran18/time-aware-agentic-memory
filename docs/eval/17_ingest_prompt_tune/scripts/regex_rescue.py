"""Quy tắc mã: chunk mà LLM trả không mốc nhưng văn bản có năm thì start = năm sớm nhất, end = năm muộn nhất (known). Không gọi LLM.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/regex_rescue.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "src"))
from tam.ingestion.chunking import chunk_document
from tam.ingestion.loaders.timeqa import load_pages
D = ROOT / "docs/eval/17_ingest_prompt_tune"
Y = re.compile(r"\b(1[0-9]{3}|20[0-3][0-9])\b")
def ym(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def ok(x, r):
    if not x or not x["start"] or not r.get("ref_start"): return False
    ys = {r["ref_start"][:4]} | ({r["alt_start"][:4]} if r.get("alt_start") else set())
    if x["start"][:4] not in ys: return False
    if x["status"] == "ongoing": return True
    if r["ref_end_min"] == "ongoing": return False
    return bool(x["end"]) and ym(x["end"], True) >= ym(r["ref_end_min"])
def run(name, extr, reffile):
    rows = [json.loads(l) for l in open(D / f"extractions/{extr}")]
    ref = [r for r in json.load(open(D / reffile)) if r.get("ref_start")]
    pids = sorted({r["chunk_id"].rsplit("#", 1)[0] for r in rows})
    txt = {c.chunk_id: c.text for d in load_pages(ROOT / "dataset/full_dataset/pages.jsonl", pids) for c in chunk_document(d)}
    lab = {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in rows}
    base = sum(ok(lab.get(r["chunk_id"]), r) for r in ref); n = 0; nul = sum(1 for x in lab.values() if not x["start"])
    for cid, x in lab.items():
        ys = [int(y) for y in Y.findall(txt.get(cid, ""))]
        if not x["start"] and ys: lab[cid] = dict(start=str(min(ys)), end=str(max(ys)), status="known"); n += 1
    print(f"{name}: chunk vàng {base}/{len(ref)} -> {sum(ok(lab.get(r['chunk_id']), r) for r in ref)}/{len(ref)}; chunk không mốc {nul}/{len(lab)} -> {nul - n} (cứu {n})")
run("T20b q5 (tune mới)", "gpt_tq5b_T20b_extractions.jsonl", "reference_labels_tune20b.json")
run("T20b q7", "gpt_tq7b_T20b_extractions.jsonl", "reference_labels_tune20b.json")
run("T20b q5 + hỏi lại", "gpt_tq5r_T20b_extractions.jsonl", "reference_labels_tune20b.json")
run("T20b q7 + hỏi lại", "gpt_tq7r_T20b_extractions.jsonl", "reference_labels_tune20b.json")
run("T20 q5 (tune)", "gpt_tq5_T20_extractions.jsonl", "reference_labels_tune20.json")
run("A20 q5 (dev.hard)", "gpt_q5_A_extractions.jsonl", "reference_labels.json")
