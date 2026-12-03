"""Schema sự kiện ECT-QA và bước hậu xử lý sau LLM (grounding, ESG, bỏ trùng). Sao từ ingest_trial10.py (bản chốt v10), tách khỏi mã chạy."""
import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator

TRACKS = ["revenue", "margin", "earnings", "cash_flow", "capital_return", "balance_sheet", "costs_tax", "operations_kpi", "sector_metrics", "guidance_other"]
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
    compared_to: str = ""   # trường không dùng từ v7; model lỡ điền thì bỏ, không để lỗi cả bài

    @field_validator("metric", mode="before")
    @classmethod
    def _lower(cls, v): return re.sub(r"[^a-z0-9_]", "_", str(v).strip().lower())

    @field_validator("period_start", "period_end", "compared_to", mode="before")
    @classmethod
    def _year_only(cls, v, info):   # "2016" -> 2016-Q1 (đầu) / 2016-Q4 (cuối); "2021-06" -> quý chứa tháng đó
        v = (v or "").strip()
        m = re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])(-\d{2})?", v)
        if m: return f"{m.group(1)}-Q{(int(m.group(2)) - 1) // 3 + 1}"
        return (v + ("-Q4" if info.field_name == "period_end" else "-Q1")) if v.isdigit() and len(v) == 4 and info.field_name != "compared_to" else v

    @field_validator("compared_to", mode="after")
    @classmethod
    def _cmp(cls, v): return v if re.fullmatch(r"(\d{4}(-Q[1-4])?)?", v or "") else ""

    @field_validator("kind", mode="after")
    @classmethod
    def _kind(cls, v):
        v = (v or "").lower()
        return "change_pct" if ("pct" in v or "percent" in v) else "change_abs" if ("abs" in v or "change" in v or "diff" in v) else "ratio" if ("ratio" in v or "multiple" in v) else "level"

    @field_validator("scope", mode="after")
    @classmethod
    def _scope(cls, v):
        v = (v or "").lower()
        return "industry" if ("industr" in v or "market" in v or "peer" in v or "index" in v) else "segment" if ("segment" in v or "region" in v or "business" in v) else "portfolio" if ("portfolio" in v or "subsid" in v or "acquir" in v) else "company"

    @field_validator("basis", mode="after")
    @classmethod
    def _basis(cls, v): return "guidance" if "guid" in (v or "").lower() else "actual"


class Out(BaseModel):
    events: list[Event]

    @field_validator("events", mode="before")
    @classmethod
    def _drop_bad(cls, v):
        """Một sự kiện sai định dạng (vd period_end trống, '2021-H2') chỉ bị bỏ riêng nó, không làm hỏng cả phản hồi."""
        if not isinstance(v, list): return v
        ok = []
        for o in v:
            try: ok.append(Event.model_validate(o))
            except Exception: pass
        return ok


ESG = re.compile(r"\bghg|greenhouse|emission|methane|flaring|water_reuse|water supplied|reuse source|net[_ -]zero|climate|\bcarbon", re.I)


def norm(x: str) -> str:
    return re.sub(r"\s+", " ", x.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-").replace("\xa0", " ")).strip().lower()


def grounded(e: Event, text: str) -> bool:
    """Câu trích phải có nguyên văn trong bài; giá trị phải nằm trong câu trích."""
    ev = norm(e.evidence)
    if not ev or ev not in text: return False
    return (not e.value) or norm(e.value) in ev or all(x in ev for x in re.findall(r"\d+(?:\.\d+)?", e.value.replace(",", "")))


def post(events: list[Event], text: str):
    """Trả (giữ, số ESG, số trùng, danh sách không grounded)."""
    kept, seen, n_esg, n_dup, bad = [], set(), 0, 0, []
    for e in events:
        if not grounded(e, text): bad.append(e); continue
        if ESG.search(e.metric + " " + e.claim): n_esg += 1; continue
        k = (e.metric, e.period_start, e.period_end, e.basis, e.value, e.claim.strip().lower())
        if k in seen: n_dup += 1; continue
        seen.add(k); kept.append(e)
    return kept, n_esg, n_dup, bad
