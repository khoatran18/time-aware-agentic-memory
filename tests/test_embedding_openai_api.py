"""Provider openai_api: thứ tự, cache theo chuỗi, kiểm số chiều, thiếu key. Không gọi mạng (thay client giả)."""
import types

import pytest

from tam.embedding.providers import openai_api as m


class FakeClient:
    def __init__(self, dim=3):
        self.calls, self.dim = [], dim
        self.embeddings = types.SimpleNamespace(create=self.create)

    def create(self, model, input):
        self.calls.append(list(input))
        data = [types.SimpleNamespace(index=i, embedding=[float(len(t))] + [0.0] * (self.dim - 1)) for i, t in enumerate(input)]
        return types.SimpleNamespace(data=list(reversed(data)))   # trả ngược để thử sắp theo index


def make(tmp_path, monkeypatch, dim=3, batch=2):
    fake = FakeClient(dim)
    monkeypatch.setattr("openai.OpenAI", lambda **kw: fake)
    return m.OpenAIApiDense("x/model", "key", None, 3, batch, str(tmp_path)), fake


def test_order_batch_and_cache(tmp_path, monkeypatch):
    e, fake = make(tmp_path, monkeypatch)
    out = e.embed(["a", "bb", "ccc"])
    assert [v[0] for v in out] == [1.0, 2.0, 3.0]
    assert [len(c) for c in fake.calls] == [2, 1]          # batch_size = 2
    assert e.embed(["bb", "a", "dddd"])[2][0] == 4.0
    assert fake.calls[-1] == ["dddd"]                      # chuỗi đã có thì không gọi lại


def test_dim_mismatch_and_missing_key(tmp_path, monkeypatch):
    e, _ = make(tmp_path, monkeypatch, dim=5)
    with pytest.raises(ValueError, match="dim=3"):
        e.embed(["a"])
    with pytest.raises(ValueError, match="api_key"):
        m.OpenAIApiDense("x", "", None, 3)
