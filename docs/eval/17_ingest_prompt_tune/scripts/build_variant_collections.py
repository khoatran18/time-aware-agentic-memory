"""Sao chép collection `tam_chunks_dev_tune` (nhãn M1 cũ, chỉ đọc) thành hai collection mới, chỉ đổi nhãn thời gian của chunk thuộc 40 trang (T20 + T20b):
  tam_chunks_dev_tune_t40_q8  : nhãn q8 (GPT-4o-mini)
  tam_chunks_dev_tune_t40_q8e : nhãn q8 + quy tắc end = mốc muộn nhất trong `dates` khi `end` rỗng và chunk không ongoing
Vector (dense, bm25) và domain_features giữ nguyên bản cũ để chỉ đo ảnh hưởng của nhãn thời gian. Cũng ghi dataset/eval/t40_subset.json (câu của 40 trang).
Chạy từ gốc repo: .venv/bin/python docs/eval/17_ingest_prompt_tune/scripts/build_variant_collections.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from qdrant_client import QdrantClient, models
from tam.stores.vector.qdrant_store import PAYLOAD_INDEXES
import importlib.util
spec = importlib.util.spec_from_file_location("efd", Path(__file__).parent / "end_from_dates.py")
src = open(Path(__file__).parent / "end_from_dates.py", encoding="utf-8").read().split("def ym(")[0]   # chỉ lấy phần định nghĩa dates_by_chunk, không chạy run()
ns = {"__file__": str(Path(__file__).parent / "end_from_dates.py")}; exec(compile(src, "efd", "exec"), ns); dates_by_chunk = ns["dates_by_chunk"]
D = ROOT / "docs/eval/17_ingest_prompt_tune"
SRC = "tam_chunks_dev_tune"; cl = QdrantClient(url="http://localhost:6333")
SETS = [("gpt_tq8_T20_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_T20.txt"),
        ("gpt_tq8b_T20b_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_tq8b", "local/tune_ingest/pages_T20b.txt")]
lab_q8, lab_q8e, pages = {}, {}, []
for extr, cache, pf in SETS:
    pids = [l.strip() for l in open(ROOT / pf) if l.strip()][:20]; pages += pids
    dts = dates_by_chunk(cache, pids)
    for r in map(json.loads, open(D / f"extractions/{extr}")):
        x = dict(start=r["start"], end=r["end"], status=r["end_status"]); lab_q8[r["chunk_id"]] = x; y = dict(x)
        ys = sorted({m for d in dts.get(r["chunk_id"], []) for m in re.findall(r"\d{4}(?:-\d{2})?", str(d))})
        if x["start"] and x["status"] != "ongoing" and (not x["end"] or x["status"] == "unknown") and len({v[:4] for v in ys}) >= 2:
            y = dict(start=x["start"], end=ys[-1], status="known")
        lab_q8e[r["chunk_id"]] = y
def iso(s, end=False):
    if not s: return None
    if "T" in s: return s if s.endswith(("Z", "+00:00")) else s + "Z"
    p = s.split("-"); y = int(p[0])
    import calendar
    mo = int(p[1]) if len(p) > 1 else (12 if end else 1); d = int(p[2]) if len(p) > 2 else (calendar.monthrange(y, mo)[1] if end else 1)
    return f"{y:04d}-{mo:02d}-{d:02d}T00:00:00Z"
info = cl.get_collection(SRC).config.params
for name, labs in [("tam_chunks_dev_tune_t40_q8", lab_q8), ("tam_chunks_dev_tune_t40_q8e", lab_q8e)]:
    if cl.collection_exists(name): print("đã có", name, "-> bỏ qua"); continue
    cl.create_collection(name, vectors_config=info.vectors, sparse_vectors_config=info.sparse_vectors)
    for f, s in PAYLOAD_INDEXES.items(): cl.create_payload_index(name, field_name=f, field_schema=s)
    off = None; n = ch = 0
    while True:
        pts, off = cl.scroll(SRC, limit=256, offset=off, with_payload=True, with_vectors=True)
        out = []
        for p in pts:
            pl = dict(p.payload); cid = pl["chunk_id"]
            if cid in labs:
                x = labs[cid]; ch += 1
                pl.update(start_time=iso(x["start"]), end_time=None if x["status"] == "ongoing" else iso(x["end"], True), end_status=x["status"] if x["start"] else None)
            out.append(models.PointStruct(id=p.id, vector=p.vector, payload=pl))
        cl.upsert(name, out); n += len(out)
        if off is None: break
    print(name, "đã sao chép", n, "điểm; đổi nhãn", ch)
sub = json.load(open(ROOT / "dataset/eval/tune100_subset.json")); ps = set(pages)
cases = [c for c in sub["cases"] if c["page_id"] in ps]; sub2 = dict(sub, name="t40", n_cases=len(cases), cases=cases, page_ids=sorted(ps))
json.dump(sub2, open(ROOT / "dataset/eval/t40_subset.json", "w"), ensure_ascii=False, indent=1); print("t40_subset.json:", len(cases), "câu,", len(ps), "trang")
