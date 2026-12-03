"""Đo mặt trái của quy tắc end_from_dates: chunk vàng có vào Case 1 không (start<=mốc hỏi<=end) và có bao nhiêu chunk KHÁC cùng trang cũng vào Case 1 (nhiễu). Không gọi LLM.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/end_rule_precision.py"""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
src = open(Path(__file__).parent / "end_from_dates.py").read().split("run(\"T20b q8\"")[0]
ns = {"__file__": str(Path(__file__).parent / "end_from_dates.py")}; exec(compile(src, "efd", "exec"), ns)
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
def key(ym, last): y, m = ym; return (y, m or (12 if last else 1))
def L(v): return v if isinstance(v, list) else json.loads(v.replace("'", '"'))
def para_starts(page):
    c, pos, out = page["context"], 0, []
    for p in page["paragraphs"]:
        t = p["text"].strip(); probe = t[:30]; i = c.find(probe, pos) if probe else -1
        out.append(i if i >= 0 else None)
        if i >= 0: pos = i + 1
    return out
def ym2(s, last=False):
    p = s[:10].split("-"); return (int(p[0]), int(p[1]) if len(p) > 1 else (12 if last else 1))
def apply_rule(rows, dts):
    out = {}
    for r in rows:
        x = dict(start=r["start"], end=r["end"], status=r["end_status"])
        ys = sorted({m for d in dts.get(r["chunk_id"], []) for m in re.findall(r"\d{4}(?:-\d{2})?", str(d))})
        if x["start"] and x["status"] != "ongoing" and (not x["end"] or x["status"] == "unknown") and len({y[:4] for y in ys}) >= 2:
            x = dict(start=x["start"], end=ys[-1], status="known")
        out[r["chunk_id"]] = x
    return out
def case1(x, qs, qe):
    if not x["start"]: return False
    s = ym2(x["start"])
    if qe and s > key(qe, True): return False
    if x["status"] == "ongoing" or not x["end"]: return True
    return not (qs and ym2(x["end"], True) < key(qs, False))
def run(name, extr, cache, pagefile, limit=20):
    rows = [json.loads(l) for l in open(ROOT / "docs/eval/17_ingest_prompt_tune/extractions" / extr)]
    pids = [l.strip() for l in open(ROOT / pagefile) if l.strip()][:limit]
    dts = ns["dates_by_chunk"](cache, pids)
    base = {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"]) for r in rows}
    after = apply_rule(rows, dts)
    import heading_run_rule as H
    texts = {r["chunk_id"]: r["text"] for r in rows}
    lab = {c: dict(x, text=texts[c]) for c, x in after.items()}; H.hrun(lab, [r["chunk_id"] for r in rows])
    hr = {c: {k: v for k, v in x.items() if k != "text"} for c, x in lab.items()}
    pages = {}
    for l in open(ROOT / "dataset/full_dataset/pages.jsonl"):
        p = json.loads(l)
        if p["page_id"] in pids: pages[p["page_id"]] = p
    Q = [x for x in (json.loads(l) for l in open(ROOT / "dataset/full_dataset/C/dev.hard.jsonl")) if x["page_id"] in pids]
    tot = dict(n=0, g0=0, g1=0, d0=0, d1=0, p0=0, p1=0, ch=0)
    for x in Q:
        p = pages[x["page_id"]]; st = para_starts(p); f0 = L(x["from"])[0]
        cand = [i for i, s in enumerate(st) if s is not None and s <= f0]
        qt = qtime(x["question"])
        if not cand or qt is None: continue
        gid = f"{x['page_id']}#{cand[-1]}"
        if gid not in base: continue
        others = [c for c in base if c.startswith(x["page_id"] + "#") and c != gid]
        qs, qe = qt; tot["n"] += 1
        g0, g1 = case1(base[gid], qs, qe), case1(after[gid], qs, qe)
        d0 = sum(case1(base[c], qs, qe) for c in others); d1 = sum(case1(after[c], qs, qe) for c in others)
        if not g1:
            a = after[gid]; why = "không start" if not a["start"] else ("start sau mốc" if qe and ym2(a["start"]) > key(qe, True) else "end trước mốc")
            tot.setdefault("why_" + why, 0); tot["why_" + why] += 1
            if os.environ.get("SHOW"): print(why, "|", x["question"][:90], "|", a["start"] and a["start"][:10], a["end"] and a["end"][:10], a["status"], "| gold", x["time_start"], x["time_end"])
        g2 = case1(hr[gid], qs, qe); d2 = sum(case1(hr[c], qs, qe) for c in others); tot["g2"] = tot.get("g2", 0) + g2; tot["d2"] = tot.get("d2", 0) + d2
        tot["g0"] += g0; tot["g1"] += g1; tot["d0"] += d0; tot["d1"] += d1; tot["p0"] += len(others); tot["ch"] += int(base[gid] != after[gid])
    n = tot["n"]
    print(f"{name}: {n} câu | chunk vàng vào Case 1: {tot['g0']} -> {tot['g1']} | chunk khác vào Case 1 (TB/câu): {tot['d0']/n:.2f} -> {tot['d1']/n:.2f} (trên {tot['p0']/n:.1f} chunk khác/câu)")
    print(f"  + heading_run: chunk vàng {tot['g2']}; chunk khác TB/câu {tot['d2']/n:.2f}")
    print({k: v for k, v in tot.items() if k.startswith("why_")})
run("A20 q8", "gpt_q8_A_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_A.txt")
