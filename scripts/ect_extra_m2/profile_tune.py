"""Chạy profiler (câu hỏi -> cửa sổ quý + track mềm) trên nhóm tune 50 câu rồi đo: cửa sổ phủ hết quý bằng chứng chưa, bề rộng cửa sổ, track.
    python scripts/ect_extra_m2/profile_tune.py [--prompt profiler_extra_m2] [--idx local/profiler/tune50_idx.json]   (GPT-4o-mini qua Surplus, thinking không áp dụng; cache data/llm_cache/profiler_extra_m2)"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, field_validator
from ect_schema import TRACKS
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured


class Profile(BaseModel):
    period_start: str | None = None
    period_end: str | None = None
    tracks: list[str] = []

    @field_validator("period_start", "period_end")
    @classmethod
    def _q(cls, v):
        if v is not None and not re.fullmatch(r"\d{4}-Q[1-4]", v): raise ValueError(v)
        return v

    @field_validator("tracks")
    @classmethod
    def _t(cls, v): return [t for t in v if t in TRACKS][:3]


def idx(s): y, q = s.split("-Q"); return int(y) * 4 + int(q) - 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--prompt", default="profiler_extra_m2"); ap.add_argument("--idx", default="local/profiler/tune50_idx.json"); ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cfg = load_config(); run_dir = setup_logging(cfg); system = prompt_path(a.prompt).read_text(encoding="utf-8")
    llm = get_llm(cfg, "surplus_gpt_4o_mini"); chain = llm.with_structured_output(Profile)
    cache = SqliteCache(ROOT / "data/llm_cache/profiler_extra_m2/cache.sqlite", threadsafe=True)
    qs = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text()); ids = json.loads((ROOT / a.idx).read_text())
    def run(i):
        with query_context(f"profiler-{i}"):
            try: return i, invoke_structured(llm, chain, Profile, [("system", system), ("human", qs[i]["question"])], cache=cache)
            except Exception as e: return i, repr(e)[:120]
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run, ids))
    cover = n_ans = 0; widths = []
    for i, p in res:
        q = qs[i]; ev = sorted(idx(f"{e['year']}-Q{e['quarter'][1]}") for e in q["evidence_list"])
        if isinstance(p, str): print("LỖI", i, p); continue
        lo = idx(p.period_start) if p.period_start else -10**6; hi = idx(p.period_end) if p.period_end else 10**6
        if ev:
            n_ans += 1; ok = all(lo <= x <= hi for x in ev); cover += ok
            if hi - lo < 10**5: widths.append(hi - lo + 1)
            if not ok: print("THIẾU", i, p.period_start, p.period_end, "evidence", [f"{x // 4}-Q{x % 4 + 1}" for x in ev], "|", q["question"][:110])
        else: print("KHÔNG-EVIDENCE", i, p.period_start, p.period_end, p.tracks, "|", q["question"][:110])
    print(f"câu có evidence {n_ans}: cửa sổ phủ hết quý bằng chứng {cover}; bề rộng trung bình (cửa sổ đóng) {sum(widths) / max(1, len(widths)):.1f} quý | log {run_dir}")
    json.dump({str(i): (p.model_dump() if not isinstance(p, str) else p) for i, p in res}, open(ROOT / "local/profiler/last_run.json", "w"), indent=1)
