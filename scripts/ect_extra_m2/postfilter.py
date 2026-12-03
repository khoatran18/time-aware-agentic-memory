"""Lọc sau ingest (mã thuần, không gọi LLM). Dùng: python local/ect_trial/postfilter.py v5
Đầu vào: out_<VER>.json (sự kiện đã qua grounding/ESG/dedup chính xác). Đầu ra: out_<VER>_pf.json + thống kê.
Bước: (1) gộp trùng khác cách diễn đạt, (2) thống nhất track theo khóa metric, (3) cờ kỳ lệch với evidence,
(không gộp khóa metric: khóa chỉ để gom nhóm/gợi ý)."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; VER = sys.argv[1] if len(sys.argv) > 1 else "v5"
STOP = set("the a an of in to and for was were is are as at on by with from its it that this our we".split())
def toks(s): return {w for w in re.findall(r"[a-z0-9$%.]+", s.lower()) if w not in STOP}
def jac(a, b): return len(a & b) / max(1, len(a | b))
def nums(s): return tuple(sorted(re.findall(r"\d+(?:\.\d+)?", (s or "").replace(",", ""))))
QW = {"first": 1, "second": 2, "third": 3, "fourth": 4}
def periods_in(ev):
    """(năm, quý) nêu rõ trong evidence; rỗng nếu evidence không nêu kỳ."""
    out = set()
    for m in re.finditer(r"\b(first|second|third|fourth)[- ]quarter(?:\s+(?:of\s+)?(?:fiscal\s+)?(?:year\s+)?(20\d\d))?", ev, re.I): out.add((m.group(2), QW[m.group(1).lower()]))
    for m in re.finditer(r"\bQ([1-4])\s*(?:of\s+)?(?:fiscal\s+)?(?:year\s+)?'?(20\d\d|\d\d)?", ev): out.add((m.group(2), int(m.group(1))))
    return out

def nrm(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.%$ ]", " ", (s or "").lower().replace(",", ""))).strip()
GUIDE = re.compile(r"_?(guidance|targets?|outlook|expected)(?=_|$)")
PCT = re.compile(r"^[\d.]+%$")
LEVEL_OK = re.compile(r"growth|rate|margin|ratio|yield|percentage|expansion|reduction|increase|capture|payout|retention|conversion|return|decline|change|share")
def fix_event(e, stats):
    """Sửa/loại một sự kiện bằng mã. Trả về None nếu loại."""
    e = dict(e); val = (e.get("value") or "").strip()
    if re.search(r"\bghg|greenhouse|emission|methane|flaring|reuse source|water supplied|net[_ -]zero|climate|\bcarbon|freshwater", e["metric"] + " " + e["evidence"], re.I): stats["drop_esg_late"] += 1; return None
    if not val: stats["drop_empty_value"] += 1; return None                                   # không có giá trị thì không đáp được câu hỏi số
    if not re.search(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|half|third|quarter|twice|doubl\w*|tripl\w*|zero|flat|record|teens|dozen)\b", val, re.I): stats["drop_qualitative_value"] += 1; return None   # "increase", "lower", "below expectations": không phải lượng
    if not re.search(r"\d", val) and nrm(val) not in nrm(e["evidence"]): stats["drop_text_value_not_in_evidence"] += 1; return None   # giá trị chữ phải nằm trong evidence
    if re.match(r"adjusted_", e["metric"]): e["metric_orig"] = e["metric"]; e["metric"] = re.sub(r"^adjusted_", "non_gaap_", e["metric"]); stats["key_adjusted_to_non_gaap"] += 1   # prompt tự mâu thuẫn: adjusted_ebitda trong danh sách, non_gaap_ trong luật
    if re.search(r"_per_share", e["metric"]) and re.search(r"million|billion", val, re.I):   # "$217 million" dưới dividend_per_share: tổng tiền, không phải trên mỗi cổ phiếu
        e["metric_orig"] = e["metric"]; e["metric"] = re.sub(r"_per_share(_\w+)?$", "", e["metric"]) or e["metric"]; stats["key_per_share_to_total"] += 1
    if re.search(r"\byears?\b", val, re.I) and "$" not in val and not re.search(r"year|tenure|period|duration|age|streak", e["metric"]):   # "22 years" dưới khóa không phải thời lượng (vd dividend_per_share): đổi tên khóa thành thời lượng thay vì bỏ sự việc
        if re.search(r"average|avg", val, re.I): stats["drop_unit_mismatch"] += 1; return None   # "below five-year averages" không phải thời lượng
        e["metric_orig"] = e["metric"]; e["metric"] = re.sub(r"_(per_share|per_barrel|per_unit|per_foot|per_boe|pace|rate|growth|change)$", "", e["metric"]) + "_years"; stats["key_years_rename"] += 1
    if re.search(r"_per_(share|barrel|unit|foot|boe)$", e["metric"]) and not re.search(r"\$|cent", val): stats["drop_unit_mismatch"] += 1; return None   # khóa theo đơn vị mà giá trị không phải tiền
    # (đã thử luật guidance->actual khi evidence không có từ dự báo: sai ~nửa vì evidence là mệnh đề cắt ngắn, vd "limit inflation in '23 to just 10%"; bỏ)
    if e.get("basis") == "guidance" and re.search(r"\b(announced|declared|approved|paid|completed|signed|closed)\b", e["evidence"], re.I) and not re.search(r"\b(will|expect\w*|plans?|planned|anticipat\w*|forecast\w*|targets?|guidance|outlook|goals?|commit\w*|minimum of|aim\w*|should|would|on track|going forward|going to|by the end of|next year|upcoming|projected|assum\w*)\b", e["evidence"] + " " + e.get("claim", ""), re.I):
        e["basis_orig"] = "guidance"; e["basis"] = "actual"; stats["basis_announced_to_actual"] += 1   # sự việc đã tuyên bố/hoàn thành, không có từ dự báo
    if e.get("kind") is not None:   # v8: model tự khai kind/scope; mã ghép hậu tố khóa từ kind, bỏ sự kiện của ngành/đối thủ
        if e.get("scope") == "industry": stats["drop_scope_industry"] += 1; return None
        base = re.sub(r"(_growth|_change|_bps_change|_pp_change)$", "", GUIDE.sub("", e["metric"]).strip("_")) or e["metric"]
        suf = {"level": "", "ratio": "", "change_abs": "_change", "change_pct": "_growth"}[e["kind"]]
        if suf and re.search(r"reduction|decrease|decline|increase|savings|expansion|improvement|drop", base): suf = ""   # khóa đã có hướng thay đổi: giữ nguyên, không đổi dấu thành growth
        if e["kind"] == "change_pct" and not suf == "" and re.search(r"\b(reduc\w*|decreas\w*|declin\w*|lower|down|cut|less|fell|drop\w*|saving\w*)\b", e["claim"], re.I) and not re.search(r"\b(increas\w*|grow\w*|higher|up|more|rais\w*|improv\w*)\b", e["claim"], re.I): suf = "_reduction"; stats["key_sign_reduction"] += 1   # claim nói giảm: khóa _growth làm mất dấu
        if re.search(r"basis point|percentage point", val, re.I): suf = "_bps_change"
        new = base + suf
        if new != e["metric"]: e["metric_orig"] = e["metric"]; e["metric"] = new; stats["key_by_kind"] += 1
        return e
    m = GUIDE.sub("", e["metric"]).strip("_")
    if m and m != e["metric"]: e["metric_orig"] = e["metric"]; e["metric"] = m; stats["key_guidance_stripped"] += 1
    if re.search(r"basis point|percentage point", val, re.I) and not e["metric"].endswith("_bps_change"):
        e["metric_orig"] = e.get("metric_orig", e["metric"]); e["metric"] = re.sub(r"(_growth|_change)$", "", e["metric"]) + "_bps_change"; stats["key_to_bps_change"] += 1
    elif PCT.match(val) and not LEVEL_OK.search(e["metric"]):
        e["metric_orig"] = e.get("metric_orig", e["metric"]); e["metric"] += "_growth"; stats["key_to_growth"] += 1
    return e

ALIASES = [   # (regex trên khóa, khóa chuẩn): mã cố định, chỉ gom các biến thể cùng nghĩa
    (r"^(cash_)?return(ed)?(_cash)?(_to)?_(share|stock)holders?$|^cash_return(ed)?$|^shareholder_returns?$|^total_shareholder_return$", "cash_returned_to_shareholders"),
    (r"^capex$|^capital_expenditures?$|^capital_spending$|^total_capital_expenditures?$", "capital_expenditures"),
    (r"^(regular_)?dividends?$|^dividend_payments?$|^regular_dividends?$", "dividends"),
    (r"^(total_)?production(_volume)?$|^(total_)?production_rate$|^daily_production(_rate)?$|^boe_production_per_day$|^total_production_volume$", "total_production"),
    (r"^(\w+?)_production_(volume|rate)$", r"\1_production"),
    (r"^(\w+?)_(increase|inflation)$", r"\1_growth"),
    (r"^(\w+?)_(decrease|decline|drop|savings)$", r"\1_reduction"),
    (r"^(\w+?)_(change_pct|pct_change|change_percent)$", r"\1_growth"),
    (r"^(\w+?)_expenditure$", r"\1_expenditures"),
]
def canon_key(m):
    for pat, rep in ALIASES:
        n = re.sub(pat, rep, m)
        if n != m: return canon_key(n) if n != m and n.count("_") < m.count("_") else n
    return m
def widen_range(e, stats):
    """value chỉ là cận của khoảng trong evidence ("between $12 billion and $22 billion", "3% to 5%"): lấy cả khoảng."""
    v = (e.get("value") or "").strip(); ev = e["evidence"]
    if not v or " to " in v or " and " in v: return
    i = ev.find(v)
    if i < 0: return
    before = ev[max(0, i - 40):i]
    m = re.search(r"(?:between\s+)?(\$?[\d.,]+\s*(?:billion|million|thousand|%)?)\s*(to|and|-)\s*$", before, re.I)
    if m and re.search(r"\d", m.group(1)): e["value"] = f"{m.group(1).strip()} {m.group(2)} {v}"; stats["value_range_widened"] += 1
def year_from_evidence(e, hy, hq, stats):
    """Lỗi cuối năm: "record FCF in 2022" (cuộc gọi Q4 2022) bị gán 2021. Nếu evidence nêu đúng MỘT năm, sự kiện actual có kỳ nằm gọn trong một năm khác, và câu không so sánh với kỳ khác -> dịch kỳ sang năm đó."""
    if e["basis"] != "actual" or e.get("is_current") or not e["period_start"] or e["period_start"][:4] != e["period_end"][:4]: return
    ys = set(re.findall(r"\b(20[12]\d)\b", e["evidence"])); src = "evidence"
    if not ys and not re.search(r"\b(than|compared|versus|vs|from|since|prior|previous|over|levels?|relative|against|before|after|following|similar|as)\b", e["evidence"] + " " + e["claim"], re.I):
        cy = set(re.findall(r"\b(20[12]\d)\b", e["claim"]))   # evidence không nêu năm: claim của model nêu một năm mâu thuẫn với kỳ của chính nó
        if len(cy) == 1: ys = cy; src = "claim"
        elif not cy and hq == 4 and e["period_start"].endswith("Q1") and e["period_end"].endswith("Q4") and int(e["period_end"][:4]) == hy - 1:
            ys = {str(hy)}; src = "q4_call"   # cuộc gọi Q4 họp đầu năm sau: "last year"/kết quả cả năm là năm của header
    if len(ys) != 1: return
    y = int(next(iter(ys)))
    if y == int(e["period_end"][:4]) or y > hy: return
    if src == "evidence" and re.search(r"\b(than|compared|versus|vs|from|since|prior|previous|last year|over|levels?|relative|against|before|after|following|similar|as)\b", e["evidence"], re.I): return
    d = y - int(e["period_end"][:4])
    e["flags"] = e.get("flags", []) + ["year_from_" + src]; e["period_start"] = f"{int(e['period_start'][:4]) + d}{e['period_start'][4:]}"; e["period_end"] = f"{int(e['period_end'][:4]) + d}{e['period_end'][4:]}"; stats["year_from_" + src] += 1
def pq(p):
    m = re.fullmatch(r"(\d{4})-Q([1-4])", p or ""); return (m.group(1), int(m.group(2))) if m else None
def run(out):
    global stats_g
    stats = Counter(); stats_g = stats; flat = []
    for name, v in out.items():
        for e in v["events"] or []: flat.append((name, e))
    # (2) track chuẩn của khóa metric = track hay gặp nhất (toàn bộ bài)
    by_metric = defaultdict(Counter)
    for _, e in flat: by_metric[e["metric"]][e["track"]] += 1
    canon = {m: c.most_common(1)[0][0] for m, c in by_metric.items()}
    remap = {}   # không gộp khóa: Jaccard token gộp nhầm special_dividend, *_growth, *_guidance vào khóa gốc
    res = {}
    def sy(q, d): return f"{int(q[:4]) + d}{q[4:]}"
    def prefix_fix(name, evs):
        """Sửa khung năm theo nhãn tài chính: (1) nhãn nêu rõ trong evidence ("fiscal '22") là sự thật; (2) file có >=80% sự kiện is_current cùng lệch d năm so với header thì dịch các sự kiện tương đối (trong hy-1..hy+1) cùng d."""
        evs = [dict(e) for e in evs]; mm = re.search(r"(\d{4})-q([1-4])", name)
        if not mm: return evs
        hy = int(mm.group(1)); fixed = set()
        for i, e in enumerate(evs):
            f = re.search(r"fiscal[- ]?(?:year)?\s*['’]?(\d{2}|\d{4})\b", e["evidence"], re.I)
            if f and e["period_start"][:4] == e["period_end"][:4] and e["period_start"].endswith("Q1") and e["period_end"].endswith("Q4"):
                y = int(f.group(1)) + (2000 if len(f.group(1)) == 2 else 0)
                if y != int(e["period_end"][:4]): e["period_start"], e["period_end"] = f"{y}-Q1", f"{y}-Q4"; stats_g["fiscal_label_from_evidence"] += 1
                fixed.add(i)
        cur = [e for e in evs if e.get("is_current") and e["basis"] == "actual" and e["period_start"] == e["period_end"]]
        if len(cur) >= 3 and sum(1 for e in evs if re.search(r"fiscal", e["evidence"] + " " + e["claim"], re.I)) >= 3:   # chỉ công ty có năm tài chính lệch lịch (evidence nói "fiscal"); EOG/SPG lịch thường không dịch khối
            d, n = Counter(hy - int(e["period_end"][:4]) for e in cur).most_common(1)[0]
            if abs(d) == 1 and n / len(cur) >= 0.8:
                for i, e in enumerate(evs):
                    if i in fixed or e.get("is_current"): continue
                    if re.search(r"\b(19|20)\d\d\b|['’]\d\d\b|fiscal", e["evidence"], re.I): continue   # câu trích nêu năm/nhãn tài chính: kỳ lấy từ văn bản, không dịch
                    if hy - 1 <= int(e["period_start"][:4]) and int(e["period_end"][:4]) <= hy + 1:
                        e["period_start"], e["period_end"] = sy(e["period_start"], d), sy(e["period_end"], d); stats_g["file_year_delta_applied"] += 1
        return evs
    for name, v in out.items():
        co = name.split("-")[1]; kept = []; seen = []
        for e in prefix_fix(name, v["events"] or []):
            e = fix_event(e, stats)
            if e is None: continue
            flags = []
            mm = re.search(r"(\d{4})-q([1-4])", name)
            if e.get("is_current") and e["basis"] == "actual" and mm:   # sự kiện của chính quý họp: mã gán kỳ = quý header (nhãn dataset), không tin năm model viết
                hq_ = f"{mm.group(1)}-Q{mm.group(2)}"
                if (e["period_start"], e["period_end"]) != (hq_, hq_): stats["current_period_set"] += 1; e["period_start"] = e["period_end"] = hq_
            ck = canon_key(e["metric"])
            if ck != e["metric"]: e["metric_orig"] = e.get("metric_orig", e["metric"]); e["metric"] = ck; stats["key_alias"] += 1
            widen_range(e, stats)
            if mm: year_from_evidence(e, int(mm.group(1)), int(mm.group(2)), stats)
            if (co, e["metric"]) in remap: e["metric_orig"] = e["metric"]; e["metric"] = remap[(co, e["metric"])]; stats["key_merged"] += 1
            if e["track"] != canon.get(e["metric"], e["track"]): e["track_orig"] = e["track"]; e["track"] = canon[e["metric"]]; stats["track_fixed"] += 1
            # (1) trùng khác diễn đạt: cùng kỳ + cùng basis + cùng bộ số, và (cùng evidence hoặc claim giống >= 0.6)
            dup = False
            for s in seen:
                if s["evidence"] == e["evidence"] and s["value"] == e["value"] and (s["period_start"], s["period_end"], s["basis"]) == (e["period_start"], e["period_end"], e["basis"]): dup = True; stats["dup_same_evidence"] += 1; break
                if (s["period_start"], s["period_end"], s["basis"]) == (e["period_start"], e["period_end"], e["basis"]) and nums(s["value"]) == nums(e["value"]) and nums(e["value"]) \
                   and (s["evidence"] == e["evidence"] or s["metric"] == e["metric"] or jac(toks(s["claim"]), toks(e["claim"])) >= 0.6): dup = True; stats["dup_paraphrase"] += 1; break
            if dup: continue
            # (3) cờ kỳ lệch: evidence nêu rõ quý khác với period (chỉ gắn cờ, không bỏ)
            ps, pe = pq(e["period_start"]), pq(e["period_end"]); inev = periods_in(e["evidence"])
            if inev and ps and ps == pe and not re.search(r"\b(than|compared|versus|vs|from|prior|previous|last|over|sequential|improvement on)\b", e["evidence"], re.I) and not any(q == ps[1] and (y is None or len(y) == 4 and y == ps[0] or len(y) == 2 and y == ps[0][2:]) for y, q in inev):
                flags.append("period_vs_evidence"); stats["flag_period"] += 1
            e["flags"] = flags; seen.append(e); kept.append(e)
        m = re.search(r"(\d{4})-q([1-4])", name); hq = (m.group(1), int(m.group(2))) if m else None
        act = [pq(e["period_start"]) for e in kept if e["basis"] == "actual" and e["period_start"] == e["period_end"]]
        shifted = sum(1 for q in act if q and hq and q[1] == hq[1] and int(q[0]) == int(hq[0]) - 1); same = sum(1 for q in act if q == hq)
        fl = bool(hq and shifted > same and shifted >= 3)
        if fl: stats["file_fiscal_shift"] += 1; print("CỜ năm lệch header:", name, f"(kỳ đúng quý header lùi 1 năm: {shifted}, đúng header: {same})")
        if fl:   # sự kiện actual kết thúc đúng quý header nhưng lùi 1 năm: dịch cả khoảng +1 năm
            for e in kept:
                pe = pq(e["period_end"]); ps = pq(e["period_start"])
                if e["basis"] == "actual" and pe and pe == (str(int(hq[0]) - 1), hq[1]) and ps:
                    e["period_start"] = f"{int(ps[0]) + 1}-Q{ps[1]}"; e["period_end"] = f"{int(pe[0]) + 1}-Q{pe[1]}"; e["flags"] = e["flags"] + ["fiscal_year_shifted"]; stats["fiscal_year_fixed"] += 1
        res[name] = dict(v, events=kept, fiscal_shift=fl)
    return res, stats, remap, {m: c for m, c in by_metric.items() if len(c) > 1}
if __name__ == "__main__":
    out = json.load(open(ROOT / f"local/ect_trial/out_{VER}.json")); res, stats, remap, conflicts = run(out)
    json.dump(res, open(ROOT / f"local/ect_trial/out_{VER}_pf.json", "w"), indent=1, ensure_ascii=False)
    before = sum(len(v["events"] or []) for v in out.values()); after = sum(len(v["events"]) for v in res.values())
    print(f"{VER}: {before} -> {after} sự kiện;", dict(stats)); print("khóa gộp:", {f"{c}:{b}": a for (c, b), a in remap.items()}); print("khóa có nhiều track:", {m: dict(c) for m, c in conflicts.items()})
    for n, v in res.items():
        for e in v["events"]:
            if e["flags"]: print("CỜ", n, e["period_start"], "|", e["evidence"][:140])
