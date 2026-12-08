"""Gom kết quả trích metadata theo (category, document) thành sổ Category -> Document -> phiên bản (không LLM).
Đầu vào: local/versionqa/extract_metadata.jsonl (từ extract_metadata.py). Đầu ra: local/versionqa/registry.json:
  { "<category>": { "<document>": {"doc_type": ..., "versions": [{"version", "seq", "file"}, ...]} } }   versions sắp theo sort_key của VersionRAG
Kiểm: file lỗi/unknown, một document có nhiều doc_type hoặc nhiều category, version trùng trong một document, sort_key trùng.
    python scripts/versionqa_extra_m3/build_registry.py"""
import argparse, json
from collections import defaultdict
from pathlib import Path

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--inp", default="local/versionqa/extract_metadata.jsonl"); ap.add_argument("--out", default="local/versionqa/registry.json"); a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.inp)]; ok = [r for r in rows if "final" in r]
    g = defaultdict(list); cats_of = defaultdict(set); types_of = defaultdict(set)
    for r in ok:
        f = r["final"]; doc = f.get("document", f.get("title")); g[(f["category"], doc)].append(r); cats_of[doc].add(f["category"]); types_of[(f["category"], doc)].add(f["doc_type"])
    reg = defaultdict(dict); dup = coll = 0
    for (cat, doc), rs in sorted(g.items()):
        rs.sort(key=lambda r: r["final"]["sort_key"]); vs = [r["final"]["version"] for r in rs]
        dup += len(set(vs)) != len(vs); coll += len({r["final"]["sort_key"] for r in rs}) != len(rs)
        reg[cat][doc] = dict(doc_type=sorted(types_of[(cat, doc)])[0], versions=[dict(version=r["final"]["version"], seq=i, file=r["file"]) for i, r in enumerate(rs)])
    Path(a.out).write_text(json.dumps(reg, indent=1, ensure_ascii=False))
    print(f"file {len(rows)} (lỗi {len(rows) - len(ok)}) | category {len(reg)} | document {len(g)} | phiên bản {len(ok)}")
    print(f"category = unknown: {sum(1 for r in ok if r['final']['category'] == 'unknown')} | document có >1 category: {sum(len(c) > 1 for c in cats_of.values())}"
          f" | document có >1 doc_type: {sum(len(t) > 1 for t in types_of.values())} | version trùng: {dup} | sort_key trùng: {coll}")
