"""Đọc lineage, doc_type, version của từng file VersionQA-Software bằng mã (không LLM).

lineage  : docs/<vendor>/<topic>/<file>  -> "<vendor>/<topic>"
           changelog/<stack>_releases/   -> "<stack>"  (giữ hậu tố _whatsnew)
doc_type : thư mục gốc (docs hoặc changelog)
version  : dòng "Version:" trong thân file; thiếu thì lấy hậu tố tên file (docker, pandas_whatsnew);
           rồi chuẩn hóa (bỏ v/go, giữ N.x, tên mã ROS)
order    : khóa sắp xếp (tuple) để dựng chuỗi phiên bản của lineage

Dùng: python scripts/versionqa_extra_m3/corpus_meta.py [--corpus DIR] [--out FILE]
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROS = {"humble": 0, "iron": 1, "jazzy": 2, "kilted": 3}
HEADER_LINES = 12


def lineage_of(rel: Path) -> tuple[str, str]:
    parts = rel.parts
    if parts[0] == "docs":
        return f"{parts[1]}/{parts[2]}", "documentation"
    stack = parts[1]
    return (stack[: -len("_releases")] if stack.endswith("_releases") else stack), "changelog"


def raw_version(path: Path) -> str | None:
    with path.open(errors="ignore") as f:
        for _ in range(HEADER_LINES):
            line = f.readline()
            if line.startswith("Version:"):
                return line.split(":", 1)[1].strip()
    return None


def version_from_name(path: Path) -> str | None:
    m = re.search(r"_([^_]+)$", path.stem)
    return m.group(1) if m else None


def normalize(v: str) -> str:
    v = v.strip()
    if v.lower() in ROS:
        return v.lower()
    v = re.sub(r"^go", "", v)
    v = re.sub(r"^v", "", v)
    return v


def order_key(v: str) -> tuple:
    """Tuple so sánh được; bản rc đứng trước bản phát hành; N.x tính như N.0."""
    if v in ROS:
        return (0, ROS[v])
    m = re.match(r"^(\d+(?:\.\d+)*)(?:\.x)?(?:rc(\d+))?$", v)
    if not m:
        return (9, v)  # không hiểu: đưa ra cuối, báo trong kiểm tra
    nums = tuple(int(x) for x in m.group(1).split("."))
    nums = (nums + (0, 0, 0))[:3]
    rc = int(m.group(2)) if m.group(2) is not None else None
    return (1,) + nums + ((0, rc) if rc is not None else (1, 0))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="dataset/external/versionqa/software/corpus")
    ap.add_argument("--out", default="local/versionqa/meta.jsonl")
    a = ap.parse_args()
    root = Path(a.corpus)
    rows = []
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        lin, dt = lineage_of(rel)
        rv = raw_version(p)
        src = "header"
        if rv is None:
            rv, src = version_from_name(p), "filename"
        v = normalize(rv) if rv else None
        rows.append({"file": str(rel), "lineage": lin, "doc_type": dt, "version_raw": rv, "version_src": src,
                     "version": v, "order": list(order_key(v)) if v else None})
    by = defaultdict(list)
    for r in rows:
        by[r["lineage"]].append(r)
    for lin, rs in by.items():
        rs.sort(key=lambda r: tuple(map(str, r["order"])) if r["order"] else ("z",))
        rs.sort(key=lambda r: order_key(r["version"]) if r["version"] else (99,))
        for i, r in enumerate(rs):
            r["seq"] = i
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as f:
        for lin in sorted(by):
            for r in by[lin]:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    # kiểm tra
    miss = [r["file"] for r in rows if r["version"] is None]
    bad = [r["file"] for r in rows if r["version"] and order_key(r["version"])[0] == 9]
    dup = [(lin, [r["version"] for r in rs]) for lin, rs in by.items()
           if len({r["version"] for r in rs}) != len(rs)]
    print(f"{len(rows)} file, {len(by)} lineage")
    print(f"không có dòng Version: {len(miss)}", miss[:5])
    print(f"version không hiểu: {len(bad)}", bad[:5])
    print(f"lineage trùng version: {len(dup)}", dup[:3])


if __name__ == "__main__":
    main()
