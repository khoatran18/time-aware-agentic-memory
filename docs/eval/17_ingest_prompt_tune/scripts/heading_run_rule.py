"""Thử quy tắc mã 'cùng mục': các chunk liền nhau có cùng dòng tiêu đề (Title | Section) coi là một giai đoạn; end của mỗi chunk = end muộn nhất trong cả dãy (nếu không ongoing). Không gọi LLM.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/heading_run_rule.py"""
import json, re, sys
from pathlib import Path
S = Path(__file__).parent; sys.path.insert(0, str(S))
src = open(S / "end_from_dates.py").read().split('run("T20b q8"')[0]
ns = {"__file__": str(S / "end_from_dates.py")}; exec(compile(src, "efd", "exec"), ns)
ROOT, D, ok, ym = ns["ROOT"], ns["D"], ns["ok"], ns["ym"]
def head(t): return t.split("\n", 1)[0].strip()
def efd(lab, dts):
    for cid, x in lab.items():
        ys = sorted({m for d in dts.get(cid, []) for m in re.findall(r"\d{4}(?:-\d{2})?", str(d))})
        if x["start"] and x["status"] != "ongoing" and (not x["end"] or x["status"] == "unknown") and len({y[:4] for y in ys}) >= 2:
            lab[cid] = dict(start=x["start"], end=ys[-1], status="known", text=x["text"])
def hrun(lab, order, only_unknown=False):
    n = 0; i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and head(lab[order[j + 1]]["text"]) == head(lab[order[i]]["text"]) and "|" in head(lab[order[i]]["text"]): j += 1
        run = order[i:j + 1]
        if len(run) > 1:
            ends = [lab[c]["end"] for c in run if lab[c]["start"] and lab[c]["end"] and lab[c]["status"] != "ongoing"]
            if ends:
                mx = max(ends)
                for c in run:
                    x = lab[c]
                    if x["start"] and x["status"] != "ongoing" and (not x["end"] or x["end"] < mx) and not (only_unknown and x["status"] == "known"):
                        lab[c] = dict(start=x["start"], end=mx, status="known", text=x["text"]); n += 1
        i = j + 1
    return n
def run(name, extr, cache, pagefile, reffile, limit=20, with_dates=True):
    rows = [json.loads(l) for l in open(D / f"extractions/{extr}")]
    ref = [r for r in json.load(open(D / reffile)) if r.get("ref_start")]
    pids = [l.strip() for l in open(ROOT / pagefile) if l.strip()][:limit]
    order = [r["chunk_id"] for r in rows]
    mk = lambda: {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"], text=r["text"]) for r in rows}
    res = [sum(ok(mk().get(r["chunk_id"]), r) for r in ref)]
    lab = mk(); efd(lab, ns["dates_by_chunk"](cache, pids)) if with_dates else None
    res.append(sum(ok(lab.get(r["chunk_id"]), r) for r in ref))
    n1 = hrun(lab, order); res.append(sum(ok(lab.get(r["chunk_id"]), r) for r in ref))
    lab2 = mk(); n2 = hrun(lab2, order); res.append(sum(ok(lab2.get(r["chunk_id"]), r) for r in ref))
    print(f"{name}: /{len(ref)} | gốc {res[0]} | +end_from_dates {res[1]} | +heading_run {res[2]} (đổi {n1}) | chỉ heading_run {res[3]} (đổi {n2})")
if __name__ == "__main__":
    run("T20b q8", "gpt_tq8b_T20b_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_tq8b", "local/tune_ingest/pages_T20b.txt", "reference_labels_tune20b.json")
    run("T20 q8", "gpt_tq8_T20_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_T20.txt", "reference_labels_tune20.json")
    run("A20 q8", "gpt_q8_A_extractions.jsonl", "ingest_surplus_gpt_4o_mini_gpt_q8", "local/tune_ingest/pages_A.txt", "reference_labels.json")
    for tag, pf, lim in [("gpt_q2_A90", "local/tune_ingest/pages_A.txt", 60), ("gpt_q2_B90", "local/tune_ingest/pages_B.txt", 30)]:
        pass
