"""Đo recall ingest M3 bằng đáp án của bộ câu hỏi (không gọi LLM).
Với mỗi câu, lấy token đặc trưng của ĐÁP ÁN (CVE, #số, tên có dấu chấm/gạch dưới, `mã`). Tìm các file thô chứa ≥ 60% token (và ≥ 2 token): đó là file nguồn khả dĩ.
Câu 'trúng' nếu ít nhất một file nguồn có node chứa đủ các token đã thấy trong file thô. Câu 'sót' = file thô có mà node không có (mất lúc ingest).
Chỉ tính câu có ≥ 2 token đặc trưng và tìm được file nguồn: không phải toàn bộ câu hỏi."""
import csv, json, re, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import sections as S, trial_ingest as T
ROOT = Path(__file__).resolve().parents[2]
TOK = re.compile(r"CVE-\d{4}-\d+|#\d{3,}|[A-Za-z_]\w*(?:\.[A-Za-z_]\w+)+(?:\(\))?|\b[A-Za-z]+_[A-Za-z_0-9]+\b|`[^`]+`")


def run(qtype: str, nodes_path: str, doc_type: str, out: list):
    R = [r for r in csv.DictReader(open(ROOT / "dataset/external/versionqa/software/evaluation/evaluation_set.csv")) if r["Type"] == qtype]
    reg = json.load(open(ROOT / "local/versionqa/registry.json")); files = {}
    for c, ds in reg.items():
        for d, v in ds.items():
            if v["doc_type"] == doc_type:
                for x in v["versions"]: files[(d, x["version"])] = (T.CORPUS / x["file"]).read_text(errors="ignore")
    by = collections.defaultdict(list)
    for l in open(ROOT / nodes_path):
        n = json.loads(l); by[(n["document"], n["version"])].append(n["text"])
    joined = {k: " ".join(v) for k, v in by.items()}; res = collections.Counter(); miss = []
    for r in R:
        toks = {t.strip("`") for t in TOK.findall(r["Answer"])}
        if len(toks) < 2: res["bỏ (ít hơn 2 token đặc trưng)"] += 1; continue
        cand = [(k, [t for t in toks if t in txt]) for k, txt in files.items()]; cand = [(k, h) for k, h in cand if len(h) >= max(2, int(.6 * len(toks)))]
        if not cand: res["bỏ (không thấy file nguồn)"] += 1; continue
        ok = any(all(t in joined.get(k, "") for t in h) for k, h in cand)
        res["trúng" if ok else "SÓT"] += 1
        if not ok: miss.append((r["Question"][:100], [(k, [t for t in h if t not in joined.get(k, "")][:3]) for k, h in cand[:2]]))
    n = res["trúng"] + res["SÓT"]; out.append(f"{qtype}: {len(R)} câu | {dict(res)} | recall trên {n} câu đo được: {res['trúng'] / n:.3f}" if n else f"{qtype}: không có câu đo được")
    return miss


if __name__ == "__main__":
    out = []; m = run("Change Retrieval (e)", "local/versionqa/changelog_ingest/nodes.jsonl", "changelog", out)
    m2 = run("Change Retrieval (i)", "local/versionqa/docs_ingest/nodes.jsonl", "documentation", out)
    print("\n".join(out))
    for q, c in (m + m2)[:15]: print("  SÓT:", q, c)
