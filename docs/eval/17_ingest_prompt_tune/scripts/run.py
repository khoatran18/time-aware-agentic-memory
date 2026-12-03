"""Chạy ingest (gán mốc) bằng Qwen trên Kaggle cho một tập trang dev, song song theo trang, rồi chấm.
Dùng: KAGGLE_QWEN_URL=.../v1 KAGGLE_QWEN_KEY=... python local/tune_ingest/run.py --pages A --prompt src/tam/llm/prompts/ingest_m1.md --tag base
"""
import argparse, ast, json, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from tam.config.loader import load_config
from tam.ingestion.chunking import chunk_document
from tam.ingestion.loaders.timeqa import load_pages
from tam.ingestion.time_extraction import TimeExtractor
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm

ap = argparse.ArgumentParser()
ap.add_argument("--pages", default="A"); ap.add_argument("--prompt", required=True); ap.add_argument("--tag", required=True)
ap.add_argument("--retry-missing", action="store_true"); ap.add_argument("--year-hints", action="store_true"); ap.add_argument("--profile", default="kaggle_qwen"); ap.add_argument("--workers", type=int, default=12); ap.add_argument("--batch-size", type=int, default=30); ap.add_argument("--limit", type=int, default=None)
a = ap.parse_args(); T0_RUN = time.time()
OUT = ROOT / "local/tune_ingest/out"; OUT.mkdir(exist_ok=True)
pids = [l.strip() for l in open(ROOT / f"local/tune_ingest/pages_{a.pages}.txt") if l.strip()][: a.limit]
cfg = load_config(); llm = get_llm(cfg, a.profile); llm.streaming = True  # có byte chảy liên tục: tránh đường hầm Cloudflare cắt yêu cầu im lặng quá ~100 giây (giả thuyết, chưa kiểm)
from langchain_core.callbacks import UsageMetadataCallbackHandler
CBK = UsageMetadataCallbackHandler()
try: llm.callbacks = [CBK]   # đếm token vào/ra/cache của các lần gọi thật (lần trúng cache không gọi nên không tính)
except Exception as e: print("không gắn được callback đếm token:", e)
PN = "qwen" if a.profile == "kaggle_qwen" else a.profile
cache = SqliteCache(ROOT / f"data/llm_cache/ingest_{PN}_{a.tag}/cache.sqlite", threadsafe=True)
import tam.ingestion.time_extraction as _te
from pydantic import Field as _F
class ChunkTimeD(_te.ChunkTime):   # giữ trường `dates` trong cache để quan sát (schema repo bỏ qua trường lạ)
    dates: list[str] | None = _F(default=None, description="Every year or date written in the chunk text that belongs to its own facts (full dates, month-year, bare years, both ends of a range, decades, dates in words such as 'mid-2009' -> '2009'). Empty only if the text has no such year")
class BatchTimes(_te.BatchTimes):  # giữ tên BatchTimes: khóa cache dùng tên schema
    items: list[ChunkTimeD]
import os
if os.environ.get("PLAIN_SCHEMA") != "1": _te.BatchTimes = BatchTimes   # PLAIN_SCHEMA=1: schema nguyên bản của repo (không có `dates`), dùng cho prompt v3 gốc

if a.retry_missing:   # LLM hay bỏ mục ở cuối lô (3/20 trang T20b: 8/11, 16/17, 2/30 mục): hỏi lại đúng các chunk thiếu
    _orig_invoke = _te.invoke_structured
    def _invoke_retry(llm_, chain_, schema_, messages_, **kw):
        out = _orig_invoke(llm_, chain_, schema_, messages_, **kw)
        if out is None: return out
        body = messages_[-1][1]; want = {int(m) for m in re.findall(r"(?m)^\[(\d+)\] ", body)}
        for _ in range(2):
            miss = sorted(want - {it.index for it in out.items})
            if not miss: break
            note = (f"\n\nYour answer is missing the items for chunk(s) {', '.join(map(str, miss))}. Return an item ONLY for these "
                    f"chunk(s), with the same index numbers; use the other chunks as context. Do not repeat the others.")
            more = _orig_invoke(llm_, chain_, schema_, list(messages_[:-1]) + [(messages_[-1][0], body + note)], **kw)
            if more is None: break
            out.items.extend(it for it in more.items if it.index in miss)
        return out
    _te.invoke_structured = _invoke_retry

if a.year_hints:   # sau mỗi chunk thêm dòng "Years found by a text scan": danh sách kiểm cho LLM (mã quét, LLM quyết năm nào mô tả sự kiện)
    _YR = re.compile(r"\b(1[0-9]{3}|20[0-3][0-9])\b"); _prev_inv = _te.invoke_structured
    def _hint(llm_, chain_, schema_, messages_, **kw):
        role, body = messages_[-1]
        parts = re.split(r"(?m)^(?=\[\d+\] )", body); out_parts = []
        for pt in parts:
            if not pt.strip(): continue
            ys = sorted(set(_YR.findall(pt))); out_parts.append(pt.rstrip("\n") + (f"\n(Years found in this chunk by a text scan: {', '.join(ys)})" if ys else "\n(Years found in this chunk by a text scan: none)") + "\n")
        return _prev_inv(llm_, chain_, schema_, list(messages_[:-1]) + [(role, "\n".join(out_parts))], **kw)
    _te.invoke_structured = _hint
ext = TimeExtractor(llm, prompt=Path(a.prompt).read_text(encoding="utf-8"), cache=cache, prompt_version=a.tag, batch_size=a.batch_size)
docs = {d.doc_id: d for d in load_pages(ROOT / "dataset/full_dataset/pages.jsonl", pids)}

def work(pid):
    d = docs[pid]; ch = chunk_document(d); res = ext.extract(d.title, ch); return pid, ch, res
t0 = time.time(); rows = {}
from concurrent.futures import as_completed
import logging; logging.basicConfig(level=logging.WARNING)
with ThreadPoolExecutor(a.workers) as ex:
    futs = {ex.submit(work, p): p for p in docs}
    for fu in as_completed(futs):
        pid, ch, res = fu.result(); rows[pid] = (ch, res)
        err = sum(1 for r in res if r.reason == "llm_error")
        print(f"[{time.time()-t0:5.0f}s] xong {len(rows)}/{len(docs)} {pid} ({len(ch)} chunk, llm_error={err})", flush=True)
print(f"ingest {len(rows)} trang, {sum(len(c) for c,_ in rows.values())} chunk, {time.time()-t0:.0f}s", flush=True)
with open(OUT / f"{a.tag}_{a.pages}_extractions.jsonl", "w") as f:
    for pid, (ch, res) in rows.items():
        for c, r in zip(ch, res):
            f.write(json.dumps({"chunk_id": c.chunk_id, "start": r.span.start.isoformat() if r.span else None, "end": r.span.end.isoformat() if r.span and r.span.end else None,
                                "end_status": r.end_status, "reason": r.reason, "ongoing_downgraded": r.ongoing_downgraded, "note": r.note, "text": c.text[:300]}, ensure_ascii=False) + "\n")

# ---- chấm: chunk vàng + mốc của câu hỏi
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
def md(s):
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{4})\b", s)
    if m: return int(m.group(2)), MON[m.group(1)]
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s)
    return (int(m.group(1)), None) if m else None
def qtime(q):
    """(q_start, q_end) là (năm, tháng|None); before X: (None, X); after X: (X, None)."""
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
Q = [json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")]
Q = [x for x in Q if x["page_id"] in rows]
ctx = {json.loads(l)["page_id"]: json.loads(l) for l in open(ROOT / "dataset/full_dataset/pages.jsonl") if json.loads(l)["page_id"] in rows}
cnt = Counter(); bad = []
for x in Q:
    ch, res = rows[x["page_id"]]; page = ctx[x["page_id"]]
    f, e = L(x["from"]), L(x["end"]); tg = L(x["targets"]); c = page["context"]
    snip = re.sub(r"\s+", " ", c[max(0, f[0] - 25): e[0]]).strip()
    gi = None
    for i, p in enumerate(page["paragraphs"]):
        if snip and snip in re.sub(r"\s+", " ", p["text"]): gi = i; break
    if gi is None:
        for i, p in enumerate(page["paragraphs"]):
            if tg[0] in p["text"]: gi = i; break
    cnt["câu"] += 1
    if gi is None: cnt["không định vị chunk vàng"] += 1; continue
    # chunk_id = doc_id#chỉ số section (chunk_document bỏ section rỗng nhưng giữ chỉ số)
    idx = {c_.chunk_id: (c_, r_) for c_, r_ in zip(ch, res)}
    cid = f"{x['page_id']}#{gi}"
    if cid not in idx: cnt["chunk vàng rỗng"] += 1; continue
    r = idx[cid][1]; qt = qtime(x["question"])
    if qt is None: cnt["không đọc được mốc câu hỏi"] += 1; continue
    cnt["đã chấm"] += 1
    if r.span is None:
        cnt["chunk vàng không có mốc (" + str(r.reason) + ")"] += 1; cnt["lọc nhầm"] += 1; bad.append((x["question"], "no span", r.reason)); continue
    s = (r.span.start.year, r.span.start.month); en = (r.span.end.year, r.span.end.month) if r.span.end else None
    qs, qe = qt; wrong = False
    if qe and (s[0], s[1]) > key(qe, True): wrong = True; why = "start sau mốc hỏi (rò rỉ tương lai bị lọc nhầm)"
    if qs and en and en < key(qs, False): wrong = True; why = "end trước mốc hỏi"
    cnt["end_status=" + r.end_status] += 1
    if wrong: cnt["lọc nhầm"] += 1; bad.append((x["question"], why, f"{r.span.start.date()}→{r.span.end.date() if r.span.end else None}", f"gold {x['time_start']}→{x['time_end']}"))
    gs, ge = re.search(r"\d{4}", str(x["time_start"])), re.search(r"\d{4}", str(x["time_end"]))
    if gs: cnt["start khớp năm vàng"] += int(int(gs.group()) == s[0]); cnt["start có nhãn"] += 1
    if ge and en: cnt["end khớp năm vàng"] += int(int(ge.group()) == en[0]); cnt["end có nhãn"] += 1
n = cnt["đã chấm"] or 1
print(json.dumps(dict(cnt), ensure_ascii=False, indent=1))
print(f"LỌC NHẦM (chunk vàng bị loại hoặc mốc không phủ mốc hỏi): {cnt['lọc nhầm']}/{n} = {100*cnt['lọc nhầm']/n:.1f}%")
if cnt["start có nhãn"]: print(f"start khớp năm nhãn: {100*cnt['start khớp năm vàng']/cnt['start có nhãn']:.1f}%")
if cnt["end có nhãn"]: print(f"end khớp năm nhãn: {100*cnt['end khớp năm vàng']/cnt['end có nhãn']:.1f}% (n={cnt['end có nhãn']})")
json.dump(bad, open(OUT / f"{a.tag}_{a.pages}_errors.json", "w"), ensure_ascii=False, indent=1)

_u = {"profile": a.profile, "tag": a.tag, "pages": len(pids), "elapsed_s": round(time.time() - T0_RUN, 1), "usage": CBK.usage_metadata}
json.dump(_u, open(OUT / f"{a.tag}_{a.pages}_usage.json", "w"), ensure_ascii=False, indent=1); print("usage:", json.dumps(_u, ensure_ascii=False))
