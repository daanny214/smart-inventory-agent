"""The app's API, the daily schedule, and the built web page.

python -m api        # http://127.0.0.1:8000
"""

import threading
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from data_center.generate import DEFAULT_OUT

from .routes import agent, chat, orders, products, results, sales, stock, suppliers
from .shop import Shop

DIST = Path(__file__).parent.parent / "web" / "dist"
NOT_BUILT = (
    "<!doctype html><title>App not built</title>"
    "<p>Build the app first: <code>cd web && pnpm install && pnpm build</code></p>"
)
JOB = "morning-plan"


def create_app(
    data: Path = DEFAULT_OUT,
    state: Path = Path("state"),
    schedule: bool = True,
    stream=None,
    now=date.today,
) -> FastAPI:
    shop = Shop(data, state, now=now)
    scheduler = BackgroundScheduler()

    def plan_on_schedule(settings) -> None:
        hour, minute = settings.hour_minute
        scheduler.add_job(
            shop.run,
            "cron",
            hour=hour,
            minute=minute,
            args=["daily schedule"],
            id=JOB,
            replace_existing=True,
        )

    def next_run() -> str | None:
        job = scheduler.get_job(JOB) if scheduler.running else None
        return (
            job.next_run_time.isoformat(timespec="minutes") if job and job.next_run_time else None
        )

    performance = results.router(shop)

    def warm() -> None:
        """Do the slow work (forecasts, Gemini messages, the replay) before anyone asks."""
        shop.ensure_planned()
        performance.warm()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if schedule:
            plan_on_schedule(shop.settings)
            shop.on_settings.append(plan_on_schedule)
            scheduler.start()
            threading.Thread(target=warm, daemon=True).start()
        yield
        if scheduler.running:
            scheduler.shutdown(wait=False)

    app = FastAPI(title="Smart Inventory Agent", docs_url="/api/docs", lifespan=lifespan)
    app.state.shop = shop
    for r in (
        stock.router(shop),
        orders.router(shop),
        suppliers.router(shop),
        agent.router(shop, next_run),
        chat.router(shop, stream),
        products.router(shop),
        sales.router(shop),
        performance,
    ):
        app.include_router(r)

    if (DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False, response_model=None)
    def page(path: str) -> FileResponse | HTMLResponse:
        """Every non-API path is the app; the browser picks the page from the URL."""
        index = DIST / "index.html"
        if path.startswith("api/"):
            return HTMLResponse("Not found", status_code=404)
        return FileResponse(index) if index.exists() else HTMLResponse(NOT_BUILT, status_code=503)

    return app
