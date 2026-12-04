"""Chấm lại các câu trả lời đã có (k<K>.jsonl) bằng judge kiểu paper (từng yếu tố của câu trả lời): không chạy lại truy xuất hay trả lời.
    python scripts/ect_extra_m2/rejudge.py --k 5     (rồi --k 20)   -> local/ect_run/<tag>/k<K>_j2.jsonl, summary_k<K>_j2.json
Mỗi câu: n_correct, n_incorrect, n_correct_refusal, n_wrong_refusal, n_missing. Tỉ lệ mỗi câu = số yếu tố / tổng yếu tố (tổng 3 tỉ lệ = 1), rồi lấy trung bình trên các câu:
  Correct = (correct + correct_refusal) / tổng; Refusal = wrong_refusal / tổng; Incorrect = incorrect / tổng. `n_missing` (ý của đáp án vàng bị bỏ sót) chỉ báo riêng.
GPT-4o-mini qua `surplus_gpt_4o_mini`, cache data/llm_cache/judge_extra_m2_elem."""
import argparse, json, statistics as st, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured
from answer_run import llm_stats, stage, llm_block, dist, f1, rouge_l


class Elem(BaseModel):
    n_correct: int = 0
    n_incorrect: int = 0
    n_correct_refusal: int = 0
    n_wrong_refusal: int = 0
    n_missing: int = 0


def fr(e, group):
    e = dict(e)
    if group == "unans": e["n_correct_refusal"] += e["n_wrong_refusal"]; e["n_wrong_refusal"] = 0      # gold unanswerable: mọi lần từ chối là từ chối đúng (theo định nghĩa)
    else: e["n_wrong_refusal"] += e["n_correct_refusal"]; e["n_correct_refusal"] = 0           # gold có đáp án: từ chối chỉ có thể là từ chối nhầm
    tot = e["n_correct"] + e["n_incorrect"] + e["n_correct_refusal"] + e["n_wrong_refusal"]
    if tot == 0: return dict(correct=0.0, refusal=0.0, incorrect=1.0, correct_refusal=0.0, empty=True)   # không có yếu tố nào: tính là sai
    return dict(correct=(e["n_correct"] + e["n_correct_refusal"]) / tot, refusal=e["n_wrong_refusal"] / tot, incorrect=e["n_incorrect"] / tot, correct_refusal=e["n_correct_refusal"] / tot, empty=False)


def agg(rows):
    if not rows: return None
    for r in rows: r["e"] = dict(r["e"], **({"n_correct_refusal": r["e"]["n_correct_refusal"] + r["e"]["n_wrong_refusal"], "n_wrong_refusal": 0} if r["group"] == "unans" else {"n_wrong_refusal": r["e"]["n_wrong_refusal"] + r["e"]["n_correct_refusal"], "n_correct_refusal": 0}))
    m = lambda k: round(st.mean(r["f"][k] for r in rows), 4)
    full = sum(1 for r in rows if r["e"]["n_incorrect"] == 0 and r["e"]["n_wrong_refusal"] == 0 and r["e"]["n_missing"] == 0 and (r["e"]["n_correct"] + r["e"]["n_correct_refusal"]) > 0)
    return dict(n=len(rows), correct=m("correct"), refusal=m("refusal"), incorrect=m("incorrect"), correct_refusal_only=m("correct_refusal"), missing_per_q=round(st.mean(r["e"]["n_missing"] for r in rows), 3), fully_correct_questions=full, fully_correct_rate=round(full / len(rows), 4))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--k", type=int, required=True); ap.add_argument("--tag", default="t3_old"); ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(); K = a.k
    cfg = load_config(); run_dir = setup_logging(cfg); d = ROOT / "local/ect_run" / a.tag; t_run = time.perf_counter()
    rows = [json.loads(l) for l in (d / f"k{K}.jsonl").read_text().splitlines()]
    llm = get_llm(cfg, "surplus_gpt_4o_mini"); cj = llm.with_structured_output(Elem); sys_j = prompt_path("judge_extra_m2").read_text(encoding="utf-8")
    cache = SqliteCache(ROOT / "data/llm_cache/judge_extra_m2_elem/cache.sqlite", threadsafe=True)
    def run(r):
        for n in range(8):                                # 404 của Surplus: thử lại có chờ
            o = run_once(r)
            if o["e"] is not None: return o
            time.sleep(15 * (n + 1))
        return o
    def run_once(r):
        with query_context(f"rejudge-k{K}-{r['idx']}"):
            try:
                v = invoke_structured(llm, cj, Elem, [("system", sys_j), ("human", f"Question: {r['question']}\nGold answer: {r['gold']}\nModel answer: {'(refused) ' if r.get('refusal_flag') else ''}{r.get('answer') or ''}")], cache=cache)
                return dict(idx=r["idx"], e=v.model_dump(), error=None)
            except Exception as ex: return dict(idx=r["idx"], e=None, error=repr(ex)[:150])
    with ThreadPoolExecutor(a.workers) as ex: out = list(ex.map(run, rows))
    S = llm_stats(run_dir); by = {o["idx"]: o for o in out}; res = []
    for r in rows:
        o = by[r["idx"]]
        if o["e"] is None: continue
        res.append(dict(idx=r["idx"], rouge_l=rouge_l(r.get("answer"), r["gold"]), f1=f1(r.get("answer"), r["gold"]), group=r["group"], subset=r["subset"], question_type=r["question_type"], reasoning_type=r["reasoning_type"], e=o["e"], f=fr(o["e"], r["group"]), old_label=r["label"], judge_llm=stage(S.get(f"rejudge-k{K}-{r['idx']}"))))
    (d / f"k{K}_j2.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in res) + "\n")
    ans = [x for x in res if x["group"] == "ans"]; un = [x for x in res if x["group"] == "unans"]
    agree = Counter((x["old_label"], "correct" if x["f"]["correct"] >= .999 else ("refusal" if x["f"]["refusal"] + x["f"]["correct_refusal"] >= .999 else "mixed/incorrect")) for x in res)
    summ = dict(k=K, questions=len(rows), judged=len(res), errors=len(rows) - len(res), wall_s=round(time.perf_counter() - t_run, 1), run_dir=str(run_dir), judge_prompt="judge_extra_m2 (j2, element-wise)",
                rouge_f1_paper_tokenization=dict(answerable_496=dict(rouge_l=round(st.mean(x["rouge_l"] for x in ans), 4), f1=round(st.mean(x["f1"] for x in ans), 4)), all_656_literal_text=dict(rouge_l=round(st.mean(x["rouge_l"] for x in res), 4), f1=round(st.mean(x["f1"] for x in res), 4))),
                all=agg(res), answerable=agg(ans), unanswerable=agg(un),
                by_subset={s: agg([x for x in res if x["subset"] == s]) for s in sorted({x["subset"] for x in res})},
                by_question_type={s: agg([x for x in res if x["question_type"] == s]) for s in sorted({x["question_type"] for x in res})},
                by_reasoning_type={s: agg([x for x in res if x["reasoning_type"] == s]) for s in sorted({x["reasoning_type"] for x in res})},
                judge_llm=llm_block(res, "judge_llm"), old_vs_new_label=[dict(old=k[0], new=k[1], n=v) for k, v in sorted(agree.items())])
    (d / f"summary_k{K}_j2.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    print(json.dumps(dict(all=summ["all"], answerable=summ["answerable"], unanswerable=summ["unanswerable"], held_out=summ["by_subset"].get("no_dev"), errors=summ["errors"], wall_s=summ["wall_s"]), indent=1, ensure_ascii=False))
