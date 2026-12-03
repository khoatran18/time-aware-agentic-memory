"""Ghi THÔ mọi lần gọi LLM thật: toàn bộ messages gửi đi và phản hồi nguyên văn (nội dung, lời gọi công cụ/JSON, usage).

Khác `metrics.py` (chỉ số: thời gian, token) và cache (`cache.py`: chỉ lưu kết quả đã parse + bản xem trước ngắn của đầu vào).
`get_llm` gắn `RawLog` vào mọi model; mỗi lần gọi thật (không phải cache hit) ghi một dòng JSON vào `llm_raw.jsonl`:
`get_run_dir()/llm_raw.jsonl` nếu đã `setup_logging()`, không thì biến môi trường `TAM_LLM_RAW_FILE`, không có cả hai thì bỏ qua (không lỗi).
Mỗi dòng mang `query_id` của ngữ cảnh gọi (cùng `llm_calls.jsonl`), nên nối được theo câu hỏi. Ghi có khóa, an toàn nhiều luồng.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

from tam.config.logging import _query_id, get_logger, get_run_dir

logger = get_logger(__name__)
_LOCK = threading.Lock()
FILE_NAME = "llm_raw.jsonl"


def raw_path() -> Path | None:
    """Nơi ghi: `TAM_LLM_RAW_FILE`, không thì thư mục của lần chạy (nếu đã setup_logging), không thì None (tắt)."""
    env = os.getenv("TAM_LLM_RAW_FILE")
    if env:
        return Path(env)
    try:
        return get_run_dir() / FILE_NAME
    except RuntimeError:
        return None


def _write(entry: dict[str, Any]) -> None:
    """Ghi một dòng; không bao giờ ném lỗi ra ngoài."""
    path = raw_path()
    if path is None:
        return
    try:
        line = json.dumps({"ts": time.time(), "query_id": _query_id.get(), **entry}, ensure_ascii=False, default=str)
        with _LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Không ghi được llm_raw.jsonl: %s", exc)


class RawLog(BaseCallbackHandler):
    """Callback của langchain: lưu messages gửi đi (lúc bắt đầu) và phản hồi thô (lúc kết thúc) của từng lần gọi thật."""

    raise_error = False

    def __init__(self, profile: str = "") -> None:
        self.profile = profile
        self._msgs: dict[UUID, list[dict[str, Any]]] = {}

    def on_chat_model_start(self, serialized: Any, messages: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Giữ messages của lần gọi này tới khi có phản hồi."""
        self._msgs[run_id] = [{"role": getattr(m, "type", "?"), "content": getattr(m, "content", str(m))} for m in (messages[0] if messages else [])]

    def on_llm_end(self, response: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Ghi lần gọi thành công cùng phản hồi nguyên văn."""
        outs = []
        for gens in response.generations:
            for g in gens:
                msg = getattr(g, "message", None)
                outs.append({"text": getattr(g, "text", None), "tool_calls": getattr(msg, "tool_calls", None),
                             "additional_kwargs": getattr(msg, "additional_kwargs", None), "usage": getattr(msg, "usage_metadata", None),
                             "response_metadata": getattr(msg, "response_metadata", None)})
        _write({"kind": "raw", "profile": self.profile, "ok": True, "run_id": str(run_id), "messages": self._msgs.pop(run_id, None), "outputs": outs})

    def on_llm_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Ghi lần gọi lỗi cùng messages đã gửi."""
        _write({"kind": "raw", "profile": self.profile, "ok": False, "run_id": str(run_id), "messages": self._msgs.pop(run_id, None),
                "error": f"{type(error).__name__}: {error}"[:500]})


def attach(llm: Any, profile: str) -> Any:
    """Gắn `RawLog` vào model (giữ callback sẵn có). Trả lại chính model."""
    existing = list(getattr(llm, "callbacks", None) or [])
    if not any(isinstance(c, RawLog) for c in existing):
        llm.callbacks = [*existing, RawLog(profile)]
    return llm
