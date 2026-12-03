"""Ingest thử ECT-QA: mỗi transcript (1 công ty x 1 quý) -> danh sách sự kiện theo 10 track + khóa chỉ số. Cache riêng, Flex, một lần.
Chạy từ gốc repo: set -a; . ./.env; set +a; python local/ect_trial/ingest_trial.py"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, field_validator
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from tam.config.loader import load_config
from tam.config.logging import setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.structured import invoke_structured

TRACKS = ["revenue", "margin", "earnings", "cash_flow", "capital_return", "balance_sheet", "costs_tax", "operations_kpi", "sector_metrics", "guidance_other"]
FILES = ["energy-EOG-2021-q2", "energy-EOG-2021-q3", "real_estate-SPG-2021-q2", "real_estate-SPG-2021-q3", "information_technology-ADSK_US-2021-q2", "information_technology-ADSK_US-2021-q3"]
if os.environ.get("ECT_GLOB"): FILES = sorted(f.stem for part in ("old", "new") for f in (ROOT / f"dataset/external/ect_qa/data/{part}").glob(os.environ["ECT_GLOB"]))   # vd ECT_GLOB="*EOG*"
Q = r"^\d{4}-Q[1-4]$"
class Event(BaseModel):
    track: Literal[tuple(TRACKS)]  # type: ignore
    metric: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    claim: str
    evidence: str = ""
    value: str = ""
    period_start: str = Field(default="", pattern=r"^(\d{4}-Q[1-4])?$")
    period_end: str = Field(pattern=Q)
    basis: str = "actual"
    is_current: bool = False
    kind: str = "level"
    scope: str = "company"
    compared_to: str = ""   # v6: kỳ đối chiếu của một mức thay đổi; "" nếu giá trị không phải thay đổi
    @field_validator("metric", mode="before")
    @classmethod
    def _lower(cls, v): return re.sub(r"[^a-z0-9_]", "_", str(v).strip().lower())   # "deals_over_1M_apac" -> chữ thường
    @field_validator("period_start", "period_end", "compared_to", mode="before")
    @classmethod
    def _year_only(cls, v, info):   # "2016" -> 2016-Q1 (đầu) / 2016-Q4 (cuối)
        v = (v or "").strip()
        import re
        m = re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])(-\d{2})?", v)   # "2021-06" hoặc "2021-06-30" -> quý chứa tháng đó
        if m: return f"{m.group(1)}-Q{(int(m.group(2)) - 1) // 3 + 1}"
        return (v + ("-Q4" if info.field_name == "period_end" else "-Q1")) if v.isdigit() and len(v) == 4 and info.field_name != "compared_to" else v
    @field_validator("compared_to", mode="after")
    @classmethod
    def _cmp(cls, v): return v if re.fullmatch(r"(\d{4}(-Q[1-4])?)?", v or "") else ""   # trường không dùng từ v7: model lỡ điền "historical" thì bỏ, không để lỗi cả bài
    @field_validator("kind", mode="after")
    @classmethod
    def _kind(cls, v):   # model lỡ viết "change_absolute", "percentage"... thì chuẩn hóa, không để lỗi cả bài
        v = (v or "").lower()
        return "change_pct" if ("pct" in v or "percent" in v) else "change_abs" if ("abs" in v or "change" in v or "diff" in v) else "ratio" if ("ratio" in v or "multiple" in v) else "level"
    @field_validator("scope", mode="after")
    @classmethod
    def _scope(cls, v):
        v = (v or "").lower()
        return "industry" if ("industr" in v or "market" in v or "peer" in v or "index" in v) else "segment" if ("segment" in v or "region" in v or "business" in v) else "portfolio" if ("portfolio" in v or "subsid" in v or "acquir" in v) else "company"
    @field_validator("basis", mode="after")
    @classmethod
    def _basis(cls, v): return "guidance" if "guid" in (v or "").lower() else "actual"   # gộp historical vào actual
class Out(BaseModel):
    events: list[Event]
VER = sys.argv[1] if len(sys.argv) > 1 else "v2"   # phiên bản prompt: local/ect_trial/prompts/ingest_<VER>.md
SYSTEM = (Path(__file__).parent / f"prompts/ingest_{VER}.md").read_text()
def _n(x): return re.sub(r"\s+", " ", x.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2013", "-").replace("\u2014", "-").replace("\xa0", " ")).strip().lower()
cfg = load_config(); setup_logging(cfg)
llm = get_llm(cfg, "surplus_gemini_25_flash_lite_flex"); llm.max_tokens = 16000; chain = llm.with_structured_output(Out)
llm_g = get_llm(cfg, "google_25_flash_lite"); llm_g.max_output_tokens = 16000; chain_g = llm_g.with_structured_output(Out)
cache = SqliteCache(ROOT / f"data/llm_cache/ect_trial_{VER}/cache.sqlite", threadsafe=True)
TEXT = {}
def run(name):
    d = json.load(open(next(p for p in (ROOT / f"dataset/external/ect_qa/data/{x}/{name}.json" for x in ("old", "new")) if p.exists()))); TEXT[name] = _n(d["cleaned_content"])
    msg = f"Company: {d['company_name']} ({d['stock_code']}), sector: {d['sector']}\nCall: {d['quarter'].upper()} {d['year']}\n\n{d['cleaned_content']}"
    t0 = time.perf_counter(); r = None; how = "google"; m = [("system", SYSTEM), ("human", msg)]
    try:
        if not os.environ.get("USE_GOOGLE"): raise RuntimeError("bỏ qua Google: 2.5 Flash-Lite trả 404 no longer available to new users (kiểm 2026-12-03)")
        r = invoke_structured(llm_g, chain_g, Out, m, cache=cache)      # 1. Google trực tiếp
    except Exception as e:
        how = "surplus_flex"
        for k in range(2):                                              # 2. Surplus (luôn Flex); không hạ về giá chuẩn
            try: r = invoke_structured(llm, chain, Out, m, cache=cache)
            except Exception as e2: print(name, "flex lỗi:", repr(e2)[:140]); time.sleep(5)
            if r: break
    return name, d["token_count"], (r.events if r else None), time.perf_counter() - t0, how
with ThreadPoolExecutor(6) as ex: res = list(ex.map(run, FILES))
import re
ESG = re.compile(r"\bghg|greenhouse|emission|methane|flaring|water_reuse|water supplied|reuse source|net[_ -]zero|climate|\bcarbon", re.I)
def grounded(e, text):
    ev = _n(e.evidence)
    if not ev or ev not in text: return False                      # trích dẫn phải có nguyên văn trong bài
    return (not e.value) or _n(e.value) in ev or all(x in ev for x in re.findall(r"\d+(?:\.\d+)?", e.value.replace(",", "")))   # giá trị phải nằm trong trích dẫn
def post(events, text):
    kept, seen, n_esg, n_dup, n_bad = [], set(), 0, 0, 0
    global BAD; BAD = []
    for e in events:
        if not grounded(e, text): n_bad += 1; BAD.append(e); continue
        if VER in ("v1", "v2", "v3", "v5", "v6", "v7", "v8", "v9", "v10") and ESG.search(e.metric + " " + e.claim): n_esg += 1; continue   # từ v4 ESG vào track esg_other, không lọc
        k = (e.metric, e.period_start, e.period_end, e.basis, e.value, e.claim.strip().lower())
        if k in seen: n_dup += 1; continue
        seen.add(k); kept.append(e)
    return kept, n_esg, n_dup, n_bad
out = {n: dict(tokens=t, secs=round(s, 1), tier=h, events=[e.model_dump() for e in ev] if ev else None) for n, t, ev, s, h in res}
for n, t, ev, s, h in res:
    if ev: k, ne, nd, nb = post(ev, TEXT[n]); out[n].update(events=[dict(e.model_dump(), start_unknown=not e.period_start) for e in k], dropped_esg=ne, dropped_dup=nd, dropped_ungrounded=nb, ungrounded=[dict(metric=b.metric, value=b.value, claim=b.claim, evidence=b.evidence) for b in BAD], raw_events=len(ev))
json.dump(out, open(ROOT / f"local/ect_trial/out_{os.environ.get('OUT_NAME', VER)}.json", "w"), indent=1, ensure_ascii=False)
for n, v in out.items():
    ev = v["events"] or []
    from collections import Counter
    print(n, v["tokens"], "tok", len(ev), "events", v["secs"], "s", dict(Counter(e["track"] for e in ev)))
print("cache", cache.hits, cache.misses)
