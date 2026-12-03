"""Tune prompt trả lời (M2, ECT-QA Bảng III): retrieval -> LLM trả lời -> LLM chấm (correct/incorrect/refusal) trên một nhóm câu có hồ sơ profiler.
    python scripts/ect_extra_m2/answer_tune.py [--idx local/profiler/tune50_idx.json] [--profiles local/profiler/profiles91.json] [--k 5] [--prompt answer_extra_m2] [--tag a1]
GPT-4o-mini qua `surplus_gpt_4o_mini`; cache `data/llm_cache/answer_extra_m2` (trả lời) và `judge_extra_m2` (chấm); khóa cache gồm model + prompt + đầu vào."""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel
from typing import Literal
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured
from company_match import build_aliases, load_companies, match
from retrieve import Retriever, fmt, CORPUS, qname


class Check(BaseModel):
    item: str
    value: str | None = None


class Ans(BaseModel):
    checks: list[Check] = []
    refusal: bool
    answer: str


class Verdict(BaseModel):
    label: Literal["correct", "incorrect", "refusal"]
    reason: str = ""


def header(q, names, p, out):
    per = f"{p['period_start'] or 'open'} to {p['period_end'] or 'open'}" if (p["period_start"] or p["period_end"]) else "not stated"
    notes = []
    if not names: notes.append("no company in the question matches a covered company; events below are the nearest matches over all companies")
    if "window_dropped" in out["flags"]: notes.append("no event exists in the period asked; events below are the nearest matches over all periods")
    elif "window_widened" in out["flags"]: notes.append("the period asked was widened by one quarter to find events")
    a, b = (p["period_start"] and int(p["period_start"][:4]) * 4 + int(p["period_start"][-1]) - 1), (p["period_end"] and int(p["period_end"][:4]) * 4 + int(p["period_end"][-1]) - 1)
    if (a is not None and a > CORPUS[1]) or (b is not None and b < CORPUS[0]): notes.append("the period asked is OUTSIDE the quarters the corpus covers")
    if names and p["tracks"]:                       # gợi ý do mã tính: công ty nêu trong câu hỏi mà không có sự kiện nào thuộc track được hỏi trong kỳ hỏi
        miss = [n for n in names if not any(e["company"] == n and e["track"] in p["tracks"] and (b is None or e["start_idx"] <= b) and (a is None or e["end_idx"] >= a) for e in out["events"])]
        if miss: notes.append(f"for these companies named in the question, no event of topic {'/'.join(p['tracks'])} was found in the period asked: {'; '.join(miss)}")
    return (f"Question: {q}\nCompanies in the question that the corpus covers: {'; '.join(names) if names else 'none'}\nPeriod asked: {per}\n"
            f"Quarters covered by the corpus: {qname(CORPUS[0])} to {qname(CORPUS[1])}\nRetrieval notes: {'; '.join(notes) if notes else 'none'}\n\nEVENTS ({len(out['events'])}):\n" + "\n".join(fmt(e) for e in out["events"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--idx", default="local/profiler/tune50_idx.json"); ap.add_argument("--profiles", default="local/profiler/profiles91.json"); ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--prompt", default="answer_extra_m2"); ap.add_argument("--judge", default="judge_extra_m2"); ap.add_argument("--tag", default="a1"); ap.add_argument("--expand-track", action="store_true"); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--show", type=int, default=40)
    a = ap.parse_args()
    cfg = load_config(); run_dir = setup_logging(cfg)
    qs = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text()); ids = json.loads((ROOT / a.idx).read_text()); prof = json.loads((ROOT / a.profiles).read_text())
    comp = load_companies(); al = build_aliases(comp); R = Retriever(cfg, k=a.k, union=False, expand_by="track" if a.expand_track else "metric")
    sys_a = prompt_path(a.prompt).read_text(encoding="utf-8"); sys_j = prompt_path(a.judge).read_text(encoding="utf-8")
    llm = get_llm(cfg, "surplus_gpt_4o_mini"); ca = llm.with_structured_output(Ans); cj = llm.with_structured_output(Verdict)
    cache_a = SqliteCache(ROOT / "data/llm_cache/answer_extra_m2/cache.sqlite", threadsafe=True); cache_j = SqliteCache(ROOT / "data/llm_cache/judge_extra_m2/cache.sqlite", threadsafe=True)
    def build(i):
        q = qs[i]; names = [comp[c] for c in match(q["question"], al)]; p = prof[str(i)]
        out = R.retrieve(q["question"], p["period_start"], p["period_end"], p["tracks"], names); return i, (header(q["question"], names, p, out), out)
    with ThreadPoolExecutor(a.workers) as ex: ctx = dict(ex.map(build, ids))      # retrieval song song
    def run(i):
        q = qs[i]
        with query_context(f"ans-{i}"):
            try:
                r = invoke_structured(llm, ca, Ans, [("system", sys_a), ("human", ctx[i][0])], cache=cache_a)
                v = invoke_structured(llm, cj, Verdict, [("system", sys_j), ("human", f"Question: {q['question']}\nGold answer: {q['answer']}\nModel answer: {'(refused) ' if r.refusal else ''}{r.answer}")], cache=cache_j)
                return i, r, v
            except Exception as e: return i, None, repr(e)[:120]
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run, ids))
    rows = []; cnt = {"ans": {"correct": 0, "incorrect": 0, "refusal": 0}, "unans": {"correct": 0, "incorrect": 0, "refusal": 0}}
    for i, r, v in res:
        q = qs[i]; g = "unans" if not q["evidence_list"] else "ans"
        if r is None: print("LỖI", i, v); continue
        cnt[g][v.label] += 1
        if (g == "ans" and v.label != "correct") or (g == "unans" and v.label != "refusal"):
            print(f"--- {i} [{g}] gold: {q['answer'][:160]} | nhãn {v.label} ({v.reason})\n    Q: {q['question'][:200]}\n    A: {'(từ chối) ' if r.refusal else ''}{r.answer[:260]} | sự kiện {len(ctx[i][1]['events'])}")
        rows.append(dict(idx=i, group=g, label=v.label, refusal=r.refusal, checks=[c.model_dump() for c in r.checks], answer=r.answer, gold=q["answer"], reason=v.reason, n_events=len(ctx[i][1]["events"])))
    na, nu = sum(cnt["ans"].values()), sum(cnt["unans"].values())
    print(f"\n[{a.tag}] câu trả lời được {na}: correct {cnt['ans']['correct']}, incorrect {cnt['ans']['incorrect']}, refusal {cnt['ans']['refusal']} | câu không trả lời được {nu}: refusal đúng {cnt['unans']['refusal']}, trả lời sai {cnt['unans']['incorrect'] + cnt['unans']['correct']} | log {run_dir}")
    (ROOT / f"local/profiler/answer_{a.tag}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
