"""Make today's plan, or run every morning.

python -m agent                    # today's plan, saved to plans/<day>.json
python -m agent --every-day 07:00  # keep running and plan every morning at 7
"""

import argparse
import contextlib
import json
from pathlib import Path

from data_center.generate import DEFAULT_OUT
from sources import DataCenterSource

from .brief import write_brief
from .plan import make_plan, render

PLANS = Path("plans")


def run_once(data: Path, plans: Path = PLANS) -> None:
    plan = make_plan(DataCenterSource(data))
    plans.mkdir(exist_ok=True)
    path = plans / f"{plan.day}.json"
    path.write_text(json.dumps(plan.to_dict(), indent=2, default=str))
    brief, source = write_brief(plan)
    print(f"{brief}\n({source})\n")
    print(render(plan))
    print(f"\nSaved to {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="The agent's morning plan.")
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--every-day", metavar="HH:MM", help="run every day at this time")
    args = parser.parse_args(argv)

    if not args.every_day:
        run_once(args.data)
        return

    from apscheduler.schedulers.blocking import BlockingScheduler

    hour, minute = (int(part) for part in args.every_day.split(":"))
    scheduler = BlockingScheduler()
    scheduler.add_job(run_once, "cron", hour=hour, minute=minute, args=[args.data])
    print(f"Planning every day at {args.every_day}. Ctrl+C to stop.")
    with contextlib.suppress(KeyboardInterrupt):
        scheduler.start()


if __name__ == "__main__":
    main()
