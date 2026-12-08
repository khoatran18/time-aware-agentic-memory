"""Kiểm một lần chạy ingest docs (không gọi LLM): so với bản tham chiếu (cùng tập tài liệu), recall note, chuỗi, link, node thiếu.
python scripts/versionqa_extra_m3/check_docs_run.py --new local/versionqa/docs_ingest_v6_sample20 --ref local/versionqa/docs_ingest_v5_sample20 --base local/versionqa/docs_ingest --output output/<ts>"""
import argparse, csv, difflib, json, re, statistics, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import measure_recall as M, sections as S, trial_ingest as T
L = lambda p: [json.loads(l) for l in open(ROOT / p / "nodes.jsonl")]


def diff_lines(a, b): return [l for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("---", "+++")]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--new", required=True); ap.add_argument("--ref"); ap.add_argument("--base", default="local/versionqa/docs_ingest"); ap.add_argument("--output"); a = ap.parse_args()
    new = L(a.new); docs = {n["document"] for n in new}; B = {n["node_id"]: n for n in new}
    sets = {"v4(base)": [n for n in L(a.base) if n["document"] in docs]}
    if a.ref: sets["ref"] = L(a.ref)
    sets["mới"] = new
    print("== 1. đếm node / op / luật mã")
    for nm, N in sets.items():
        c = collections.Counter(n["op"] for n in N); ln = [len(n["note"] or "") for n in N if n["op"] != "add" or n["note"]]
        print(f"{nm:9} {len(N)} node {dict(c)} | auto link {sum((n['note'] or '').startswith('(auto) link') for n in N)}, auto text {sum((n['note'] or '').startswith('(auto) text') for n in N)}, auto removed {sum((n['note'] or '').startswith('(auto) section removed') for n in N)} | note trung vị {statistics.median(ln):.0f} ký tự, max {max(ln)}")
    print("== 2. chuỗi và tính toàn vẹn (node mới)")
    last = {}
    for n in new: last[n["document"]] = max(last.get(n["document"], -1), n["seq"])
    eff = [n for n in new if n["seq_end"] is None and n["op"] != "remove"]
    bad_prev = [n["node_id"] for n in new if n.get("prev") and n["prev"] not in B]
    sec_dup = collections.Counter((n["document"], n["section_id"]) for n in eff); dup = [k for k, v in sec_dup.items() if v > 1]
    print(f"node hiệu lực {len(eff)} | prev trỏ vào node không tồn tại: {len(bad_prev)} | section hiệu lực trùng id: {len(dup)}")
    ex = 0
    for d in docs:
        vs = sorted({n["seq"] for n in new if n["document"] == d}); ex += 0
    # so tập section hiệu lực với section thật của file phiên bản cuối
    reg = json.load(open(ROOT / "local/versionqa/registry.json")); miss = extra = 0
    for c, ds in reg.items():
        for d, v in ds.items():
            if d in docs and v["doc_type"] == "documentation":
                x = max(v["versions"], key=lambda x: S_ord(x, v)); ids = {u["id"] for u in S.units((T.CORPUS / x["file"]).read_text(errors="ignore"))}
                mine = {n["section_id"] for n in eff if n["document"] == d}; alias = {al for n in eff if n["document"] == d for al in n.get("aliases", [])}
                miss += len(ids - mine - alias); extra += len(mine - ids)
    print(f"section của file phiên bản cuối thiếu trong graph: {miss} | thừa: {extra}")
    print("== 3. so với ref: op khác nhau trên cùng (document, section, version)")
    if a.ref:
        R = {(n["document"], n["section_id"], n["version"]): n for n in sets["ref"]}; N2 = {(n["document"], n["section_id"], n["version"]): n for n in new}
        both = set(R) & set(N2); dis = collections.Counter((R[k]["op"], N2[k]["op"]) for k in both if R[k]["op"] != N2[k]["op"])
        print(f"chung {len(both)} | chỉ ref {len(set(R) - set(N2))} | chỉ mới {len(set(N2) - set(R))} | op khác {sum(dis.values())}: {dict(dis)}")
        for k in [k for k in both if R[k]["op"] != N2[k]["op"]][:4]: print("  ", k, R[k]["op"], "->", N2[k]["op"], "|", (N2[k]["note"] or "")[:120].replace("\n", " / "))
    print("== 4. phủ token đặc trưng của dòng + trong diff (modify)")
    for nm, N in sets.items():
        BB = {n["node_id"]: n for n in N}; tt = th = 0
        for n in N:
            if n["op"] != "modify" or n.get("prev") not in BB: continue
            add = "\n".join(l[1:] for l in diff_lines(BB[n["prev"]]["text"], n["text"]) if l[0] == "+"); t = {x.strip("`") for x in M.TOK.findall(add)}; tt += len(t); th += sum(x in (n["note"] or "") for x in t)
        print(f"{nm:9} {th}/{tt} = {th / max(tt, 1):.2f}")
    print("== 5. recall câu (i) (token đặc trưng của đáp án trong note / trong text)")
    files = {}
    for c, ds in reg.items():
        for d, v in ds.items():
            if v["doc_type"] == "documentation" and d in docs:
                for x in v["versions"]: files[(d, x["version"])] = (T.CORPUS / x["file"]).read_text(errors="ignore")
    Q = [r for r in csv.DictReader(open(ROOT / "dataset/external/versionqa/software/evaluation/evaluation_set.csv")) if r["Type"] == "Change Retrieval (i)"]
    def agg(N, f):
        by = collections.defaultdict(str)
        for n in N: by[(n["document"], n["version"])] += " " + f(n)
        return by
    A = {nm: agg(N, lambda n: n["note"] or "") for nm, N in sets.items()}; A["text (mới)"] = agg(new, lambda n: n["text"])
    qs = []
    for r in Q:
        toks = {t.strip("`") for t in M.TOK.findall(r["Answer"])}
        if len(toks) < 2: continue
        cand = [(k, [t for t in toks if t in tx]) for k, tx in files.items()]; cand = [(k, h) for k, h in cand if len(h) >= max(2, int(.6 * len(toks)))]
        if cand: qs.append((r, cand))
    print("câu (i) đo được:", len(qs))
    for nm, by in A.items(): print(f"{nm:11} {sum(any(all(t in by.get(k, '') for t in h) for k, h in c) for _, c in qs)}/{len(qs)}")
    for r, c in qs:
        if not any(all(t in A['mới'].get(k, '') for t in h) for k, h in c): print("  thiếu:", r["Question"][:80], [(k, [t for t in h if t not in A['mới'].get(k, '')][:3]) for k, h in c][:2])
    print("== 6. link: node có địa chỉ liên kết đổi (link_targets) mà note không nhắc / op không phải modify")
    bad = 0; n_link = 0
    for n in new:
        if n["op"] == "modify" and n.get("prev") in B:
            if S.link_targets(B[n["prev"]]["text"]) != S.link_targets(n["text"]):
                n_link += 1
                if not re.search(r"(?i)link|http|\]\(|/blob/|#", n["note"] or ""): bad += 1
    print(f"modify có địa chỉ liên kết đổi: {n_link}, note không nhắc đến link: {bad}")
    print("== 7. note rỗng / lạ")
    print("modify rỗng:", sum(n["op"] == "modify" and not (n["note"] or "").strip() for n in new), "| remove rỗng:", sum(n["op"] == "remove" and not (n["note"] or "").strip() for n in new),
          "| add (sau bản đầu) rỗng:", sum(n["op"] == "add" and n["seq"] != min(m["seq"] for m in new if m["document"] == n["document"]) and not (n["note"] or "").strip() for n in new),
          "| note có 'placeholder':", sum("placeholder" in (n["note"] or "").lower() for n in new))
    print("remove có note không phải boilerplate/auto:", [(n["document"], n["version"], n["heading"][-30:], (n["note"] or "")[:60]) for n in new if n["op"] == "remove"][:6])
    if a.output:
        p = ROOT / a.output / "llm_calls.jsonl"; print("== 8. LLM:", p)


def S_ord(x, v): return x.get("seq", v["versions"].index(x))


if __name__ == "__main__": main()
