"""The owner's choices for how the agent orders, saved between runs."""

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .policy import EXTRA_COVER_DAYS, SERVICE_LEVEL, URGENT_CHANCE

DEFAULT_PATH = Path("state/settings.json")
_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass
class Settings:
    service_level: float = SERVICE_LEVEL  # chance a shelf doesn't run dry before the next order
    extra_cover_days: int = EXTRA_COVER_DAYS  # stock bought beyond the next delivery
    urgent_chance: float = URGENT_CHANCE  # chance of running out that makes an item urgent
    run_at: str = "07:00"  # when the agent plans each morning

    def problems(self) -> list[str]:
        out = []
        if not 0.8 <= self.service_level <= 0.99:
            out.append("Service level must be between 80% and 99%.")
        if not 0 <= self.extra_cover_days <= 21:
            out.append("Extra days of cover must be between 0 and 21.")
        if not 0.05 <= self.urgent_chance <= 0.5:
            out.append("Urgent chance must be between 5% and 50%.")
        if not _TIME.match(self.run_at):
            out.append("Run time must look like 07:00.")
        return out

    @property
    def hour_minute(self) -> tuple[int, int]:
        hour, minute = self.run_at.split(":")
        return int(hour), int(minute)


def load_settings(path: Path = DEFAULT_PATH) -> Settings:
    if not path.exists():
        return Settings()
    saved = json.loads(path.read_text())
    known = {k: v for k, v in saved.items() if k in Settings.__dataclass_fields__}
    return Settings(**known)


def save_settings(settings: Settings, path: Path = DEFAULT_PATH) -> None:
    problems = settings.problems()
    if problems:
        raise ValueError(" ".join(problems))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(settings), indent=2))
