"""FastAPI port of the same dashboard API (sample project).

Same endpoints as backend.py, written with FastAPI — the production-style
version. Requires: pip install -r requirements.txt, then:
    uvicorn app_fastapi:app --port 8000
"""
import os

from cache import cached, get_cache
from db import DB_PATH, connect, get_conversations, get_daily_usage, get_stats

try:
    from fastapi import FastAPI
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Run: pip install -r requirements.txt") from exc

app = FastAPI(title="AI Dashboard (Sample)")
CACHE = get_cache()


@app.get("/api/health")
def health():
    return {"status": "ok", "db": DB_PATH}


@app.get("/api/stats")
def stats():
    with connect(DB_PATH) as conn:
        value, was_cached = cached(CACHE, "dashboard:stats", 60,
                                   lambda: get_stats(conn))
    return {**value, "cached": was_cached}


@app.get("/api/conversations")
def conversations():
    with connect(DB_PATH) as conn:
        value, was_cached = cached(CACHE, "dashboard:conversations", 30,
                                   lambda: get_conversations(conn))
    return {"conversations": value, "cached": was_cached}


@app.get("/api/usage")
def usage():
    with connect(DB_PATH) as conn:
        value, was_cached = cached(CACHE, "dashboard:usage", 60,
                                   lambda: get_daily_usage(conn))
    return {"usage": value, "cached": was_cached}
