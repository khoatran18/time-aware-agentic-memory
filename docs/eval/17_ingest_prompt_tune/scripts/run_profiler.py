"""Chạy RangeProfiler (profiler_m1 v2 hoặc --prompt khác) trên các câu hỏi extra, chấm với mốc đọc từ chữ câu hỏi (qtime)."""
import argparse, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from tam.config.loader import load_config
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.query.range_profiler import RangeProfiler
from tam.query.time_range import expand_partial
ap = argparse.ArgumentParser(); ap.add_argument("--prompt"); ap.add_argument("--tag", required=True); ap.add_argument("--questions", default="docs/eval/17_ingest_prompt_tune/questions_20pages.jsonl"); ap.add_argument("--profile", default="surplus_gpt_4o_mini")
a = ap.parse_args()
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
def md(s):
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{4})\b", s)
    if m: return int(m.group(2)), MON[m.group(1)]
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s); return (int(m.group(1)), None) if m else None
def qtime(q):
    m = re.search(r"\b(early|mid|late) (\d{2,3})0s\b", q)
    if m:
        d = int(m.group(2)) * 10; k = m.group(1); span = 100 if len(m.group(2)) == 2 else 10
        a_, b_ = {"early": (0, .33), "mid": (.34, .66), "late": (.67, .99)}[k]
        return "exact", (d + int(span * a_ + (.5 if k != "early" else 0)) if span == 10 else d + round(span * a_), None), (d + (3 if k == "early" else 6 if k == "mid" else 9) if span == 10 else d + round(span * b_), None)
    m = re.search(r"between (.+?) and (.+?)\??$", q)
    if m and md(m.group(1)) and md(m.group(2)): return "exact", md(m.group(1)), md(m.group(2))
    m = re.search(r"\bbefore (.+?)\??$", q)
    if m and md(m.group(1)): return "before", md(m.group(1)), None
    m = re.search(r"\bafter (.+?)\??$", q)
    if m and md(m.group(1)): return "after", md(m.group(1)), None
    m = re.search(r"\b(?:in|during|on|at) ((?:[A-Z][a-z]{2,8}\.? )?\d{4})\??$", q)
    if m and md(m.group(1)): return "exact", md(m.group(1)), md(m.group(1))
    return None
qs = [json.loads(l) for l in open(ROOT / a.questions)]
cfg = load_config(); llm = get_llm(cfg, a.profile)
cache = SqliteCache(ROOT / f"data/llm_cache/profiler_extra_{a.tag}/cache.sqlite", threadsafe=True)
prompt = Path(a.prompt).read_text() if a.prompt else None
P = RangeProfiler(llm, prompt=prompt, cache=cache, repair_before=True)
T = datetime(2026, 12, 2, tzinfo=timezone.utc); res = []; ok = 0; n = 0
for q in qs:
    t = qtime(q["question"]); out = P.extract(q["question"], T)
    r = dict(q=q["question"], out=out.model_dump())
    if t:
        n += 1; b, s, e = t
        def ym(x, last):
            y, m = x; return expand_partial(f"{y}-{m:02d}" if m else str(y))[1 if last else 0].date().isoformat()
        exp = dict(bound=b, qs=ym(s, False), qe=ym(e, True) if e else None)
        got = P.build(out, q["question"], T)
        good = out.bound == b and got.t_req.date().isoformat() == exp["qs"] and (b != "exact" or got.t_end.date().isoformat() == exp["qe"]) and not out.use_t_now
        r.update(exp=exp, got=dict(qs=got.t_req.date().isoformat(), qe=got.t_end.date().isoformat()), ok=good); ok += good
    res.append(r)
json.dump(res, open(ROOT / f"local/tune_ingest/out/profiler_{a.tag}.json", "w"), indent=1, ensure_ascii=False)
print(f"{ok}/{n} đúng (chấm được {n}/{len(qs)} câu)")
for r in res:
    if r.get("ok") is False or "exp" not in r: print("SAI" if "exp" in r else "KHÔNG CHẤM", r["q"], r["out"]["t_start"], r["out"]["t_end"], r["out"]["bound"], r["out"]["use_t_now"], r.get("exp"), r.get("got"))
