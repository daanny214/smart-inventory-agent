import os
from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agent.ask import ask, facts
from agent.settings import Settings
from llm import gemini

from ..shop import Shop
from .orders import order_json
from .stock import shop_name


class SettingsBody(BaseModel):
    service_level: float
    extra_cover_days: int
    urgent_chance: float
    run_at: str


class Message(BaseModel):
    role: str
    text: str


class Question(BaseModel):
    question: str
    history: list[Message] = []


def router(shop: Shop, next_run) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["agent"])

    @r.get("/agent")
    def status() -> dict:
        latest = shop.runs.latest()
        return {
            "settings": asdict(shop.settings),
            "defaults": asdict(Settings()),
            "next_run": next_run(),
            "last_run": {k: v for k, v in latest.items() if k != "plan"} if latest else None,
            "gemini": {
                "available": gemini.available(),
                "model": os.environ.get("GEMINI_MODEL", gemini.DEFAULT_MODEL),
            },
        }

    @r.put("/agent/settings")
    def update(body: SettingsBody) -> dict:
        settings = Settings(**body.model_dump())
        problems = settings.problems()
        if problems:
            raise HTTPException(422, " ".join(problems))
        shop.update_settings(settings)
        return status()

    @r.post("/agent/run")
    def run_now() -> dict:
        return {k: v for k, v in shop.run("run by the owner").items() if k != "plan"}

    @r.get("/runs")
    def runs() -> list[dict]:
        return [{k: v for k, v in run.items() if k != "plan"} for run in shop.runs.all()]

    @r.get("/runs/{run_id}")
    def run(run_id: str) -> dict:
        try:
            return shop.runs.get(run_id)
        except KeyError:
            raise HTTPException(404, f"No run {run_id}") from None

    @r.post("/ask")
    def ask_agent(body: Question) -> dict:
        question = body.question.strip()
        if not question:
            raise HTTPException(422, "Ask a question.")
        if not gemini.available():
            raise HTTPException(503, "Asking needs a Gemini key. Add GEMINI_API_KEY to .env.")
        snap = shop.snapshot
        names = snap.suppliers["name"]
        stock = [
            {**row, "supplier": names[snap.products.loc[row["product_id"], "supplier_id"]]}
            for row in snap.stock
        ]
        suppliers = snap.suppliers.reset_index().to_dict("records")
        text = facts(
            shop_name(),
            snap.today,
            stock,
            [order_json(po) for po in shop.todays_orders()],
            snap.prices,
            suppliers,
        )
        history = [m.model_dump() for m in body.history]
        try:
            return ask(question, history, text, shop_name())
        except gemini.GeminiError as error:
            raise HTTPException(502, f"Gemini couldn't answer: {error}") from None

    return r
