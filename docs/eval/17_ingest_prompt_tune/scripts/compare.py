"""So các lần chạy ingest trên cùng 20 trang: lọc nhầm theo câu, theo chunk vàng, kiểm McNemar. Không gọi LLM.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/compare.py"""
import json
from pathlib import Path
from scipy.stats import binomtest
D = Path(__file__).resolve().parents[1]
TAGS = ["base", "q1", "q2", "gpt_q2"]
perq = {t: {r["question"]: r for r in json.load(open(D / f"perq/perq_{t}.json"))} for t in TAGS}
out = {}
for t in TAGS:
    ch = [json.loads(l) for l in open(D / f"extractions/{t}_A_extractions.jsonl")]
    g = {(r["page_id"], r["gold_chunk"]) for r in perq[t].values()}
    gb = {(r["page_id"], r["gold_chunk"]) for r in perq[t].values() if r["misfiltered"]}
    out[t] = dict(chunks=len(ch), start_null=sum(c["start"] is None for c in ch), llm_error=sum(c["reason"] == "llm_error" for c in ch),
                  end_known=sum(c["end_status"] == "known" for c in ch), end_unknown=sum(c["end_status"] == "unknown" for c in ch),
                  end_ongoing=sum(c["end_status"] == "ongoing" for c in ch), questions=len(perq[t]),
                  misfiltered_questions=sum(r["misfiltered"] for r in perq[t].values()), gold_chunks=len(g), misfiltered_gold_chunks=len(gb))
pairs = {}
for a, b in [("base", "q1"), ("base", "q2"), ("q1", "q2"), ("q2", "gpt_q2")]:
    qs = perq[a].keys() & perq[b].keys()
    oa = sum(perq[a][q]["misfiltered"] and not perq[b][q]["misfiltered"] for q in qs)
    ob = sum((not perq[a][q]["misfiltered"]) and perq[b][q]["misfiltered"] for q in qs)
    both = sum(perq[a][q]["misfiltered"] and perq[b][q]["misfiltered"] for q in qs)
    pairs[f"{a}_vs_{b}"] = dict(only_a=oa, only_b=ob, both=both, mcnemar_p=round(binomtest(oa, oa + ob, 0.5).pvalue, 3) if oa + ob else 1.0)
json.dump(dict(per_run=out, paired=pairs), open(D / "results.json", "w"), indent=1)
print(json.dumps(dict(per_run=out, paired=pairs), indent=1))
