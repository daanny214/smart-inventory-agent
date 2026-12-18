"""Call Gemini over its REST API. No SDK: one HTTPS request, standard library only.

The key comes from GEMINI_API_KEY, in the environment or a .env file (git-ignored). It is never
printed or logged. Without a key, `available()` is False and callers fall back to templates.
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_MODEL = "gemini-3.5-flash-lite"
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiError(Exception):
    pass


def load_env(path: Path = Path(".env")) -> None:
    """Read KEY=VALUE lines from a .env file. Variables already set win."""
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def available() -> bool:
    load_env()
    return bool(os.environ.get("GEMINI_API_KEY"))


def generate(prompt: str, system: str | None = None, timeout: float = 30) -> str:
    """The model's reply to `prompt`. Raises GeminiError on any failure."""
    load_env()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise GeminiError("GEMINI_API_KEY is not set")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    body: dict = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    request = urllib.request.Request(
        URL.format(model=model),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        raise GeminiError(f"Gemini returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError) as error:
        raise GeminiError(f"Couldn't reach Gemini: {error}") from None
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise GeminiError("Gemini returned no text") from None
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise GeminiError("Gemini returned no text")
    return text


STREAM_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
)


def stream(turns: list[dict], system: str | None = None, timeout: float = 60):
    """Yield the reply in pieces as Gemini writes it.

    `turns` is the conversation so far: [{"role": "user" | "model", "text": ...}], ending with
    the user's message. Raises GeminiError on any failure.
    """
    load_env()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise GeminiError("GEMINI_API_KEY is not set")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    body: dict = {
        "contents": [{"role": t["role"], "parts": [{"text": t["text"]}]} for t in turns],
        "generationConfig": {"temperature": 0.6},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    request = urllib.request.Request(
        STREAM_URL.format(model=model),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        raise GeminiError(f"Gemini returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError) as error:
        raise GeminiError(f"Couldn't reach Gemini: {error}") from None
    finished = False
    with response:
        for raw in response:
            line = raw.decode("utf-8").strip()
            if not line.startswith("data:"):
                continue
            try:
                event = json.loads(line[5:])
            except json.JSONDecodeError:
                continue
            if "error" in event:
                message = event["error"].get("message", "unknown error")
                raise GeminiError(f"Gemini stopped part-way: {message}")
            candidate = (event.get("candidates") or [{}])[0]
            parts = candidate.get("content", {}).get("parts", [])
            text = "".join(part.get("text", "") for part in parts)
            if text:
                yield text
            if candidate.get("finishReason"):
                if candidate["finishReason"] not in ("STOP", "MAX_TOKENS"):
                    raise GeminiError(f"Gemini stopped: {candidate['finishReason']}")
                finished = True
    if not finished:
        raise GeminiError("Gemini's answer was cut off")
