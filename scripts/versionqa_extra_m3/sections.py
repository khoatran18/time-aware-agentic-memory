"""Chia file thành section theo tiêu đề (mã, không LLM) và ghép section của hai phiên bản liên tiếp.
Quy tắc (chốt 2026-12-05): bỏ dòng `Source:`/`Version:` đầu file; tiêu đề trong khối code không tính; khóa = đường dẫn tiêu đề (trùng thì thêm `#2`);
section chỉ có tiêu đề (không nội dung) bị bỏ. NODE = CẢ SECTION, id không đổi giữa các phiên bản (không cắt theo kích thước); chỉ khi nhúng vector mới cắt text thành chunk (`embed_chunks`, trần CAP token, ranh giới khối), mỗi chunk giữ `node_id`.
Nhiễu: `drop_boilerplate` (mẫu cố định: banner phiên bản, Last modified, Feedback, Edit on GitHub, bản quyền); `is_noise_only` (quy tắc "xương chữ" của VersionRAG `diff_filter.py`) có sẵn nhưng tắt (`USE_BACKBONE = False`)."""
import difflib, hashlib, math, re
import tiktoken

CAP = 1000
_enc = tiktoken.get_encoding("cl100k_base")
tok = lambda t: len(_enc.encode(t))
H = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
LIST = re.compile(r"^\s*([-*+]|\d+[.)])\s")


def clean_heading(h: str) -> str:
    """Khóa tiêu đề: bỏ liên kết markdown (URL có số phiên bản, số dòng), dấu ¶, khoảng trắng thừa."""
    h = re.sub(r"\[\[?src\]\]?\([^)]*\)\]?", "", h)   # liên kết nguồn "[[src]](url#L123)": URL mang số dòng nên đổi mỗi phiên bản
    h = re.sub(r"\[\[?src\]\]?", "", h)
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h).replace("¶", "").replace("\\", "").replace("`", "")
    return re.sub(r"\s+", " ", h).strip()


def link_targets(t: str) -> set[str]:
    """Tập địa chỉ liên kết của text, đã bỏ chữ số, dấu chấm và chuỗi tiêu đề ("Permalink"): số phiên bản, số dòng là nhiễu; liên kết mới hoặc đổi commit/đường dẫn thì khác. Bỏ liên kết nội bộ trang (#...)."""
    out = set()
    for m in re.finditer(r'\]\(([^)\s]+)(?:\s+"[^"]*")?\)', t):
        u = re.sub(r"[\d.]+", "", m.group(1))
        if u and not u.startswith("#"): out.add(u)
    return out


def norm_for_hash(t: str) -> str:
    """Bản dùng để so hai phiên bản: bỏ đích liên kết markdown (URL mang số phiên bản và số dòng), gộp khoảng trắng."""
    # đích liên kết: bỏ chữ số, dấu chấm và chuỗi tiêu đề trong ngoặc kép (số phiên bản, số dòng "#L324", "Permalink"/"Link to this heading" là nhiễu), GIỮ phần còn lại của địa chỉ:
    # liên kết mới thêm vào hoặc đổi sang commit/nhánh/đường dẫn khác thì hash khác và cặp đi tới LLM (VersionRAG cũng chỉ bỏ khi khác nhau đúng ở chữ số/khoảng trắng/dấu câu)
    t = re.sub(r'\]\(([^)\s]*)(?:\s+"[^"]*")?\)', lambda m: "](" + re.sub(r"[\d.]+", "", m.group(1)) + ")", t)
    return re.sub(r"\s+", " ", t).strip()


def strip_header(text: str) -> str:
    lines = text.splitlines(); head = [i for i, l in enumerate(lines[:12]) if re.match(r"(Source|Version):", l)]
    return "\n".join(l for i, l in enumerate(lines) if i not in head)


def split_sections(text: str) -> list[dict]:
    """[{key, heading, body(text gồm dòng tiêu đề), n_tok}] theo thứ tự trong file."""
    secs, path, cur, key, fence = [], [], [], "<pre>", False
    def flush():
        body = "\n".join(cur).strip("\n")
        if any(l.strip() and not H.match(l) for l in cur): secs.append(dict(key=key, text=body))
    for l in text.splitlines():
        if l.lstrip().startswith("```"): fence = not fence
        m = None if fence else H.match(l)
        if m and USE_BOILERPLATE and _BANNER_HEAD.match(m[2].strip()): continue   # heading của banner phiên bản: bỏ dòng, chữ thật phía sau ở lại section đứng trước (không bỏ cả section)
        if m:
            flush(); cur = []; d = len(m[1]); path = path[: d - 1] + [clean_heading(m[2])]; key = " > ".join(path)
        cur.append(l)
    flush()
    seen = {}
    for s in secs:
        seen[s["key"]] = seen.get(s["key"], 0) + 1
        if seen[s["key"]] > 1: s["key"] += f"#{seen[s['key']]}"
    return secs


def _blocks(text: str) -> list[str]:
    out, cur, fence = [], [], False
    for l in text.splitlines():
        if l.lstrip().startswith("```"): fence = not fence
        if not fence and not l.strip():
            if cur: out.append("\n".join(cur)); cur = []
            continue
        cur.append(l)
    if cur: out.append("\n".join(cur))
    merged = []
    for b in out:   # các khối danh sách liền nhau gộp thành một danh sách
        if merged and LIST.match(b.splitlines()[0]) and LIST.match(merged[-1].splitlines()[0]): merged[-1] += "\n\n" + b
        else: merged.append(b)
    return merged


def embed_chunks(text: str, cap: int = CAP) -> list[str]:
    """Chỉ để nhúng vector: text vừa trần -> 1 chunk; quá trần -> chunk theo ranh giới khối (khối quá trần cắt đều theo dòng, đứng riêng)."""
    n = tok(text); sec = dict(text=text)
    if n <= cap: return [text]
    pieces, buf = [], []
    def close():
        nonlocal buf
        if buf: pieces.append("\n\n".join(buf)); buf = []
    for b in _blocks(sec["text"]):
        nb = tok(b)
        if nb > cap:
            close(); lines = b.splitlines(); k = math.ceil(nb / cap); sz = math.ceil(len(lines) / k)
            pieces += ["\n".join(lines[i: i + sz]) for i in range(0, len(lines), sz)]
        elif buf and tok("\n\n".join(buf + [b])) > cap: close(); buf = [b]
        else: buf.append(b)
    close()
    return pieces


_BOILER_LINE = [re.compile(p, re.I) for p in (
    r"^\s*[*-]\s*\[Edit on GitHub\]", r"^\s*Edit on GitHub", r"^\s*Last modified\b", r"^\s*©\s*Copyright", r"^\s*Built with \[?Sphinx", r"^\s*Was this page helpful",
    r"^\s*\*{0,2}You['’]re reading the documentation for", r"^\s*\*{0,2}For information on the latest version, please have a look at", r"^\s*\*{2}Warning\s*$", r"^\s*Please (consider )?(upgrad|migrat).{0,80}(newer|latest|supported) (version|release)", r"^\s*For the latest (version|documentation)", r"^\s*If you want up-to-date information", r"^\s*Kubernetes v[\d.]+ documentation is no longer actively maintained", r"^\s*\[latest version\.?\]")]
_BANNER_HEAD = re.compile(r"^You are viewing documentation for", re.I)
_BOILER_HEAD = re.compile(r"^(You are viewing documentation for|Feedback$)", re.I)


def drop_boilerplate(secs: list[dict]) -> list[dict]:
    """Bỏ dòng chrome của trang (mẫu cố định) và section chỉ chứa chrome (banner phiên bản, Feedback); section còn nội dung giữ nguyên."""
    if not USE_BOILERPLATE: return secs
    out = []
    for s in secs:
        if _BOILER_HEAD.match(s["key"].split(" > ")[-1]): continue
        lines = [l for l in s["text"].splitlines() if not any(r.match(l) for r in _BOILER_LINE)]
        if any(l.strip() and not H.match(l) for l in lines): out.append(dict(key=s["key"], text="\n".join(lines).strip("\n")))
    return out


# xương chữ: bỏ khoảng trắng, dấu câu văn xuôi (, . ; : ! ? " ') và ký hiệu markdown (` * # ¶ ~ | [ ]), hoa thường như nhau. Giữ lại chữ số, dấu chấm giữa chữ số, và ký hiệu của mã (_ = ( ) { } < > / - + & % $ @ ^): "alice_secret" -> "aliceSecret", "==" -> "===", "f()" -> "f" vẫn là thay đổi thật. Không bỏ chữ số vì "30 -> 60" là thay đổi thật.
_BACKBONE = re.compile(r"(?<!\d)\.|\.(?!\d)|[\s,;:!?\"'`*#¶~|\[\]]+")
USE_BOILERPLATE = False   # 2026-12-06 (người dùng chốt): KHÔNG bỏ chrome của trang bằng mẫu cố định, như VersionRAG (họ không lọc chrome bằng mã); banner/footers đi tới LLM, nhiễu không nguy hiểm. Bật lại = True (làm mất thay đổi thật như banner EOL của ROS 2)
USE_BACKBONE = True    # 2026-12-06: bật lại (người dùng chốt) với xương chữ KHÔNG bỏ chữ số, nên "timeout 30 -> 60" vẫn tới LLM; dòng chỉ khác dấu câu/backtick/hoa thường, hoặc dòng toàn ký hiệu (`// ...`) thì là nhiễu
NOISE_MIN_LEN = 0      # không còn ngưỡng độ dài vì chữ số đã được giữ


def _backbone(s: str) -> str: return _BACKBONE.sub("", s).casefold()


def is_noise_only(old: str, new: str) -> bool:
    """Chép tinh thần `filter_diff_noise` của VersionRAG nhưng áp theo dòng: mọi dòng đổi chỉ khác chữ số/khoảng trắng/dấu câu (xương chữ bằng nhau, cả hai >= 25 ký tự) hoặc là dòng trắng thì cả section là nhiễu."""
    if not USE_BACKBONE: return False
    a, b = old.splitlines(), new.splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal": continue
        oa, nb = a[i1:i2], b[j1:j2]
        if tag == "replace" and len(oa) == len(nb) and all(len(x) >= NOISE_MIN_LEN and len(y) >= NOISE_MIN_LEN and _backbone(x) == _backbone(y) for x, y in zip(oa, nb)): continue
        if all(not x.strip() for x in oa + nb): continue
        return False
    return True


def units(text: str) -> list[dict]:
    """Các node của một file: {id = đường dẫn tiêu đề, key, text, hash, n_tok}; mỗi section là một node, không chia mảnh."""
    return [dict(id=s["key"], key=s["key"], text=s["text"], hash=hashlib.md5(norm_for_hash(s["text"]).encode()).hexdigest(), n_tok=tok(s["text"]))
            for s in drop_boilerplate(split_sections(strip_header(text)))]


def _fk(key: str) -> str: return re.sub(r"[^a-z0-9]", "", key.lower())


SIM_MIN = 0.6   # độ giống tối thiểu (Jaccard trên tập từ) để ghép hai section không cùng id, tiêu đề, hash
_W = re.compile(r"[a-z0-9_]{2,}")


def words(t: str) -> set[str]:
    """Tập từ của text, bỏ đích liên kết, chữ thường (để so nội dung bất kể định dạng)."""
    return set(_W.findall(re.sub(r"\]\([^)]*\)", "]", t).lower()))


def jaccard(a: set, b: set) -> float: return len(a & b) / len(a | b) if a | b else 0.0


def _greedy(A: list[dict], B: list[dict], thr: float) -> list[tuple]:
    """Ghép tham lam các cặp (a, b) theo Jaccard giảm dần, mỗi section dùng một lần, chỉ lấy cặp có độ giống > thr (thr = 0 thì mọi cặp trong nhóm)."""
    wa = {id(u): words(u["text"]) for u in A}; wb = {id(u): words(u["text"]) for u in B}
    sc = sorted(((jaccard(wa[id(a)], wb[id(b)]), i, j) for i, a in enumerate(A) for j, b in enumerate(B) if len(wa[id(a)]) >= 8 and len(wb[id(b)]) >= 8 or thr == 0.0), reverse=True)
    ua, ub, out = set(), set(), []
    for v, i, j in sc:
        if v < thr or (thr and v == thr and False) or i in ua or j in ub: continue
        ua.add(i); ub.add(j); out.append((A[i], B[j], v))
    return out


def align(old: list[dict], new: list[dict]) -> dict:
    """Ghép section hai phiên bản: trước hết theo id (đường dẫn tiêu đề); phần chưa ghép được ghép tiếp theo khóa mờ (chỉ chữ và số của tiêu đề, bỏ ngoặc, dấu phẩy, gạch dưới) khi duy nhất ở cả hai phía.
    same: giống hệt (hash) hoặc chỉ khác nhiễu (bỏ qua); changed: đã ghép, nội dung đổi thật; new_only / old_only: không có đối ứng."""
    O = {u["id"]: u for u in old}; N = {u["id"]: u for u in new}
    pairs = [(O[i], N[i]) for i in N if i in O]
    lo = [u for u in old if u["id"] not in N]; ln = [u for u in new if u["id"] not in O]
    fo, fn = {}, {}
    for u in lo: fo.setdefault(_fk(u["key"]), []).append(u)
    for u in ln: fn.setdefault(_fk(u["key"]), []).append(u)
    used_o, used_n = set(), set()
    for k, a in fo.items():
        b = fn.get(k)
        if k and b and len(a) == 1 and len(b) == 1: pairs.append((a[0], b[0])); used_o.add(a[0]["id"]); used_n.add(b[0]["id"])
    # tên hàm trước dấu ngoặc: ghép theo thứ tự khi số section cùng tên bằng nhau ở hai phía (vd hai overload `crypto.createDiffieHellman(...)` ở cả hai bản)
    pre = lambda u: u["key"].split(" > ")[-1].split("(")[0].strip().lower()
    ro = [u for u in lo if u["id"] not in used_o]; rn = [u for u in ln if u["id"] not in used_n]; go, gn = {}, {}
    for u in ro: go.setdefault(pre(u), []).append(u)
    for u in rn: gn.setdefault(pre(u), []).append(u)
    for k, a in go.items():
        b = gn.get(k)
        if "(" in a[0]["key"].split(" > ")[-1] and b and len(a) == len(b):
            for o, n in zip(a, b): pairs.append((o, n)); used_o.add(o["id"]); used_n.add(n["id"])
    # heading cha đổi tên làm id cả cây con đổi: ghép tiếp phần còn lại theo (1) text giống hệt (hash) rồi (2) tên heading cuối, mỗi bước chỉ khi duy nhất ở cả hai phía
    for step in ("hash", "leaf"):
        ro = [u for u in lo if u["id"] not in used_o]; rn = [u for u in ln if u["id"] not in used_n]
        kf = (lambda u: u["hash"]) if step == "hash" else (lambda u: _fk(u["key"].split(" > ")[-1]))
        go, gn = {}, {}
        for u in ro: go.setdefault(kf(u), []).append(u)
        for u in rn: gn.setdefault(kf(u), []).append(u)
        for k, a_ in go.items():
            b_ = gn.get(k)
            if k and b_ and len(a_) == 1 and len(b_) == 1: pairs.append((a_[0], b_[0])); used_o.add(a_[0]["id"]); used_n.add(b_[0]["id"])
    # tiêu đề lá trùng nhau ở nhiều section (cùng tên ở nhiều lớp/cha, hoặc một section cũ tách thành nhiều): trong mỗi nhóm cùng tiêu đề lá, ghép tham lam theo độ giống của text
    ro = [u for u in lo if u["id"] not in used_o]; rn = [u for u in ln if u["id"] not in used_n]; go, gn = {}, {}
    for u in ro: go.setdefault(_fk(u["key"].split(" > ")[-1]), []).append(u)
    for u in rn: gn.setdefault(_fk(u["key"].split(" > ")[-1]), []).append(u)
    for k, a_ in go.items():
        for o, n, _ in _greedy(a_, gn.get(k, []), 0.0) if k else []: pairs.append((o, n)); used_o.add(o["id"]); used_n.add(n["id"])
    # còn lại: ghép theo độ giống của text (đổi tên cả heading lá lẫn cha), chỉ khi đủ giống
    ro = [u for u in lo if u["id"] not in used_o]; rn = [u for u in ln if u["id"] not in used_n]
    for o, n, _ in _greedy(ro, rn, SIM_MIN): pairs.append((o, n)); used_o.add(o["id"]); used_n.add(n["id"])
    same, changed = [], []
    for o, n in pairs:
        (same if o["hash"] == n["hash"] or is_noise_only(o["text"], n["text"]) else changed).append((o, n) if o is not n else None)
    return dict(same=[n["id"] for o, n in same], same_pairs=same, changed=changed, new_only=[u for u in ln if u["id"] not in used_n], old_only=[u for u in lo if u["id"] not in used_o])
