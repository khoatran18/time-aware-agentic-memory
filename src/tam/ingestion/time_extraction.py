"""Trích khoảng hiệu lực [start_time, end_time] của chunk bằng LLM (role `ingestion_time`), rồi chuẩn hóa.

Một lệnh gọi LLM cho cả lô chunk của cùng tài liệu: rẻ hơn gọi từng chunk và LLM thấy được các mốc lân cận để hiểu
"năm sau". Chunk không trích được mốc thì KHÔNG vào kho time-aware (bất biến của đồ án).
"""
from __future__ import annotations

import calendar
import re
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel, Field

from tam.config.logging import get_logger
from tam.ingestion.types import RawChunk, TimeResult, TimeSpan
from tam.llm import prompt_files
from tam.llm.cache import CacheStore
from tam.llm.structured import invoke_structured
from tam.schemas.domains import MAX_DOMAINS_PER_CHUNK, domains_prompt, normalize_domains

logger = get_logger(__name__)

PROMPT_VERSION = "v1"  # phiên bản mặc định; prompt đổi thì tạo file phiên bản mới (v2...), không ghi đè v cũ; xem decisions/03
PROMPT_PATH = prompt_files.prompt_path(f"ingestion_time_{PROMPT_VERSION}")


def prompt_path(version: str) -> Path:
    """Đường dẫn file prompt ingestion theo phiên bản (`v1`, `v2`, `v3`); `v3` là bản đang dùng (`ingestion_time.md`), bản cũ ở prompts/archive/. Không có thì báo lỗi nêu các phiên bản hiện có."""
    try:
        return prompt_files.prompt_path(f"ingestion_time_{version}")
    except FileNotFoundError:
        raise ValueError(f"Không có prompt ingestion phiên bản {version!r}; hiện có: {prompt_files.available_versions('ingestion_time')}") from None
_PARTIAL_DATE = re.compile(r"^(\d{1,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?$")
# Dấu hiệu "còn hiệu lực" mà câu bằng chứng của `ongoing` phải chứa (heuristic cho tiếng Anh, docs/decisions/02)
_ONGOING_CUES = re.compile(
    r"\b(since|present|current|currently|still|remains?|remaining|continues?|continuing|to date|this day|today|now|ongoing|"
    r"incumbent|as of|up to the)\b", re.IGNORECASE)


class ChunkTime(BaseModel):
    """Mốc thời gian LLM trả cho một chunk."""

    index: int = Field(description="Index of the chunk this item refers to")
    start: str | None = Field(default=None, description="Earliest date: YYYY, YYYY-MM or YYYY-MM-DD; null if none")
    reason_domain: str = Field(
        default="",
        description="One short sentence: which words or facts in the chunk make you choose these topic labels. "
                    "Write it BEFORE choosing `domain`",
    )
    domain: list[str] = Field(
        default_factory=list,
        description=f"0 to {MAX_DOMAINS_PER_CHUNK} topic labels from the closed list, dominant topic first",
    )
    reason_end_date: str = Field(
        default="",
        description="One short sentence: why `end` and `ongoing` have these values (which words or chunk show the "
                    "situation stopped or continues, or that nothing says so). Write it BEFORE deciding end/ongoing",
    )
    ongoing_evidence: str = Field(
        default="",
        description="Only when `ongoing` is true: the exact words copied from the chunks that show the situation "
                    "still continues (e.g. 'since 2012', 'is still at the club'). Empty when `ongoing` is false",
    )
    end: str | None = Field(default=None, description="Latest date, same format; null if ongoing or none")
    ongoing: bool = Field(default=False, description="True if the situation continues to the present")


class BatchTimes(BaseModel):
    """Đầu ra có cấu trúc: một mục cho mỗi chunk."""

    items: list[ChunkTime]


class ChunkTimeExtra(ChunkTime):
    """Mục cho prompt `extra`: thêm `dates`, LLM liệt kê năm trước khi chọn `start`/`end` (docs/eval/17). Không đụng `ChunkTime` của M1."""

    dates: list[str] | None = Field(
        default=None,
        description="Every year or date written in the chunk text that belongs to its own facts (full dates, month-year, "
                    "bare years, both ends of a range, decades, dates in words such as 'mid-2009' -> '2009'). Empty only "
                    "if the text has no such year",
    )


class BatchTimesExtra(BaseModel):
    """Đầu ra có cấu trúc của prompt `extra`: một mục cho mỗi chunk."""

    items: list[ChunkTimeExtra]


def parse_partial_date(raw: str, *, end: bool) -> datetime:
    """'1985' / '1985-06' / '1985-06-15' -> datetime UTC. Mốc đầu lấy ngày đầu kỳ, mốc cuối lấy ngày cuối kỳ (bao gồm).

    Chỉ-năm: start -> YYYY-01-01, end -> YYYY-12-31. Chỉ-tháng: ngày 1 hoặc ngày cuối tháng.

    Năm < 1 (trước Công nguyên) bị từ chối: đồ án loại các mốc này (decisions/05).
    """
    m = _PARTIAL_DATE.match(raw.strip())
    if not m:
        raise ValueError(f"không phải ngày dạng YYYY[-MM[-DD]]: {raw!r}")
    year = int(m.group(1))
    month = int(m.group(2)) if m.group(2) else None
    day = int(m.group(3)) if m.group(3) else None
    if year < 1:
        raise ValueError(f"năm không hỗ trợ: {raw!r}")
    if month is None:
        month, day = (12, 31) if end else (1, 1)
    elif day is None:
        day = calendar.monthrange(year, month)[1] if end else 1
    return datetime(year, month, day, tzinfo=timezone.utc)


def to_span(item: ChunkTime) -> TimeResult:
    """Chuẩn hóa một mục LLM trả thành TimeSpan, hoặc giải thích vì sao bỏ."""
    note = item.reason_end_date
    domains = tuple(normalize_domains(item.domain))
    if not item.start:
        return TimeResult(None, "no_time", item.ongoing, note, domains, item.reason_domain, item.ongoing_evidence)
    try:
        start = parse_partial_date(item.start, end=False)
        end = None
        if not item.ongoing:
            end = parse_partial_date(item.end or item.start, end=True)
    except ValueError as exc:
        logger.warning("Mốc thời gian không hợp lệ (index=%s): %s", item.index, exc)
        return TimeResult(None, "invalid_time", item.ongoing, note, domains, item.reason_domain, item.ongoing_evidence)
    if end is not None and end < start:
        logger.warning("end < start (index=%s): start=%s end=%s", item.index, item.start, item.end)
        return TimeResult(None, "invalid_time", item.ongoing, note, domains, item.reason_domain, item.ongoing_evidence)
    status = "ongoing" if item.ongoing else ("known" if item.end else "unknown")
    return TimeResult(
        TimeSpan(start, end), None, item.ongoing, note, domains, item.reason_domain, item.ongoing_evidence,
        end_status=status)


def _norm(text: str) -> str:
    """Chữ thường, gộp khoảng trắng; dùng để so khớp câu bằng chứng với văn bản."""
    return re.sub(r"\s+", " ", text).strip().lower()


def _norm_loose(text: str) -> str:
    """Như `_norm` nhưng bỏ khoảng trắng quanh dấu câu và đưa các dấu gạch về `-` (chỉ cho prompt `extra`).

    Văn bản chunk tách từ có khoảng trắng trước dấu câu ("July 1 , 2020", "2017–present") còn LLM hay chép "July 1, 2020", "2017-present";
    `_norm` cho bằng chứng đúng bị hạ oan (docs/eval/17, mục 31, 32). `_norm` giữ nguyên để M1 không đổi."""
    t = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    t = re.sub(r"\s+([,.;:!?)\]])", r"\1", t)
    t = re.sub(r"([(\[])\s+", r"\1", t)
    return _norm(re.sub(r"\s*-\s*", "-", t))


def ongoing_evidence_ok(evidence: str, corpus_norm: str, norm=_norm) -> bool:
    """Bằng chứng `ongoing` đạt khi (a) nằm nguyên văn trong văn bản của lô chunk (cả trang) và (b) chứa dấu hiệu còn hiệu lực.

    Cho phép bằng chứng ở chunk khác của trang: cùng một sự việc có thể được nói tiếp ở chunk sau (vd chunk 0 "joined City
    in 2010", chunk 1 "is still at the club"). Đã thử bắt bằng chứng nằm trong chính chunk rồi bỏ, xem decisions/02.

    Bỏ qua dấu ngoặc kép bao quanh. Đây là kiểm tra heuristic cho tiếng Anh; xem docs/decisions/02_END_TIME_ONGOING.md.
    """
    ev = norm(evidence).strip("\"'` ")
    return bool(ev) and ev in corpus_norm and bool(_ONGOING_CUES.search(ev))


_YEAR_IN_TEXT = re.compile(r"\b(1[0-9]{3}|20[0-3][0-9])\b")
_DATE_IN_STR = re.compile(r"\d{4}(?:-\d{2})?")
EXTRA_VERSION = "extra"  # prompt_version bật các tùy chọn bên dưới; file prompt ingest_extra_m1.md (M1 dùng v1 đến v3, không đổi)


def add_year_hints(body: str) -> str:
    """Thêm dưới mỗi chunk `[i] ...` một dòng liệt kê các năm bốn chữ số mã quét thấy (danh sách kiểm cho LLM, prompt extra)."""
    parts = []
    for part in re.split(r"(?m)^(?=\[\d+\] )", body):
        if not part.strip():
            continue
        years = sorted(set(_YEAR_IN_TEXT.findall(part)))
        parts.append(f"{part.rstrip()}\n(Years found in this chunk by a text scan: {', '.join(years) if years else 'none'})\n")
    return "\n".join(parts)


def end_from_dates(item: ChunkTime) -> bool:
    """Quy tắc mã sau LLM: `end` rỗng, chunk không ongoing và `dates` của chính LLM có từ hai năm khác nhau thì `end` = mốc muộn nhất.

    LLM hay ghi đủ `dates` nhưng để `end` rỗng (docs/eval/17, mục 19). Không áp khi mốc muộn nhất sớm hơn `start`. Trả True nếu đã sửa."""
    dates = getattr(item, "dates", None)
    if item.end or item.ongoing or not item.start or not dates:
        return False
    found = sorted({m for d in dates for m in _DATE_IN_STR.findall(str(d))})
    if len({y[:4] for y in found}) < 2 or found[-1][:4] < item.start[:4]:
        return False
    item.end = found[-1]
    return True


class TimeExtractor:
    """Gọi LLM trích mốc thời gian cho các chunk của một tài liệu; LLM được tiêm vào."""

    def __init__(
        self, llm: BaseChatModel, *, prompt: str | None = None, batch_size: int = 30, max_attempts: int = 3,
        cache: CacheStore | None = None, prompt_version: str = PROMPT_VERSION,
        year_hints: bool | None = None, retry_missing: bool | None = None, end_from_dates: bool | None = None,
    ) -> None:
        """`llm`: chat model (role ingestion_time). `batch_size`: số chunk tối đa trong một lệnh gọi.

        `prompt_version`: phiên bản file prompt (`ingestion_time_<v>.md`); mặc định `v1` giữ nguyên hành vi cũ. `prompt` (nội dung) thắng nếu có.

        `prompt_version == "extra"` (file `ingest_extra_m1.md`, dùng cho bộ extra, GPT-4o-mini) bật thêm: schema có `dates`, `year_hints` (dòng năm
        quét bằng mã dưới mỗi chunk), `retry_missing` (hỏi lại chunk LLM bỏ sót), `end_from_dates` (mã điền `end`), so khớp bằng chứng `ongoing`
        chịu dấu câu và dấu gạch. Ba tùy chọn để None thì theo `prompt_version`; v1 đến v3 (M1) giữ nguyên hành vi và schema."""
        extra = prompt_version == EXTRA_VERSION
        self._schema = BatchTimesExtra if extra else BatchTimes
        self._norm = _norm_loose if extra else _norm
        self._llm = llm
        self._chain = llm.with_structured_output(self._schema)
        self.prompt_version = prompt_version
        self._prompt = prompt if prompt is not None else prompt_path(prompt_version).read_text(encoding="utf-8")
        self._batch_size = batch_size
        self._max_attempts = max_attempts
        self._cache = cache
        self._year_hints = extra if year_hints is None else year_hints
        self._retry_missing = extra if retry_missing is None else retry_missing
        self._end_from_dates = extra if end_from_dates is None else end_from_dates

    def extract(self, doc_title: str, chunks: Sequence[RawChunk]) -> list[TimeResult]:
        """Kết quả cùng thứ tự với `chunks`. Chunk LLM bỏ sót được coi là không có mốc."""
        results: list[TimeResult] = []
        for lo in range(0, len(chunks), self._batch_size):
            results.extend(self._extract_batch(doc_title, chunks[lo:lo + self._batch_size]))
        return results

    def _extract_batch(self, doc_title: str, batch: Sequence[RawChunk]) -> list[TimeResult]:
        """Một lệnh gọi LLM cho một lô; index trong lô bắt đầu từ 0."""
        system = self._prompt.replace("{doc_title}", doc_title).replace("{domains}", domains_prompt())
        body = "\n\n".join(f"[{i}] {c.text}" for i, c in enumerate(batch))
        if self._year_hints:
            body = add_year_hints(body)
        messages = [("system", system), ("human", body)]
        out = invoke_structured(self._llm, self._chain, self._schema, messages, max_attempts=self._max_attempts, cache=self._cache)
        if out is None:  # lỗi định dạng sau mọi lần thử: không đoán, đánh dấu riêng để không lẫn với "không có mốc"
            return [TimeResult(None, "llm_error") for _ in batch]
        if self._retry_missing:
            out = self._ask_missing(out, system, body, len(batch))
        corpus = self._norm(" ".join(c.text for c in batch))
        downgraded: set[int] = set()
        for item in out.items:
            if item.ongoing and not ongoing_evidence_ok(item.ongoing_evidence, corpus, self._norm):
                logger.warning("Hạ ongoing (chunk %d): bằng chứng không đạt: %r", item.index, item.ongoing_evidence[:80])
                item.ongoing = False
                downgraded.add(item.index)
            if self._end_from_dates and end_from_dates(item):
                logger.debug("end_from_dates (chunk %d): end=%s từ dates=%s", item.index, item.end, item.dates)
            logger.debug("Mốc chunk %d: start=%s end=%s ongoing=%s | %s | %s", item.index, item.start, item.end,
                         item.ongoing, item.reason_end_date, item.reason_domain)
        by_index = {item.index: item for item in out.items}
        results = []
        for i in range(len(batch)):
            if i not in by_index:
                results.append(TimeResult(None, "no_time"))
                continue
            res = to_span(by_index[i])
            results.append(replace(res, ongoing_downgraded=True) if i in downgraded else res)
        return results

    def _ask_missing(self, out, system: str, body: str, n: int):
        """LLM hay bỏ mục ở cuối lô (docs/eval/17, mục 13): hỏi lại đúng các chunk thiếu, tối đa 2 lần; lỗi thì giữ kết quả đang có."""
        for _ in range(2):
            missing = sorted(set(range(n)) - {it.index for it in out.items})
            if not missing:
                break
            note = (f"\n\nYour answer is missing the items for chunk(s) {', '.join(map(str, missing))}. Return an item ONLY for these "
                    "chunk(s), with the same index numbers; use the other chunks as context. Do not repeat the others.")
            more = invoke_structured(self._llm, self._chain, self._schema, [("system", system), ("human", body + note)],
                                     max_attempts=self._max_attempts, cache=self._cache)
            if more is None:
                break
            out.items.extend(it for it in more.items if it.index in missing)
        return out
