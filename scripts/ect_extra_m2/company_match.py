"""Khớp tên công ty trong câu hỏi bằng mã (không LLM). Bí danh = tên đầy đủ, tên bỏ hậu tố pháp lý, từ đầu đặc trưng (>=5 ký tự, duy nhất). Khớp nguyên từ, ưu tiên bí danh dài nhất.
    python scripts/ect_extra_m2/company_match.py   (đo trên 656 câu Bảng III)"""
from __future__ import annotations
import glob, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
GENERIC = {"enterprise", "western", "realty", "marathon", "occidental", "cincinnati", "simon"} - {"marathon", "occidental", "cincinnati", "simon"}   # từ đầu là từ thường trong câu hỏi (enterprise SSD, western...)
SUFFIX = {"inc", "incorporated", "corp", "corporation", "co", "company", "ltd", "plc", "group", "holdings", "lp", "l", "p", "u", "s", "a", "the"}


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("'s", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def load_companies(split: str = "old") -> dict[str, str]:
    c = {}
    for p in glob.glob(str(ROOT / f"dataset/external/ect_qa/data/{split}/*.json")):
        j = json.loads(Path(p).read_text()); c[j["stock_code"].split()[0]] = j["company_name"]
    return c


def build_aliases(companies: dict[str, str]) -> dict[str, str]:
    """alias (đã chuẩn hoá) -> mã công ty."""
    full, core, lead = {}, {}, {}
    for code, name in companies.items():
        n = norm(name); full[n] = code
        toks = [t for t in n.split() if t not in SUFFIX] or n.split()
        core[" ".join(toks)] = code
    firsts = {}
    for code, name in companies.items():
        toks = [t for t in norm(name).split() if t not in SUFFIX]
        firsts.setdefault(toks[0], set()).add(code)
    for w, cs in firsts.items():
        if len(w) >= 5 and len(cs) == 1 and w not in GENERIC: lead[w] = next(iter(cs))
    return {**lead, **core, **full}


def match(question: str, aliases: dict[str, str]) -> list[str]:
    q = f" {norm(question)} "; spans, found = [], []
    for al in sorted(aliases, key=len, reverse=True):
        for m in re.finditer(rf"(?<![a-z0-9]){re.escape(al)}(?![a-z0-9])", q):
            if any(m.start() < e and s < m.end() for s, e in spans): continue
            spans.append((m.start(), m.end()))
            if aliases[al] not in found: found.append(aliases[al])
    return found


if __name__ == "__main__":
    comp = load_companies(); al = build_aliases(comp)
    qs = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text())
    ok = bad = 0; unans_hit = unans_empty = 0
    for q in qs:
        got = set(match(q["question"], al))
        gold = {e["stock_code"].split()[0] for e in q["evidence_list"]}
        if gold:
            if got == gold: ok += 1
            else: bad += 1; print("SAI", sorted(got), "gold", sorted(gold), "|", q["question"][:140])
        elif got: unans_hit += 1
        else: unans_empty += 1
    print(f"có evidence: đúng {ok}, sai {bad} / {ok + bad} | không evidence: có khớp công ty {unans_hit}, không khớp {unans_empty}")
