import io
import json
import urllib.error

import pytest

from llm import gemini


def test_env_file_is_read_but_never_overrides(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# comment\nGEMINI_API_KEY='from-file'\nGEMINI_MODEL=m\n")
    monkeypatch.setenv("GEMINI_MODEL", "already-set")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    gemini.load_env(env)
    assert gemini.os.environ["GEMINI_API_KEY"] == "from-file"
    assert gemini.os.environ["GEMINI_MODEL"] == "already-set"


@pytest.fixture
def keyed(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # no stray .env
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_generate_sends_the_key_in_a_header_and_returns_text(keyed, monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["key"] = request.headers["X-goog-api-key"]
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data)
        reply = {"candidates": [{"content": {"parts": [{"text": "Hello "}, {"text": "there"}]}}]}
        return _Response(json.dumps(reply).encode())

    monkeypatch.setattr(gemini.urllib.request, "urlopen", fake_urlopen)
    assert gemini.generate("hi", system="be brief") == "Hello there"
    assert seen["key"] == "test-key"
    assert "test-key" not in seen["url"]
    assert seen["body"]["systemInstruction"]["parts"][0]["text"] == "be brief"


def test_http_errors_hide_the_key(keyed, monkeypatch):
    def fail(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 429, "busy", {}, None)

    monkeypatch.setattr(gemini.urllib.request, "urlopen", fail)
    with pytest.raises(gemini.GeminiError, match="HTTP 429") as error:
        gemini.generate("hi")
    assert "test-key" not in str(error.value)


def test_no_key_means_not_available(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert not gemini.available()
    with pytest.raises(gemini.GeminiError):
        gemini.generate("hi")


def test_stream_yields_pieces_and_sends_the_whole_conversation(keyed, monkeypatch):
    seen = {}
    events = [
        {"candidates": [{"content": {"parts": [{"text": "Hello "}]}}]},
        {"candidates": [{"content": {"parts": [{"text": "there"}]}, "finishReason": "STOP"}]},
    ]
    payload = "".join(f"data: {json.dumps(e)}\n\n" for e in events).encode()

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data)
        return _Response(payload)

    monkeypatch.setattr(gemini.urllib.request, "urlopen", fake_urlopen)
    turns = [
        {"role": "user", "text": "hi"},
        {"role": "model", "text": "yes?"},
        {"role": "user", "text": "ok"},
    ]
    assert "".join(gemini.stream(turns, system="be brief")) == "Hello there"
    assert "alt=sse" in seen["url"] and "test-key" not in seen["url"]
    assert [c["role"] for c in seen["body"]["contents"]] == ["user", "model", "user"]


def test_stream_raises_when_gemini_stops_part_way(keyed, monkeypatch):
    events = [
        {"candidates": [{"content": {"parts": [{"text": "My apologies, I"}]}}]},
        {"error": {"code": 503, "message": "The model is overloaded."}},
    ]
    payload = "".join(f"data: {json.dumps(e)}\n\n" for e in events).encode()
    monkeypatch.setattr(
        gemini.urllib.request, "urlopen", lambda request, timeout: _Response(payload)
    )
    with pytest.raises(gemini.GeminiError, match="overloaded"):
        list(gemini.stream([{"role": "user", "text": "hi"}]))
    cut = "".join(f"data: {json.dumps(e)}\n\n" for e in events[:1]).encode()
    monkeypatch.setattr(gemini.urllib.request, "urlopen", lambda request, timeout: _Response(cut))
    with pytest.raises(gemini.GeminiError, match="cut off"):
        list(gemini.stream([{"role": "user", "text": "hi"}]))
