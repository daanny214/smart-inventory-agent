from functools import cache

from fastapi import APIRouter

from agent.replay import replay
from forecasting.backtest import backtest, read_truth, score

from ..shop import Shop

REPLAY_DAYS = 120


def router(shop: Shop) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["performance"])

    @cache
    def results() -> dict:
        replayed = replay(shop.source, shop.data / "truth", days=REPLAY_DAYS)
        accuracy = score(backtest(shop.source, read_truth(shop.data))).wape
        return {
            "replay": replayed.reset_index().to_dict("records"),
            "replay_days": REPLAY_DAYS,
            "forecast_error": {name: float(value) for name, value in accuracy.items()},
        }

    @r.get("/results")
    def results_endpoint() -> dict:
        return results()

    r.warm = results  # type: ignore[attr-defined]
    return r
