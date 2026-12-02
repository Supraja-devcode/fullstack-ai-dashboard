"""Backend for the AI Dashboard (sample project, stdlib only).

Serves the static frontend from ./static and a JSON API:
  GET /api/health         -> {"status": "ok"}
  GET /api/stats          -> dashboard aggregates (cached 60s)
  GET /api/conversations  -> conversations with user + message count (cached 30s)
  GET /api/usage          -> messages per day (cached 60s)

Data flow: frontend -> API -> cache (Redis if REDIS_URL is set, else
in-memory TTL) -> SQLite database. Run: python3 seed.py && python3 backend.py
"""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from cache import cached, get_cache
from db import DB_PATH, connect, get_conversations, get_daily_usage, get_stats

CACHE = get_cache()
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def _json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _query(self, key):
        with connect(DB_PATH) as conn:
            if key == "stats":
                return get_stats(conn)
            if key == "conversations":
                return get_conversations(conn)
            if key == "usage":
                return get_daily_usage(conn)
        raise KeyError(key)

    def do_GET(self):
        if self.path == "/api/health":
            return self._json({"status": "ok", "db": DB_PATH})
        if self.path in ("/api/stats", "/api/conversations", "/api/usage"):
            key = self.path.removeprefix("/api/")
            value, was_cached = cached(CACHE, f"dashboard:{key}", 60,
                                       lambda: self._query(key))
            payload = dict(value) if isinstance(value, dict) else value
            if isinstance(payload, dict):
                payload = {**payload, "cached": was_cached}
            return self._json(payload)
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, *args):  # keep the console clean
        pass


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"AI Dashboard (sample) at http://127.0.0.1:{port}")
    print("API: /api/health, /api/stats, /api/conversations, /api/usage")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
