"""How good are the forecasts? Pretend it's an earlier day, forecast the next two weeks, and
compare with what customers really wanted (truth/demand.csv, including customers turned away
when the shelf was empty).

    python -m forecasting.backtest

Scores:
- WAPE: total error as a share of total demand (lower is better; 0.25 = off by 25%)
- bias: over (+) or under (-) forecasting overall
- "best possible" uses the simulator's own expected demand: the error left is pure day-to-day
  chance that no model can predict.
"""

import argparse
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from data_center.generate import DEFAULT_OUT
from sources import DataCenterSource, DataSource

from .forecast import HORIZON_DAYS, forecast
from .models import CalendarPoisson, Model, MovingAverage

MODELS: dict[str, Callable[[], Model]] = {
    "moving_average": MovingAverage,
    "calendar_poisson": CalendarPoisson,
}


def cutoffs(today: date, count: int = 13, every: int = 14, horizon: int = HORIZON_DAYS):
    """The pretend "todays": every two weeks, the last one leaving a full forecast to check."""
    last = today - timedelta(days=horizon)
    return [last - timedelta(days=every * i) for i in reversed(range(count))]


def backtest(
    source: DataSource,
    truth: pd.DataFrame,
    models: dict[str, Callable[[], Model]] = MODELS,
    days: list[date] | None = None,
    horizon: int = HORIZON_DAYS,
) -> pd.DataFrame:
    """Rows: cutoff, model, date, product_id, forecast, actual."""
    actual = truth.set_index(["date", "product_id"])
    results = []
    for cutoff in days or cutoffs(source.today(), horizon=horizon):
        for name, model in models.items():
            predicted = forecast(source, horizon, model, end=cutoff)
            predicted["model"] = name
            predicted["cutoff"] = cutoff
            results.append(predicted)
        best = truth[(truth.date > cutoff) & (truth.date <= cutoff + timedelta(days=horizon))]
        results.append(
            best.assign(model="best_possible", cutoff=cutoff, forecast=best.expected_demand)[
                ["date", "product_id", "forecast", "model", "cutoff"]
            ]
        )
    joined = pd.concat(results, ignore_index=True)
    joined["actual"] = actual.demand.reindex(
        pd.MultiIndex.from_frame(joined[["date", "product_id"]])
    ).to_numpy()
    return joined


def score(results: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    """WAPE and bias per model (and per `by` columns, e.g. category)."""
    keys = ["model", *(by or [])]

    def metrics(group: pd.DataFrame) -> pd.Series:
        demand = group.actual.sum()
        return pd.Series(
            {
                "wape": (group.forecast - group.actual).abs().sum() / demand,
                "bias": (group.forecast - group.actual).sum() / demand,
            }
        )

    return results.groupby(keys)[["forecast", "actual"]].apply(metrics).round(3)


def read_truth(folder: Path = DEFAULT_OUT) -> pd.DataFrame:
    truth = pd.read_csv(folder / "truth" / "demand.csv", parse_dates=["date"])
    truth["date"] = truth.date.dt.date
    return truth


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Score forecasts against true demand.")
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    source = DataCenterSource(args.data)
    results = backtest(source, read_truth(args.data))
    categories = source.products().set_index("product_id").category
    results["category"] = results.product_id.map(categories)

    days = sorted(results.cutoff.unique())
    print(f"{len(days)} two-week forecasts, {days[0]} to {days[-1]}\n")
    print(score(results).to_string(), "\n")
    print(score(results, ["category"]).wape.unstack("model").to_string())


if __name__ == "__main__":
    main()
