"""Dựng lại kết quả các bài `split`/`split_partial` từ phản hồi thô đã có (output/*/llm_raw.jsonl), KHÔNG gọi LLM.
Phản hồi nguyên bài hoặc từng phần có finish_reason=stop nhưng bị bác vì MỘT sự kiện sai định dạng thì đọc lại bằng `Out` mới (bỏ riêng sự kiện sai).
Bài nguyên bản đọc được -> status `ok_lenient`, bỏ tách; còn không giữ tách, chỉ vá các phần đã hỏng.
    python scripts/ect_extra_m2/rebuild_from_raw.py --tag t3_old [--dry-run]"""
import argparse, glob, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from ect_schema import Out
from ect_split import chunk_messages, merge_small
from ingest_ect import build_messages, doc_path, salvage_text, to_record
from ect_schema import Event
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import parse_json_text

ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="t3_old"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
system = prompt_path("ingest_extra_m2").read_text(encoding="utf-8"); fdir = ROOT / "local/ect_ingest" / a.tag / "files"
raw = {}   # md5(human) -> (text, finish_reason); lần chạy sau ghi đè lần trước
for p in sorted(glob.glob(str(ROOT / "output/2026*/llm_raw.jsonl"))):
    for line in open(p, encoding="utf-8"):
        r = json.loads(line); human = next((m.get("content") for m in r.get("messages", []) if m.get("role") in ("human", "user")), None)
        if human and r.get("outputs"): o = r["outputs"][0]; raw[hashlib.md5(human.encode()).hexdigest()] = (o.get("text") or "", (o.get("response_metadata") or {}).get("finish_reason"))

def read(m, rescue=True):
    h = hashlib.md5(m[1][1].encode()).hexdigest()
    if h not in raw: return None, "không có phản hồi thô"
    txt, fin = raw[h]
    try: return parse_json_text(txt, Out), fin
    except Exception: pass
    evs = []   # JSON không đọc được nguyên (bị cắt / hỏng cú pháp): lấy các đối tượng sự kiện hoàn chỉnh, bỏ trùng do lặp
    if not rescue: return None, fin   # nguyên bài bị cắt: không cứu, chuyển sang tách
    for o in salvage_text(txt):
        try: evs.append(Event(**o))
        except Exception: pass
    return (Out(events=list({e.model_dump_json(): e for e in evs}.values())), f"{fin}+cứu") if evs else (None, fin)

for f in sorted(fdir.glob("*.json")):
    rec = json.loads(f.read_text())
    if not (rec["status"].startswith("split") or rec.get("was_split")): continue
    d = json.loads(doc_path(rec["name"]).read_text()); res, fin = read(build_messages(system, d), rescue=False)
    if res is not None:
        new = to_record(rec["name"], d, res.events, rec["secs"], status="ok_lenient", cache_hit=False, rounds=1, error="", was_split=True); how = f"nguyên bài đọc được ({len(res.events)} sự kiện, finish={fin})"
    else:
        chunks = merge_small(d["cleaned_content"], d["token_count"], 600); cm = chunk_messages(system, d, chunks); evs = []; bad = 0; info = []
        for i, m in enumerate(cm):
            r2, fin2 = read(m)
            if r2 is None: bad += 1
            else: evs += r2.events
            info.append(len(r2.events) if r2 else None)
        new = to_record(rec["name"], d, evs, rec["secs"], status="split" if not bad else "split_partial", cache_hit=False, rounds=1, error=f"{bad}/{len(chunks)} phần lỗi" if bad else "", split_fallback=True, chunks=len(chunks), chunks_failed=bad, chunk_events=info, whole_error=f"finish={fin}")
        how = f"nguyên bài hỏng (finish={fin}); tách {len(chunks)} phần, hỏng {bad}, sự kiện {sum(x or 0 for x in info)}"
    print(rec["name"][-28:], rec["status"], "->", new["status"], "|", len(rec["events"]), "->", len(new["events"]), "|", how)
    if not a.dry_run: f.write_text(json.dumps(new, indent=1, ensure_ascii=False))
