"""Đo truy xuất: recall của sự kiện vàng (bằng chứng vàng ghép với event_id, độ trùng token >= 0,6 theo câu ngắn hơn) trong tập trước và sau mở rộng graph, số sự kiện và token cuối.
Hồ sơ lấy từ file profiler (mặc định local/profiler/last_run.json, các câu trong đó). Một cấu hình mỗi lần chạy.
    python scripts/ect_extra_m2/retrieve_eval.py [--profiles local/profiler/last_run.json] [--no-bonus] [--no-union] [--no-expand] [--k 100] [--budget 12000]"""
import argparse, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from tam.config.loader import load_config
from tam.config.logging import setup_logging
from company_match import build_aliases, load_companies, match
from retrieve import Retriever

ap = argparse.ArgumentParser(); ap.add_argument("--profiles", default="local/profiler/last_run.json"); ap.add_argument("--k", type=int, default=100); ap.add_argument("--budget", type=int, default=12000)
ap.add_argument("--no-bonus", action="store_true"); ap.add_argument("--no-union", action="store_true"); ap.add_argument("--no-expand", action="store_true"); ap.add_argument("--expand-track", action="store_true"); ap.add_argument("--quota", type=int, default=2); ap.add_argument("--seeds", type=int, default=20)
a = ap.parse_args()
cfg = load_config(); setup_logging(cfg)
qs = json.loads((ROOT / "dataset/external/ect_qa/questions/local_questions_old.json").read_text()); prof = json.loads((ROOT / a.profiles).read_text()); ev = json.loads((ROOT / "local/ect_ingest/t3_old/events_pf.json").read_text())
comp = load_companies(); al = build_aliases(comp); tok = lambda s: set(re.findall(r"[a-z0-9$.%]+", s.lower()))
R = Retriever(cfg, k=a.k, bonus=0 if a.no_bonus else 0.03, union=not a.no_union, expand=not a.no_expand, expand_by="track" if a.expand_track else "metric", quota=a.quota, seeds=a.seeds, budget_tokens=a.budget)
def gold_ids(q):
    out = []
    for e in q["evidence_list"]:
        g = tok(e["evidence"]); name = e["ect_filename"][:-5]; b = (0, None)
        for i, x in enumerate(ev[name]["events"]):
            t = tok(x["evidence"]); s = len(g & t) / max(1, min(len(g), len(t)))
            if s > b[0]: b = (s, f"{name}#{i}")
        if b[0] >= 0.6: out.append(b[1])
    return out
stats = []
n = rp = ra = rf = tot = rall = 0; sizes = []; toks = []; flagc = {}
for k, p in prof.items():
    q = qs[int(k)]; names = [comp[c] for c in match(q["question"], al)]
    out = R.retrieve(q["question"], p["period_start"], p["period_end"], p["tracks"], names)
    for f in out["flags"]: flagc[f] = flagc.get(f, 0) + 1
    stats.append((out["n_pool"], out["n_graph"], len(out["event_ids_all"]), out["tokens_all"], len(out["events"]), len(names)))
    sizes.append(len(out["events"])); toks.append(out["tokens"])
    g = gold_ids(q)
    if not g: continue
    fin = {e["event_id"] for e in out["events"]}; tot += len(g); rp += sum(i in out["event_ids_pool"] for i in g); ra += sum(i in out["event_ids_graph"] for i in g); rall += sum(i in out["event_ids_all"] for i in g); rf += sum(i in fin for i in g); n += 1
    miss = [i for i in g if i not in fin]
    if miss: print("THIẾU", k, miss[:4], "|", q["question"][:90])
print(f"câu có sự kiện vàng {n}, sự kiện vàng {tot}: recall trong pool {rp / tot:.3f} | sau graph {ra / tot:.3f} | cộng ứng viên điền thêm {rall / tot:.3f} | trong danh sách cuối (sau ngân sách) {rf / tot:.3f}")
print(f"số sự kiện cuối trung bình {sum(sizes) / len(sizes):.1f} (min {min(sizes)}, max {max(sizes)}), token trung bình {sum(toks) / len(toks):.0f} | cờ {flagc}")
import statistics as st
col = lambda i: [x[i] for x in stats]
print(f"pool (top K mỗi công ty): TB {st.mean(col(0)):.0f}, min {min(col(0))}, max {max(col(0))} | sau graph: TB {st.mean(col(1)):.0f}, min {min(col(1))}, max {max(col(1))} | tổng ứng viên (cả điền thêm): TB {st.mean(col(2)):.0f}, max {max(col(2))}")
over = [x for x in stats if x[3] > a.budget]
print(f"token nếu lấy hết ứng viên: TB {st.mean(col(3)):.0f}, max {max(col(3))}; số câu vượt {a.budget}: {len(over)}/{len(stats)} (câu vượt phải cắt: giữ {st.mean([x[4] for x in over]) if over else 0:.0f} sự kiện trung bình)")
