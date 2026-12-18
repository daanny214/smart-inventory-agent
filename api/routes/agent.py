import os
from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agent.settings import Settings
from llm import gemini

from ..shop import Shop


class SettingsBody(BaseModel):
    service_level: float
    extra_cover_days: int
    urgent_chance: float
    run_at: str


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

    return r
