"""Dựng profile mới (công ty do LLM trích, so khớp metadata) cho các thư mục kết quả cũ, và liệt kê câu có profile công ty SAI (chỉ những câu này phải chạy lại).
Sai = (a) câu có evidence mà tập công ty khớp metadata khác tập công ty trong evidence; (b) câu có evidence, tập khớp đúng nhưng LLM trích thêm tên không khớp metadata (tên không phải công ty: Pizza Hut, Gibraltar...).
Câu không evidence có tên chưa khớp: không biết đúng sai nên KHÔNG đưa vào tập chạy lại; ghi riêng (cm_unans_unresolved_<bảng>.json) để người dùng quyết định.
Không gọi API. Đọc local/ect_run/{t3_old,t4_new}/companies.json (company_extract.py).
    python scripts/ect_extra_m2/make_profiles_cm.py                # lượt 1: chỉ câu có evidence sai
    python scripts/ect_extra_m2/make_profiles_cm.py --stage2       # lượt 2 (người dùng chốt 2026-12-05): thêm câu không evidence có tên chưa khớp; ghi cm_stage2_<bảng>.json = riêng nhóm này"""
import argparse, glob, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; RUN = ROOT / "local/ect_run"
ap = argparse.ArgumentParser(); ap.add_argument("--stage2", action="store_true"); A = ap.parse_args()
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "'").replace("'s", ""))).strip()
code2name = {}
for p in glob.glob(str(ROOT / "dataset/external/ect_qa/data/*/*.json")):
    j = json.loads(Path(p).read_text()); code2name[j["stock_code"].split()[0]] = j["company_name"]
name2code = {norm(n): c for c, n in code2name.items()}
Q = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text()) + json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_new.json").read_text())
NEW = {}
for tag in ("t3_old", "t4_new"): NEW.update({int(k): v for k, v in json.loads((RUN / tag / "companies.json").read_text()).items()})
TABLES = {"t3": (range(0, 656), {"cm_t3": "t3_old", "cm_t3_nograph_k5": "t3_nograph_k5", "cm_t3_nograph_k20": "t3_nograph_k20"}),
          "t4": (range(0, 1005), {"cm_t4": "t4_all", "cm_t4_nograph_k5": "t4_nograph_k5", "cm_t4_nograph_k20": "t4_nograph_k20"})}
for tb, (rng, dirs) in TABLES.items():
    changed, unans_unres = [], []
    for i in rng:
        v = NEW[i]; gold = {norm(code2name[e["stock_code"].split()[0]]) for e in Q[i]["evidence_list"]}; m = {norm(x) for x in v["matched"]}
        if gold:
            if m != gold or v["unresolved"]: changed.append(i)
        elif v["unresolved"]: unans_unres.append(i)
    if A.stage2: (RUN / f"cm_stage2_{tb}.json").write_text(json.dumps(unans_unres)); use = set(changed) | set(unans_unres)       # lượt 2: profile gồm cả hai nhóm, idx chạy chỉ nhóm không evidence
    else: (RUN / f"cm_changed_{tb}.json").write_text(json.dumps(changed)); (RUN / f"cm_unans_unresolved_{tb}.json").write_text(json.dumps(unans_unres)); use = set(changed)
    print(f"{tb}: câu {len(rng)} | profile công ty sai (chạy lại) {len(changed)} | không evidence có tên chưa khớp (chưa chạy lại) {len(unans_unres)}")
    for new_tag, old_tag in dirs.items():
        rows = [json.loads(l) for l in (RUN / old_tag / "profiles.jsonl").read_text().splitlines()]; out = []
        for r in rows:
            r = dict(r); i = r["idx"]
            if i in use:
                v = NEW[i]; names = v["matched"]
                old_names = [code2name[c] for c in r["companies"]]
                if {norm(n) for n in names} == {norm(n) for n in old_names}: names = old_names                # cùng tập: giữ thứ tự cũ
                r.update(companies=[name2code[norm(n)] for n in names], company_names=names, unresolved=v["unresolved"])
            out.append(r)
        d = RUN / new_tag; d.mkdir(exist_ok=True); (d / "profiles.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")
