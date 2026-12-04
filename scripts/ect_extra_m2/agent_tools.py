"""Công cụ cho agent M2 trên ECT-QA (Qdrant + Neo4j của pipeline M2). Ba công cụ, mô tả có sẵn mã công ty, định dạng kỳ, id sự kiện để agent khỏi phải dò.
  search_events  : tìm ngữ nghĩa trong Qdrant, lọc cứng theo công ty và cửa sổ quý (đây là bước vector của pipeline), top `limit` MỖI công ty.
  timeline       : từ một sự kiện đi theo [TIẾP_THEO] cùng `metric` trong cửa sổ quý (đây là bước graph của pipeline), trả theo thứ tự quý.
  coverage       : công ty có bao nhiêu sự kiện mỗi quý (theo track), để biết quý nào có dữ liệu mà không phải đoán.
    from agent_tools import EctTools;  tools = EctTools(cfg).tools()"""
from __future__ import annotations
import re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, Field
from qdrant_client import models as qm
from tam.tools.base import AgentTool, ToolError, ToolResult
from company_match import load_companies
from retrieve import Retriever, qidx, qname, CORPUS
from ect_cfg import COLLECTION, cy

TRACKS = ["revenue", "earnings", "cash_flow", "margin", "costs_tax", "balance_sheet", "capital_return", "operations_kpi", "sector_metrics", "guidance_other"]


def line(e: dict) -> str:
    when = e["period_start"] if e["period_start"] == e["period_end"] else f"{e['period_start']}→{e['period_end']}"
    span = "" if e["start_idx"] == e["end_idx"] else f" [MULTI-QUARTER: {e['end_idx'] - e['start_idx'] + 1} quarters]"
    return f"{e['event_id']} | {e['company']} | {when}{span} | {e['track']}/{e['metric']} | {e['basis']} | {e['claim']} (value: {e['value']})"


class SearchArgs(BaseModel):
    query: str = Field(description="What to look for, in plain words, e.g. 'free cash flow' or 'full year revenue guidance'.")
    companies: list[str] = Field(default_factory=list, description="Company codes (e.g. ['EOG','SPG']). Strongly recommended: the search returns the best `limit` events for EACH company listed, so no company is crowded out. Empty = all companies.")
    period_start: str | None = Field(default=None, description="First quarter, format 'YYYY-Q#', e.g. '2021-Q1'. Omit for no lower bound.")
    period_end: str | None = Field(default=None, description="Last quarter, same format. Events are kept when the quarter they describe overlaps [period_start, period_end].")
    track: str | None = Field(default=None, description="Optional topic filter, one of: " + ", ".join(TRACKS) + ". Use it only when sure; when unsure leave it empty.")
    basis: str | None = Field(default=None, description="'actual' (reported result) or 'guidance' (forward-looking). Omit for both.")
    limit: int = Field(default=8, ge=1, le=25, description="Events returned per company.")


class TimelineArgs(BaseModel):
    company: str | None = Field(default=None, description="Company code, e.g. 'EOG'. With `query`: the tool finds the starting events itself (you do not need an event id).")
    query: str | None = Field(default=None, description="The metric in plain words, e.g. 'free cash flow' or 'net revenue retention rate'. The best matching events of the company in the window are the starting points; the tool then follows the time links from each of them.")
    event_id: str | None = Field(default=None, description="Alternative to company+query: a starting event id returned by search_events, e.g. 'energy-EOG-2021-q2#14'.")
    period_start: str | None = Field(default=None, description="First quarter 'YYYY-Q#' to return; omit for the whole corpus.")
    period_end: str | None = Field(default=None, description="Last quarter 'YYYY-Q#'.")
    seeds: int = Field(default=3, ge=1, le=10, description="How many best-matching starting events to follow (with company+query). Each one gives the full list of its metric.")


class CoverageArgs(BaseModel):
    company: str = Field(description="Company code, e.g. 'EOG'.")
    track: str | None = Field(default=None, description="Optional topic filter (see search_events).")


class Item(BaseModel):
    label: str = Field(description="What the value belongs to, e.g. 'Baidu 2023-Q1' or 'EOG'.")
    value: str | None = Field(default=None, description="The value copied from the event with its unit and currency, e.g. 'RMB 4.5 billion', '$422 million', '-$215 million', '12%'. null when no event states it.")


class CompareArgs(BaseModel):
    items: list[Item] = Field(description="Every item to compare, one entry each, including the ones with no value (value null).")


SCALE = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "mm": 1e6, "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12}


def parse_amount(v: str):
    """'RMB 4.5 billion' -> (4.5e9, 'RMB'); '-$215 million' -> (-2.15e8, 'USD'); '12%' -> (12.0, '%'); None khi không đọc được."""
    t = v.strip().lower().replace(",", ""); m = re.search(r"(-|negative |\(|a use of cash of )?\s*([a-z]{0,3}\$|\$|rmb|usd|eur|gbp|cad|aud|jpy|inr|chf)?\s*(-)?\s*(\d+(?:\.\d+)?)\s*(thousand|million|billion|trillion|mm|bn|k|m|b)?\b\s*(%|percent)?", t)
    if not m: return None
    num = float(m.group(4)) * SCALE.get(m.group(5) or "", 1.0); neg = bool(m.group(1) and m.group(1).strip() in ("-", "negative", "(")) or bool(m.group(3))
    cur = "%" if m.group(6) else ({"$": "USD", "us$": "USD", "usd": "USD", "rmb": "RMB"}.get((m.group(2) or "").strip(), (m.group(2) or "").strip().upper()) or "")
    return (-num if neg else num, cur)


class EctTools:
    def __init__(self, cfg, collection=COLLECTION, profile="openai_small_surplus", max_chars=9000):
        self.R = Retriever(cfg, collection=collection, profile=profile); self.max_chars = max_chars
        self.name = load_companies(); self.by_alias = {}
        for code, n in self.name.items(): self.by_alias[code.lower()] = n; self.by_alias[n.lower()] = n
        self.stats = dict(search=0, timeline=0, coverage=0)

    def _names(self, companies):
        out = []
        for c in companies:
            n = self.by_alias.get(c.strip().lower())
            if n is None: raise ToolError(f"unknown company {c!r}; valid codes: {', '.join(sorted(self.name))}")
            out.append(n)
        return out

    @staticmethod
    def _window(a, b):
        for p in (a, b):
            if p is not None and (len(p) != 7 or p[4:6] != "-Q" or p[6] not in "1234" or not p[:4].isdigit()): raise ToolError(f"bad quarter {p!r}; use 'YYYY-Q#', e.g. '2021-Q3'")
        a, b = qidx(a), qidx(b)
        if a is not None and b is not None and a > b: raise ToolError("period_start is after period_end; swap them")
        return a, b

    @staticmethod
    def _outside(a, b):
        """True khi cửa sổ nằm hẳn ngoài 2020-Q1..2023-Q4 (kho không có dữ liệu ở đó)."""
        return (a is not None and a > CORPUS[1]) or (b is not None and b < CORPUS[0])

    def _cut(self, lines):
        out, n = [], 0
        for l in lines:
            if n + len(l) > self.max_chars: out.append(f"... (output cut at {self.max_chars} characters; narrow the companies, quarters or track)"); break
            out.append(l); n += len(l) + 1
        return "\n".join(out)

    def _fetch(self, ids):
        with self.R.neo.session() as s: return {r["e"]["event_id"]: dict(r["e"]) for r in s.run("MATCH (e:Event) WHERE e.event_id IN $ids RETURN e", ids=list(ids)).data()}

    def search_events(self, query, companies, period_start, period_end, track, basis, limit):
        self.stats["search"] += 1; names = self._names(companies); a, b = self._window(period_start, period_end)
        if track is not None and track not in TRACKS: raise ToolError(f"unknown track {track!r}; use one of {', '.join(TRACKS)}")
        if self._outside(a, b): return ToolResult(f"no events: the window {period_start or '...'} to {period_end or '...'} is outside the quarters the corpus covers ({qname(CORPUS[0])} to {qname(CORPUS[1])})")
        vec = self.R.emb.embed([query])[0]; T = dict(qdrant_s=0.0, n_qdrant=0); lines = []
        for grp in ([[n] for n in names] or [None]):
            flt = self.R._filter(grp, a, b); must = list(flt.must) if flt else []
            if track: must.append(qm.FieldCondition(key="track", match=qm.MatchValue(value=track)))
            if basis: must.append(qm.FieldCondition(key="basis", match=qm.MatchValue(value=basis)))
            hits = []
            if a is not None and b is not None:           # trước hết các sự kiện nằm TRỌN trong cửa sổ; sự kiện nhiều quý (cả năm, guidance) chỉ điền chỗ còn lại, không chen mất sự kiện một quý
                inner = [c for c in must if not (isinstance(c, qm.FieldCondition) and c.key in ("start_idx", "end_idx"))] + [qm.FieldCondition(key="start_idx", range=qm.Range(gte=a)), qm.FieldCondition(key="end_idx", range=qm.Range(lte=b))]
                hits = self.R._search(vec, qm.Filter(must=inner), limit, T)
            if len(hits) < limit:
                seen = {p["event_id"] for p, _ in hits}
                hits += [h for h in self.R._search(vec, qm.Filter(must=must) if must else None, limit + len(hits), T) if h[0]["event_id"] not in seen][:limit - len(hits)]
            full = self._fetch([p["event_id"] for p, _ in hits])      # payload Qdrant chỉ có trường lọc; claim, metric, value nằm ở Neo4j
            ev = sorted((full[p["event_id"]] for p, _ in hits if p["event_id"] in full), key=lambda e: (e["start_idx"], e["end_idx"]))
            if grp: lines.append(f"## {grp[0]}: {len(ev)} events" + ("" if ev else " (none in this window/filter)"))
            lines += [line(e) for e in ev]
        txt = self._cut(lines) if lines else "no events"
        return ToolResult(txt, chunk_ids=tuple(l.split(" | ")[0] for l in txt.split("\n") if " | " in l))

    def timeline(self, company, query, event_id, period_start, period_end, seeds):
        """Điểm xuất phát (event_id, hoặc top `seeds` theo cosine của công ty trong cửa sổ) -> theo [TIẾP_THEO] cùng metric cùng công ty -> danh sách đủ, theo thứ tự quý; mỗi metric một khối."""
        self.stats["timeline"] += 1; a, b = self._window(period_start, period_end)
        if self._outside(a, b): return ToolResult(f"no events: the window is outside the quarters the corpus covers ({qname(CORPUS[0])} to {qname(CORPUS[1])})")
        lo = CORPUS[0] if a is None else max(a, CORPUS[0]); hi = CORPUS[1] if b is None else min(b, CORPUS[1])
        if event_id: start = [event_id]
        elif company and query:
            n = self._names([company])[0]; T = dict(qdrant_s=0.0, n_qdrant=0)
            hits = self.R._search(self.R.emb.embed([query])[0], self.R._filter([n], a, b), seeds, T); start = [p["event_id"] for p, _ in hits]
            if not start: return ToolResult(f"no events of {n} match '{query}' in this window")
        else: raise ToolError("give either company and query, or event_id")
        blocks, ids = [], []
        with self.R.neo.session() as s:
            seen = set()
            for sid in start:
                seed = s.run("MATCH (e:Event {event_id: $id}) RETURN e.metric AS metric, e.company AS company", id=sid).data()
                if not seed: raise ToolError(f"unknown event_id {sid!r}; use an id returned by search_events")
                key = (seed[0]["company"], seed[0]["metric"])
                if key in seen: continue
                seen.add(key)
                rows = s.run("MATCH (s:Event {event_id: $id}) OPTIONAL MATCH (s)-[:TIẾP_THEO*0..80]-(e:Event) WHERE e.metric = s.metric AND e.company = s.company AND e.start_idx <= $hi AND e.end_idx >= $lo "
                             "WITH DISTINCT e WHERE e IS NOT NULL RETURN e ORDER BY e.start_idx, e.end_idx", id=sid, lo=lo, hi=hi).data()
                ev = [dict(r["e"]) for r in rows]; blocks += [f"## {key[0]} / metric '{key[1]}', {qname(lo)} to {qname(hi)}: {len(ev)} events"] + [line(e) for e in ev]; ids += [e["event_id"] for e in ev]
        return ToolResult(self._cut(blocks), chunk_ids=tuple(ids))

    def coverage(self, company, track):
        self.stats["coverage"] += 1; n = self._names([company])[0]
        with self.R.neo.session() as s:
            rows = s.run("MATCH (e:Event {company: $c}) WHERE $t IS NULL OR e.track = $t RETURN e.start_idx AS q, count(*) AS n ORDER BY q", c=n, t=track).data()
        if not rows: return ToolResult(f"{n}: no events" + (f" for track {track}" if track else ""))
        have = {r["q"]: r["n"] for r in rows}
        txt = ", ".join(f"{qname(q)}:{have.get(q, 0)}" for q in range(CORPUS[0], CORPUS[1] + 1))
        return ToolResult(f"{n}{' / ' + track if track else ''}: events per quarter (events describe the quarter shown; 0 = nothing extracted): {txt}")

    def compare_values(self, items):
        self.stats["compare"] = self.stats.get("compare", 0) + 1; items = [Item(**i) if isinstance(i, dict) else i for i in items]   # AgentTool.call đưa vào dict (model_dump)
        missing = [i.label for i in items if i.value is None or not i.value.strip() or i.value.strip().lower() in ("null", "none", "n/a")]
        parsed = [(i.label, i.value, parse_amount(i.value)) for i in items if i.label not in missing]
        bad = [l for l, v, p in parsed if p is None]; ok = sorted(((p[0], l, v, p[1]) for l, v, p in parsed if p is not None), reverse=True)
        cur = {c for _, _, _, c in ok}; out = []
        if ok: out.append("ranking, highest to lowest (numbers compared as written, currencies NOT converted): " + "; ".join(f"{l} = {v}" for _, l, v, _ in ok))
        if len(cur) > 1: out.append(f"note: mixed units/currencies {sorted(c or 'none' for c in cur)}; the ranking compares the amounts as stated")
        if bad: out.append("could not read a number from: " + "; ".join(bad))
        if missing: out.append(f"MISSING VALUE for {len(missing)} item(s): {'; '.join(missing)}. The comparison is incomplete: search again for these items; if still missing after two different searches, refuse (Refusal: yes) and name them.")
        else: out.append("all items have a value: the winner is the first in the ranking; do not refuse.")
        return ToolResult("\n".join(out))

    def tools(self):
        return [AgentTool("search_events", "Semantic search over extracted earnings-call events (one fact each: claim, value, quarter it describes). Returns for each company the best `limit` events, first those lying entirely inside the window, then (if fewer) longer events that overlap it, in time order. Events marked [MULTI-QUARTER] (year-to-date totals, full-year guidance, 'since 2016') also appear when they overlap the window; they are NOT the value of one quarter. Line format: event_id | company | period | track/metric | basis | claim (value).", SearchArgs, self.search_events),
                AgentTool("timeline", "Follow one metric of one company through time. Give company + query (the metric in words) and a quarter window: the tool finds the best matching events, then follows the time links between quarters and returns the FULL list of that metric (every quarter that has an event), in quarter order, one block per metric. Use it first for any question about several quarters, a trend or 'each quarter'. Events marked [MULTI-QUARTER] in the list are totals/guidance, not the value of one quarter.", TimelineArgs, self.timeline),
                AgentTool("compare_values", "Compare several values (highest/lowest/ranking questions). Pass every item with the value copied from its event (null when you could not find it). It reads the amounts with their scale (thousand, million, billion), ranks them, and tells you whether any item is missing. Use it for every 'which is highest/lowest/largest/smallest' question instead of comparing in your head.", CompareArgs, self.compare_values),
                AgentTool("coverage", "Number of extracted events per quarter for one company (optionally one track), 2020-Q1 to 2023-Q4. Use it to tell 'quarter has no data' from 'search missed it'.", CoverageArgs, self.coverage)]
