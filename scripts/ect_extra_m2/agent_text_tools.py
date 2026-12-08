"""Công cụ cho agent M2 CHỈ TEXT trên ECT-QA (không vector, không graph, không sự kiện đã trích): đọc thẳng transcript.
Dựng kho text từ `cleaned_content` của transcript (cùng văn bản mà ingest M2 đọc), mỗi transcript một file `<CODE>/<year>-q<N>.txt`, có dòng đầu ghi công ty, kỳ gọi và nguồn.
  t3: `dataset/external/ect_qa/data/old` (384 bài, 2020-Q1..2023-Q4); t4: old + new (480 bài, đến 2024-Q4). Kho dựng ở `local/ect_text/<profile>/` (gitignore).
Công cụ: list_files, grep, read_file (như FileTools của M3 extra: chỉ đọc, giới hạn rõ, đường dẫn sai trả thư mục cha gần nhất).
    from agent_text_tools import TextTools;  tools = TextTools().tools()"""
from __future__ import annotations
import json, re, sys, threading
from pathlib import Path
from typing import Optional
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, Field
from tam.tools.base import AgentTool, ToolError, ToolResult
from ect_cfg import PROFILE

READ_LINES, READ_CHARS, GREP_DEFAULT, GREP_MAX, GREP_LINE = 200, 20000, 30, 100, 300   # 20.000 ký tự ≈ một transcript (trung bình 18.000 ký tự, 3.300 token)
SRC = ROOT / "dataset/external/ect_qa/data"


def build(profile: str = PROFILE) -> Path:
    root = ROOT / "local/ect_text" / profile
    if root.exists() and any(root.iterdir()): return root
    for sub in ("old",) + (("new",) if profile == "t4" else ()):
        for f in sorted((SRC / sub).glob("*.json")):
            d = json.loads(f.read_text()); q = d["quarter"].upper()
            out = root / d["stock_code"].split()[0] / f"{d['year']}-{d['quarter']}.txt"; out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(f"[Earnings call of {d['company_name']} ({d['stock_code']}), sector {d['sector']}, quarter {d['year']}-{q}; source {d['URL']}]\n{d['cleaned_content']}\n", encoding="utf-8")
    return root


class LsArgs(BaseModel):
    path: str = Field(default="", description="Folder or file relative to the root, e.g. 'EOG' or 'EOG/2021-q2.txt'. Empty = root.")


class GrepArgs(BaseModel):
    pattern: str = Field(description="Text or regular expression (case-insensitive).")
    path: str = Field(default="", description="File or folder to search, relative to the root. Restrict it to one company folder (or one file) when you can.")
    max_results: int = Field(default=GREP_DEFAULT, ge=1, le=GREP_MAX, description=f"Maximum matching lines returned (default {GREP_DEFAULT}, at most {GREP_MAX}).")


class ReadArgs(BaseModel):
    path: str = Field(description="File path relative to the root, e.g. 'EOG/2021-q2.txt'.")
    start_line: int = Field(default=1, ge=1, description="First line to read (1-based).")
    end_line: Optional[int] = Field(default=None, description=f"Last line to read; at most {READ_LINES} lines and {READ_CHARS} characters are returned per call.")


class TextTools:
    def __init__(self, profile: str = PROFILE):
        self.root = build(profile).resolve(); self.stats: dict = {}; self.lock = threading.Lock()

    def _count(self, k):
        with self.lock: self.stats[k] = self.stats.get(k, 0) + 1

    def _p(self, rel: str) -> Path:
        p = (self.root / rel.strip().strip("/")).resolve()
        if self.root != p and self.root not in p.parents: raise ToolError("path outside the corpus")
        if not p.exists():
            q = p
            while not q.exists() and q != self.root: q = q.parent
            raise ToolError(f"no such path '{rel}'. The closest existing folder is '{q.relative_to(self.root) or '.'}', which contains: {', '.join(sorted(x.name for x in q.iterdir())[:40])}. Copy names exactly from listings; do not guess them.")
        return p

    def list_files(self, path=""):
        self._count("list_files"); p = self._p(path)
        if p.is_file(): return ToolResult(f"{path} (file, {sum(1 for _ in p.open(encoding='utf-8'))} lines)")
        return ToolResult("\n".join(f"{x.name}/" if x.is_dir() else x.name for x in sorted(p.iterdir(), key=lambda x: x.name)) or "(empty)")

    def grep(self, pattern, path="", max_results=GREP_DEFAULT):
        self._count("grep"); p = self._p(path)
        try: rx = re.compile(pattern, re.I)
        except re.error as e: raise ToolError(f"invalid regular expression: {e}")
        files = [p] if p.is_file() else sorted(p.rglob("*.txt")); out, n = [], 0
        for f in files:
            for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if rx.search(ln):
                    n += 1
                    if len(out) < max_results: out.append(f"{f.relative_to(self.root)}:{i}: {ln[:GREP_LINE]}{'…' if len(ln) > GREP_LINE else ''}")
        if not n: return ToolResult("No matches. Try different words (synonyms, singular/plural) or a wider path.")
        return ToolResult("\n".join(out) + f"\n[{n} matching lines in total" + (f"; showing the first {max_results}" if n > max_results else "") + "]", truncated=n > max_results)

    def read_file(self, path, start_line=1, end_line=None):
        self._count("read_file"); p = self._p(path)
        if not p.is_file(): raise ToolError(f"'{path}' is a folder; use list_files")
        lines = p.read_text(encoding="utf-8").splitlines(); n = len(lines); end = min(end_line or n, n, start_line + READ_LINES - 1); out, size, cut = [], 0, False
        for i in range(start_line, end + 1):
            ln = f"{i}: {lines[i - 1]}"
            if size + len(ln) > READ_CHARS and out: cut = True; end = i - 1; break
            out.append(ln); size += len(ln) + 1
        tail = f"\n[lines {start_line}–{end} of {n}" + (f"; cut at {READ_CHARS} characters" if cut else "") + (f"; continue with start_line={end + 1}]" if end < n else "; end of file]")
        return ToolResult("\n".join(out) + tail, truncated=cut or end < n)

    def layout(self) -> str:
        rows = []
        for c in sorted(x for x in self.root.iterdir() if x.is_dir()):
            qs = sorted(f.stem for f in c.glob("*.txt")); rows.append(f"  {c.name}/: {qs[0]} … {qs[-1]} ({len(qs)} calls)")
        return "Folders (one per company code; one file per quarterly earnings call named <year>-q<N>.txt, N = 1 to 4):\n" + "\n".join(rows)

    def tools(self):
        return [AgentTool("list_files", "List a folder (or describe a file) of the transcript store. " + self.layout() + "\nThe quarter in a file name is the quarter of the CALL (when the remarks were given); a fact in it may describe another period (a year-to-date or full-year figure, a prior-year comparison, a guidance for a later quarter).", LsArgs, self.list_files),
                AgentTool("grep", f"Search a text or regex (case-insensitive) in the transcripts under a path. Returns 'file:line: text' (default {GREP_DEFAULT} lines, at most {GREP_MAX}, each cut at {GREP_LINE} characters) and the total number of matching lines. Restrict `path` to one company folder or one file. A match is only a pointer: read the whole passage around it, because the figure and the period it describes can be in neighbouring sentences.", GrepArgs, self.grep),
                AgentTool("read_file", f"Read lines of one transcript with line numbers. At most {READ_LINES} lines and {READ_CHARS} characters per call (about one whole call); the end of the result says where to continue.", ReadArgs, self.read_file)]
