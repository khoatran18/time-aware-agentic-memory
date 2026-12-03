"""Cross-encoder rerank bằng sentence-transformers (cho model không có trong fastembed, vd cross-encoder/ms-marco-TinyBERT-L-2-v2 của DyG-RAG).
Cùng giao diện và cùng file cache điểm với `CrossEncoderReranker`; khóa cache chứa tên model nên không lẫn."""
from __future__ import annotations

from collections.abc import Sequence

from tam.retrieval.temporal.rerank import CrossEncoderReranker


class STCrossEncoderReranker(CrossEncoderReranker):
    """Chỉ thay cách nạp và chấm điểm; mọi phần cache giữ của lớp cha."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        if not texts:
            return []
        keys = [self._key(query, t) for t in texts]
        got: dict[str, float] = {}
        if self._db is not None:
            marks = ",".join("?" * len(keys))
            got = dict(self._db.execute(f"SELECT k, v FROM scores WHERE k IN ({marks})", keys).fetchall())
        miss = [i for i, k in enumerate(keys) if k not in got]
        if miss:
            if self._model is None:
                import torch
                from sentence_transformers import CrossEncoder
                self._model = CrossEncoder(self.model_name, cache_folder=self._cache_dir, device="cuda" if torch.cuda.is_available() else "cpu", max_length=512)
            fresh = [float(s) for s in self._model.predict([(query, texts[i]) for i in miss], batch_size=16, show_progress_bar=False)]
            for i, v in zip(miss, fresh, strict=True):
                got[keys[i]] = v
            if self._db is not None:
                self._db.executemany("INSERT OR REPLACE INTO scores VALUES (?, ?)", [(keys[i], v) for i, v in zip(miss, fresh, strict=True)])
                self._db.commit()
        return [got[k] for k in keys]
