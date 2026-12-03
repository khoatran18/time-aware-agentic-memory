"""Nhãn đọc tay (từ văn bản, không nhìn đầu ra model) cho 100 chunk ngẫu nhiên NGOÀI chunk vàng của C80 (ids trong ng100_ids.json); chấm q9 và q10, có và không có end_from_dates.
Nhãn: idx -> (năm start hoặc None = chunk không có ngày của chính nó, năm end tối thiểu hoặc "ongoing"). Bỏ qua (không chấm): chunk mà văn bản bị cắt nên mình không chắc.
Chạy từ gốc repo: python docs/eval/17_ingest_prompt_tune/scripts/score_ng100.py"""
import copy, json, sys
from pathlib import Path
S = Path(__file__).parent; sys.path.insert(0, str(S))
import heading_run_rule as H
ROOT, D = H.ROOT, H.D
N = (None, None)
LAB = {0:(2015,2016),2:(2017,2017),3:(2009,2010),4:(1940,1941),5:(1993,1993),6:N,7:N,8:(1870,1870),9:N,10:N,11:(1981,1983),12:N,13:(2006,2006),14:(2007,2007),15:N,16:(1977,1979),17:(1965,1965),18:(2010,2017),19:(1870,1886),20:(2020,2020),21:(2002,2006),22:(2011,2011),23:N,24:(1983,1983),25:(2004,2004),26:(2019,2019),27:(1809,1883),28:N,29:(2006,2008),30:(1985,2006),31:N,32:(2017,2018),33:N,
34:(2016,2021),35:(2004,2004),36:(1945,1952),38:(1990,1998),39:(1930,1930),40:(2020,"ongoing"),41:(2016,2016),42:(2003,2004),43:(2005,2006),44:(1953,1956),45:(1958,1958),46:(1967,1973),48:N,49:N,50:(1958,1958),51:N,52:(1999,2000),53:N,54:(1955,1961),55:(2007,2007),56:(1955,1955),57:N,58:(1908,1994),61:(2013,2014),62:(2013,2013),63:(2002,2020),64:N,65:(1955,2014),
67:N,68:(1994,1994),69:(1258,1258),70:(2006,2006),71:N,72:(1997,1997),73:(2021,2021),74:(2015,2015),75:(1997,1997),76:N,77:N,78:(1999,2002),79:(1995,"ongoing"),80:(1994,1994),81:(1946,1961),82:N,83:N,84:(1994,1997),85:(1961,1967),87:N,88:(1927,1942),89:(2006,2006),92:N,93:N,94:(2009,2009),95:(2008,2009),96:N,97:N,98:(2001,2001),99:N}
ids = json.load(open(ROOT / "local/tune_ingest/ng100_ids.json"))
pids = [l.strip() for l in open(ROOT / "local/tune_ingest/pages_C80.txt") if l.strip()]
def good(x, lab):
    s, e = lab
    if s is None: return not x["start"]
    if not x["start"] or x["start"][:4] != str(s): return False
    if x["status"] == "ongoing": return True
    if e == "ongoing": return False
    return bool(x["end"]) and int(x["end"][:4]) >= e
def load(tag, cache):
    rows = [json.loads(l) for l in open(ROOT / f"local/tune_ingest/out/{tag}_C80_extractions.jsonl")]
    lab = {r["chunk_id"]: dict(start=r["start"], end=r["end"], status=r["end_status"], text=r["text"]) for r in rows}
    lab2 = copy.deepcopy(lab); H.efd(lab2, H.ns["dates_by_chunk"](cache, pids)); return lab, lab2
res = {}
for name, tag, cache in [("q9", "gpt_q9c", "ingest_surplus_gpt_4o_mini_gpt_q9c"), ("q10", "gpt_q10c", "ingest_surplus_gpt_4o_mini_gpt_q10c")]:
    res[name] = load(tag, cache)
keys = [(k, ids[k]) for k in LAB if ids[k] in res["q9"][0] and ids[k] in res["q10"][0]]
dated = [k for k, c in keys if LAB[k][0] is not None]; und = [k for k, c in keys if LAB[k][0] is None]
print(f"chunk chấm: {len(keys)} (có ngày {len(dated)}, không ngày {len(und)}); bỏ qua {100 - len(LAB)} do văn bản bị cắt")
for name in ("q9", "q10"):
    for j, tag in ((0, "thô"), (1, "+ end_from_dates")):
        L = res[name][j]
        a = sum(good(L[ids[k]], LAB[k]) for k in dated); b = sum(good(L[ids[k]], LAB[k]) for k in und)
        print(f"{name} {tag}: tổng {a + b}/{len(keys)} | chunk có ngày {a}/{len(dated)} | chunk không ngày {b}/{len(und)}")
A, B = res["q9"][1], res["q10"][1]
only9 = [k for k, c in keys if good(A[c], LAB[k]) and not good(B[c], LAB[k])]; only10 = [k for k, c in keys if good(B[c], LAB[k]) and not good(A[c], LAB[k])]
print("chỉ q9 đúng:", only9, "| chỉ q10 đúng:", only10)
if len(sys.argv) > 1:
    for k, c in keys:
        a, b = good(A[c], LAB[k]), good(B[c], LAB[k])
        if not (a and b):
            f = lambda x: f"{(x['start'] or '-')[:7]}→{(x['end'] or '-')[:7]} {x['status'][:3]}"
            print(f"[{k}] nhãn {LAB[k]} | q9+e {'ok' if a else 'SAI'} {f(A[c])} | q10+e {'ok' if b else 'SAI'} {f(B[c])} | {c.split('/')[-1][:24]}")
