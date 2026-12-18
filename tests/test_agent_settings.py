import pytest

from agent.runs import RunLog
from agent.settings import Settings, load_settings, save_settings


def test_defaults_when_nothing_is_saved(tmp_path):
    assert load_settings(tmp_path / "settings.json") == Settings()


def test_saved_settings_come_back(tmp_path):
    path = tmp_path / "settings.json"
    save_settings(Settings(service_level=0.9, extra_cover_days=4, run_at="06:15"), path)
    loaded = load_settings(path)
    assert (loaded.service_level, loaded.extra_cover_days, loaded.hour_minute) == (0.9, 4, (6, 15))


@pytest.mark.parametrize(
    "bad",
    [{"service_level": 0.5}, {"extra_cover_days": 30}, {"urgent_chance": 0.9}, {"run_at": "7am"}],
)
def test_bad_settings_are_refused(tmp_path, bad):
    with pytest.raises(ValueError):
        save_settings(Settings(**bad), tmp_path / "settings.json")


def test_run_log_is_newest_first(tmp_path):
    log = RunLog(tmp_path / "runs.jsonl")
    assert log.latest() is None
    log.add({"id": "a"})
    log.add({"id": "b"})
    assert [r["id"] for r in log.all()] == ["b", "a"]
    assert log.get("a") == {"id": "a"}
    with pytest.raises(KeyError):
        log.get("c")
