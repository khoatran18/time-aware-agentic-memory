"""Cứu phần JSON hoàn chỉnh từ phản hồi bị cắt (finish_reason=length) trong llm_raw.jsonl. Không gọi LLM.
Dùng: python local/ect_trial/salvage.py <llm_raw.jsonl> <tên bài> <out_json>"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / "local/ect_trial/ingest_trial10.py").read_text().split("VER = sys.argv")[0]
ns = {"__file__": str(ROOT / "local/ect_trial/ingest_trial10.py")}; sys.path.insert(0, str(ROOT / "src")); exec(src, ns)
Event, _n = ns["Event"], None
def _n(x): return re.sub(r"\s+", " ", x.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-").replace("\xa0", " ")).strip().lower()
raw, name, outp = sys.argv[1:4]
r = [json.loads(x) for x in open(raw)][0]; txt = r["outputs"][0]["text"] if isinstance(r["outputs"][0], dict) and "text" in r["outputs"][0] else str(r["outputs"][0])
txt = txt[txt.index("["):] if "[" in txt else txt
dec = json.JSONDecoder(); i = txt.index("{") ; evs = []
while True:
    try: j = txt.index("{", i); o, k = dec.raw_decode(txt, j); evs.append(o); i = k
    except Exception: break
evs = [o for o in evs if isinstance(o, dict) and "track" in o and "metric" in o]
d = next(json.load(open(p)) for p in [ROOT / f"dataset/external/ect_qa/data/{x}/{name}.json" for x in ("old", "new")] if p.exists()); text = _n(d["cleaned_content"])
ok, seen, bad = [], set(), 0
for o in evs:
    try: e = Event(**o)
    except Exception: bad += 1; continue
    ev = _n(e.evidence)
    if not ev or ev not in text or (e.value and not (_n(e.value) in ev or all(x in ev for x in re.findall(r"\d+(?:\.\d+)?", e.value.replace(",", ""))))): bad += 1; continue
    k = (e.metric, e.period_start, e.period_end, e.basis, e.value, e.claim.strip().lower())
    if k in seen: continue
    seen.add(k); ok.append(dict(e.model_dump(), start_unknown=not e.period_start))
print("sự kiện hoàn chỉnh", len(evs), "| lỗi/không grounded", bad, "| giữ", len(ok))
out = json.load(open(outp)); out[name].update(events=ok, raw_events=len(evs), salvaged=True); json.dump(out, open(outp, "w"), indent=1, ensure_ascii=False)
