"""Tạo chat model từ config: `llm.roles` (chỗ dùng -> tên profile) và `llm.profiles` (tên profile -> provider + model_id).

    get_llm(cfg, "claude_haiku")          # theo tên profile
    get_llm_for_role(cfg, "generation")   # tra roles -> profile -> chat model

Tiêm phụ thuộc: các module khác (profiler, generation, ...) nhận LLM qua tham số. Chỉ chỗ lắp ráp (pipeline/builder.py,
scripts/*) mới gọi hàm ở đây.

THÊM PROVIDER MỚI: viết file trong providers/ có hàm build dán @register_llm("tên"), thêm một dòng import vào
providers/__init__.py. Factory không phải sửa.
"""
from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from tam.config.loader import Config
from tam.config.logging import get_logger
from tam.llm import metrics as _metrics
from tam.llm import rawlog as _rawlog
from tam.llm import providers as _providers  # noqa: F401  (nạp provider để chúng tự đăng ký)
from tam.llm.registry import LLM_PROVIDERS

logger = get_logger(__name__)


def get_llm(cfg: Config, profile_name: str) -> BaseChatModel:
    """Tạo chat model theo tên profile trong `llm.profiles`.

    Lỗi cấu hình (thiếu api_key, model_id chưa điền, ...) chỉ báo ở đây, tức khi profile đó thực sự được dùng,
    và thông điệp luôn nêu tên profile.

    `cache_model` (tùy chọn, mọi provider): tên model dùng làm khóa cache LLM thay cho `model_id`. Đặt giống `model_id` của
    một profile khác (vd combo 9router) khi biết chắc hai bên là cùng một model, để dùng lại cache; mặc định khóa theo `model_id`.
    `structured_output` (tùy chọn, mặc định true): false thì `invoke_structured` bỏ bước structured output của API, gọi thường kèm schema
    trong prompt rồi đọc JSON từ văn bản. Dùng cho proxy/model không ép khuôn được (tránh một request đầu bị bỏ phí); khóa cache không đổi.
    """
    profiles = cfg.llm.profiles
    if profile_name not in profiles:
        raise ValueError(f"Không có llm.profiles.{profile_name}; hiện có: {sorted(profiles)}")
    profile = profiles[profile_name].to_dict(masked=False)

    provider = profile.get("provider")
    if provider not in LLM_PROVIDERS:
        raise ValueError(f"llm.profiles.{profile_name}: provider={provider!r} chưa hỗ trợ; hiện có: {sorted(LLM_PROVIDERS)}")
    try:
        model = LLM_PROVIDERS[provider](profile)
    except ValueError as exc:
        raise ValueError(f"llm.profiles.{profile_name}: {exc}") from exc
    extra = {}
    if profile.get("cache_model"):  # tên model dùng làm khóa cache (tam/llm/structured.py `_model_id`)
        extra["cache_model"] = str(profile["cache_model"])
    if profile.get("structured_output") is False:  # bỏ bước structured output (tam/llm/structured.py)
        extra["structured_output"] = False
    if extra:
        model.metadata = {**(model.metadata or {}), **extra}
    _metrics.attach(model, profile_name)  # đo E2E/token/lỗi mỗi lần gọi (tam/llm/metrics.py)
    _rawlog.attach(model, profile_name)  # lưu messages và phản hồi thô mỗi lần gọi thật vào llm_raw.jsonl (tam/llm/rawlog.py)
    logger.info("Tạo LLM profile=%s provider=%s model_id=%s", profile_name, provider, profile.get("model_id"))
    return model


def get_llm_for_role(cfg: Config, role: str) -> BaseChatModel:
    """Tạo chat model cho một vai trò (vd "generation"): tra `llm.roles[role]` ra tên profile rồi gọi get_llm."""
    roles = cfg.llm.roles
    if role not in roles:
        raise ValueError(f"Không có llm.roles.{role}; hiện có: {sorted(roles)}")
    return get_llm(cfg, roles[role])
