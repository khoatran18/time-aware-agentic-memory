"""Cấu hình kho cho ECT-QA M2, chọn bằng biến môi trường ECT_PROFILE (mặc định t3 = Bảng III, giữ nguyên hành vi cũ; t4 = Bảng IV).
t3: collection `ect_events_extra_m2`, nhãn Neo4j `Event`, kho 2020-Q1..2023-Q4 (384 bài), 656 câu cũ.
t4: collection `ect_events_extra_m2_t4`, nhãn Neo4j `EventT4`, kho 2020-Q1..2024-Q4 (480 bài), 1.005 câu (656 cũ rồi 349 mới, chỉ số 0..1004).
Chỉ mục t4 nằm riêng, không đụng chỉ mục t3."""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PROFILE = os.environ.get("ECT_PROFILE", "t3")
if PROFILE == "t4":
    COLLECTION, LABEL, CORPUS, TAGS, PIPE_TAG = "ect_events_extra_m2_t4", "EventT4", (2020 * 4, 2024 * 4 + 3), ["t3_old", "t4_new"], "t4_all"
else:
    COLLECTION, LABEL, CORPUS, TAGS, PIPE_TAG = "ect_events_extra_m2", "Event", (2020 * 4, 2023 * 4 + 3), ["t3_old"], "t3_old"


def questions() -> list[dict]:
    d = ROOT / "dataset/external/ect_qa/questions"
    qs = json.loads((d / "local_questions_old.json").read_text())
    if PROFILE == "t4": qs = qs + json.loads((d / "local_questions_new.json").read_text())
    return qs


def cy(q: str) -> str:
    """Đổi nhãn node trong câu Cypher: `:Event` -> `:<LABEL>`."""
    return q.replace(":Event", f":{LABEL}") if LABEL != "Event" else q


class _Sess:
    """Phiên Neo4j đổi nhãn `:Event` theo ECT_PROFILE (t4 dùng `:EventT4`), để mã truy vấn giữ nguyên."""
    def __init__(self, s): self.s = s
    def __enter__(self): self.s.__enter__(); return self
    def __exit__(self, *a): return self.s.__exit__(*a)
    def run(self, q, **kw): return self.s.run(cy(q), **kw)


class Neo:
    def __init__(self, drv): self.drv = drv
    def session(self, **kw): return _Sess(self.drv.session(**kw))
    def close(self): self.drv.close()
