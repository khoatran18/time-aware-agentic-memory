"""Công cụ cho hai agent trên VersionQA-Software (M3 extra). Chỉ đọc.
  Agent A (`M3Tools`): vector + graph của M3 (Qdrant + Neo4j), dùng lại ĐÚNG hàm truy xuất của pipeline (query_run.retrieve) nên số kết quả giống pipeline: K=5 chunk, 20 mục changelog, ≤ 6 section.
      list_documents, list_versions (sổ phiên bản trong bộ nhớ), search_content (vector), get_changes (vector rồi graph), section_history (graph, khớp thuộc tính section_id).
  Agent C (`M3Tools.tools(graph=False)`): chỉ vector, không graph: list_documents, list_versions, search_content (cùng `retrieve()` của pipeline, nhánh Content: Qdrant, không Neo4j).
  Agent B (`FileTools`): file text/markdown thuần trong corpus (không graph, không vector, không sổ phiên bản): list_files, grep, read_file, diff_files.
Giới hạn của B (mặc định chốt trước khi tune): read_file ≤ 200 dòng và ≤ 8.000 ký tự mỗi lần; grep mặc định 30 dòng khớp, tối đa 100, mỗi dòng cắt 300 ký tự; diff_files ≤ 200 dòng."""
from __future__ import annotations
import difflib, re, sys, threading
from pathlib import Path
from typing import Optional
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, Field
from tam.tools.base import AgentTool, ToolError, ToolResult

READ_LINES, READ_CHARS, GREP_DEFAULT, GREP_MAX, GREP_LINE, DIFF_LINES = 200, 8000, 30, 100, 300, 200
CORPUS = ROOT / "dataset/external/versionqa/software/corpus"


class ListDocsArgs(BaseModel):
    category: Optional[str] = Field(default=None, description="Category name exactly as in the catalog (e.g. 'pandas'). Omit to list every category.")


class ListVersionsArgs(BaseModel):
    document: str = Field(description="Document name exactly as in the catalog (e.g. 'golang_strings').")


class SearchArgs(BaseModel):
    document: str = Field(description="Document name exactly as in the catalog (e.g. 'pytorch_rnn'). A name not in the catalog returns nothing.")
    query: str = Field(description="What to look for. The search is semantic and works best on the wording of the question itself: copy the question (or its main sentence) with its key terms instead of a short keyword paraphrase.")
    version: Optional[str] = Field(default=None, description="Version name exactly as in the ledger. When given, only content valid in that version is returned.")


class ChangesArgs(BaseModel):
    document: str = Field(description="Document name exactly as in the catalog.")
    query: str = Field(description="The change you look for. The search is semantic and works best on the wording of the question itself: copy the question (or its main sentence) with its key terms instead of a short keyword paraphrase.")
    version: Optional[str] = Field(default=None, description="Only the changes made in this version (exact name from the ledger). Leave it out when you do not know the version.")


class HistoryArgs(BaseModel):
    document: str = Field(description="Document name exactly as in the catalog.")
    section_id: str = Field(description="Section id exactly as shown in a get_changes result (the text between quotes after 'Section').")


class M3Tools:
    def __init__(self, world, embed_lock: threading.Lock | None = None):
        import query_run as Q
        self.w, self.Q, self.lock = world, Q, embed_lock or threading.Lock(); self.catalog = world.catalog()

    def _vec(self, text):
        with self.lock: return self.w.emb.embed([text])[0]

    def list_documents(self, category=None):
        if category and category not in self.w.cats: raise ToolError(f"unknown category '{category}'. Categories: {', '.join(sorted(self.w.cats))}")
        cats = [category] if category else sorted(self.w.cats)
        return ToolResult("\n".join(f'- {d} [{self.w.docs[d]["doc_type"]}, {len(self.w.docs[d]["versions"])} versions] (category {c})' + (f': {self.w.docs[d]["desc"]}' if self.w.docs[d].get("desc") else "") for c in cats for d in sorted(self.w.cats[c])))

    def list_versions(self, document):
        if document not in self.w.docs: raise ToolError(f"unknown document '{document}'. Use list_documents.")
        v = self.w.docs[document]["versions"]; return ToolResult(f"{document} has {len(v)} versions, in order (oldest first):\n" + "\n".join(v))

    def _retrieve(self, qt, document, query, **vers):
        Q = self.Q; p = Q.Parsed(query_type=qt, document=document, **vers); res = Q.resolve(self.w, p)
        if res["doc_ok"] is False: raise ToolError(f"unknown document '{document}'. Use list_documents to see the exact names.")
        for k in ("version", "version_from", "version_to"):
            if res[k] and res["ver_ok"][k] is False: raise ToolError(f"version '{res[k]}' is not in the ledger of {document}. Use list_versions to see the exact names.")
        ctx, info = Q.retrieve(self.w, p, res, self._vec(query))
        if not ctx: return ToolResult("No results." + (" Try again without the `version` argument (the filter may exclude it) or with different words." if any(vers.values()) else " Try different words."))
        return ToolResult(ctx)

    def search_content(self, document, query, version=None):
        return self._retrieve("content_version_specific" if version else "content_retrieval", document, query, version=version)

    def get_changes(self, document, query, version=None):
        return self._retrieve("change_retrieval_implicit", document, query, version=version)

    def section_history(self, document, section_id):
        if document not in self.w.docs: raise ToolError(f"unknown document '{document}'. Use list_documents.")
        with self.w.neo.session() as ses:
            rows = ses.run("MATCH (n:Section {document: $d, section_id: $s}) RETURN n.version AS v, n.seq AS seq, n.op AS op, n.note AS note ORDER BY n.seq", d=document, s=section_id).data()
        if not rows: raise ToolError(f"no section '{section_id}' in {document}. Copy the section id from a get_changes result.")
        vs = self.w.docs[document]["versions"]; out = [f'Section "{section_id}" of {document}:']
        for n in rows:
            prev = vs[vs.index(n["v"]) - 1] if n["v"] in vs and vs.index(n["v"]) > 0 else ""
            out.append(f"  - [{n['op']}] {prev} → {n['v']}" + (": " + n["note"].strip().replace("\n", "\n    ") if n["note"] else ""))
        return ToolResult("\n".join(out))

    def tools(self, graph=True):
        """graph=False: agent C (chỉ vector): bỏ get_changes (nhánh Change là chỗ duy nhất dùng Neo4j: note + chuỗi) và section_history; giữ list_documents, list_versions, search_content."""
        all_ = [AgentTool("list_documents", "List the documents of a category (name, kind, number of versions, short description). Omit category to list all categories. The `document` and `category` arguments of every tool must be copied exactly from this catalog (a misspelled name returns nothing); version names must be exact strings from list_versions. Catalog of the store (two kinds of document: 'documentation' = versions of one document stored as sections with the history of how each section changed; 'changelog' = release notes, one entry per change):\n\n" + self.catalog, ListDocsArgs, self.list_documents),
                AgentTool("list_versions", "The version ledger of a document: every version name in order, oldest first. Use it to check exact version names, to count versions, to find the latest version or to see whether a version exists.", ListVersionsArgs, self.list_versions),
                AgentTool("search_content", "Semantic search of the content of one document: returns the 5 best matching chunks with their version. With `version`, only content valid in that version. Use for questions about what something is or does.", SearchArgs, self.search_content),
                AgentTool("get_changes", "Semantic search of the changes of one document. For a changelog: the 20 best matching change notes with the version transition. For documentation: up to 6 matching sections, each with its full history (one line per change: [op] from → to: note) and its section id. Optionally restrict to the changes made in one version. Use for 'when was X added/removed/changed' and 'what changed in version V'. When several returned lines describe the same event the question is about (for example several upgrades or fixes made in one version), they all belong to the answer: report every one of them. For a documentation the answer is the version where the change happened (the 'to' version of the matching step). If it returns nothing, retry without the version argument.", ChangesArgs, self.get_changes),
                AgentTool("section_history", "The full change history of one documentation section (all versions in which it was added, modified or removed, with the notes). Takes the section id shown by get_changes.", HistoryArgs, self.section_history)]
        return all_ if graph else [t for t in all_ if t.name in ("list_documents", "list_versions", "search_content")]


class LsArgs(BaseModel):
    path: str = Field(default="", description="Directory or file path relative to the corpus root, e.g. 'docs/golang/strings' or 'changelog'. Empty = root.")


class GrepArgs(BaseModel):
    pattern: str = Field(description="Text or regular expression (case-insensitive).")
    path: str = Field(default="", description="File or directory to search, relative to the corpus root. Restrict it to one document folder when you can.")
    max_results: int = Field(default=GREP_DEFAULT, ge=1, le=GREP_MAX, description=f"Maximum matching lines returned (default {GREP_DEFAULT}, at most {GREP_MAX}).")


class ReadArgs(BaseModel):
    path: str = Field(description="File path relative to the corpus root.")
    start_line: int = Field(default=1, ge=1, description="First line to read (1-based).")
    end_line: Optional[int] = Field(default=None, description=f"Last line to read; at most {READ_LINES} lines are returned per call.")


class DiffArgs(BaseModel):
    path_a: str = Field(description="Older file, relative to the corpus root.")
    path_b: str = Field(description="Newer file, relative to the corpus root.")


class FileTools:
    def __init__(self, root: Path = CORPUS): self.root = root.resolve()

    def _p(self, rel: str) -> Path:
        p = (self.root / rel.strip().strip("/")).resolve()
        if self.root != p and self.root not in p.parents: raise ToolError("path outside the corpus")
        if not p.exists():
            q = p
            while not q.exists() and q != self.root: q = q.parent
            raise ToolError(f"no such path '{rel}'. The closest existing folder is '{q.relative_to(self.root) or '.'}', which contains: {', '.join(sorted(x.name for x in q.iterdir())[:40])}. Copy names exactly from listings; do not guess them.")
        return p

    def list_files(self, path=""):
        p = self._p(path)
        if p.is_file(): return ToolResult(f"{path} (file, {sum(1 for _ in p.open(encoding='utf-8', errors='replace'))} lines)")
        items = sorted(p.iterdir(), key=lambda x: x.name)
        return ToolResult("\n".join(f"{x.name}/" if x.is_dir() else x.name for x in items) or "(empty)")

    def grep(self, pattern, path="", max_results=GREP_DEFAULT):
        p = self._p(path)
        try: rx = re.compile(pattern, re.I)
        except re.error as e: raise ToolError(f"bad regex: {e}")
        files = [p] if p.is_file() else sorted(x for x in p.rglob("*.md"))
        out, total = [], 0
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if rx.search(line):
                    total += 1
                    if len(out) < max_results: out.append(f"{f.relative_to(self.root)}:{n}: {line.strip()[:GREP_LINE]}")
        if not out: return ToolResult("No matches.")
        return ToolResult("\n".join(out) + f"\n[{len(out)} of {total} matching lines shown in {len(files)} files]", truncated=total > len(out))

    def read_file(self, path, start_line=1, end_line=None):
        p = self._p(path)
        if not p.is_file(): raise ToolError(f"'{path}' is a directory. Use list_files.")
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines(); n = len(lines)
        if start_line > n: raise ToolError(f"file has only {n} lines")
        end = min(end_line or start_line + READ_LINES - 1, start_line + READ_LINES - 1, n); out, used, cut = [], 0, False
        for i in range(start_line, end + 1):
            s = f"{i}: {lines[i - 1]}"
            if used + len(s) > READ_CHARS: cut = True; end = i - 1; break
            out.append(s); used += len(s) + 1
        tail = f"\n[lines {start_line}–{end} of {n}" + (f"; cut at {READ_CHARS} characters" if cut else "") + (f"; continue with start_line={end + 1}]" if end < n else "; end of file]")
        return ToolResult("\n".join(out) + tail, truncated=cut or end < n)

    def diff_files(self, path_a, path_b):
        a, b = self._p(path_a), self._p(path_b)
        if not (a.is_file() and b.is_file()): raise ToolError("both paths must be files")
        d = list(difflib.unified_diff(a.read_text(encoding="utf-8", errors="replace").splitlines(), b.read_text(encoding="utf-8", errors="replace").splitlines(), path_a, path_b, n=1, lineterm=""))
        if not d: return ToolResult("The files are identical.")
        return ToolResult("\n".join(d[:DIFF_LINES]) + (f"\n[diff cut at {DIFF_LINES} of {len(d)} lines]" if len(d) > DIFF_LINES else ""), truncated=len(d) > DIFF_LINES)

    def layout(self) -> str:
        docs = [f"  docs/{c.name}/: {' '.join(sorted(d.name for d in c.iterdir()))}" for c in sorted((self.root / "docs").iterdir())]
        chg = f"  changelog/: {' '.join(sorted(d.name for d in (self.root / 'changelog').iterdir()))}"
        return "Folders (two levels):\n" + "\n".join(docs + [chg])

    def tools(self):
        return [AgentTool("list_files", "List a directory (or describe a file) of the corpus. " + self.layout() + "\nInside each document or product folder there is one file per version, for example docs/pandas/dataframe/dataframe_15.md, changelog/pandas_whatsnew/whatsnew_0.13.0.md, changelog/java_jdk_releases/java_jdk_17010.md. File names are not uniform across folders and the version may be written without dots (go1220, 120rc1, 17010): list the folder to see the real file names and never build a file name yourself. The listing is alphabetical, not chronological, and there is no version index: infer the order of versions from the names (a release candidate comes before its final release); the number of version files of a folder is the number of versions. In your answer write versions in their usual dotted form (for example 25.0.2 for a file named java_jdk_2502.md). Copy folder names exactly; a name that does not exist returns an error.", LsArgs, self.list_files),
                AgentTool("grep", f"Search a text or regex (case-insensitive) in the markdown files under a path. Returns 'file:line: text' (default {GREP_DEFAULT} lines, at most {GREP_MAX}) and the total number of matching lines. Searching a whole document folder shows every version file that contains the text, which is the quick way to find the first version in which something appears.", GrepArgs, self.grep),
                AgentTool("read_file", f"Read lines of one file with line numbers. At most {READ_LINES} lines and {READ_CHARS} characters per call; the end of the result says where to continue. A match found by grep is only a pointer: read the whole passage around it (the full description of the parameter or section, not a few lines) because conditions, exceptions and reasons are stated nearby. Leave end_line empty to read a full block.", ReadArgs, self.read_file),
                AgentTool("diff_files", f"Unified diff between two files (for example two versions of one document), at most {DIFF_LINES} lines. To find when something appeared, compare the earliest file that has it with the version just before it.", DiffArgs, self.diff_files)]
