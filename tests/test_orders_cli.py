import pytest

from data_center.generate import main as generate
from orders.__main__ import main


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    data = tmp_path / "data"
    generate(["--end", "2026-12-17", "--days", "150", "--out", str(data)])
    base = ["--data", str(data), "--book", str(tmp_path / "orders.json")]
    return lambda *args: main([*base, *args])


def test_draft_approve_send(desk, capsys):
    desk("draft")
    out = capsys.readouterr().out
    number = next(word for word in out.split() if word.startswith("PO-"))

    desk("show", number)
    assert "Message (template (no Gemini key)):" in capsys.readouterr().out

    desk("approve", number)
    desk("send", number)
    assert "Paste this to" in capsys.readouterr().out

    desk("list")
    assert "sent" in capsys.readouterr().out


def test_cannot_send_a_draft(desk, capsys):
    desk("draft")
    number = next(w for w in capsys.readouterr().out.split() if w.startswith("PO-"))
    with pytest.raises(SystemExit) as stop:
        desk("send", number)
    assert stop.value.code == 1
    assert "can't become sent" in capsys.readouterr().err
