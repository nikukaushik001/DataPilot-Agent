"""Lightweight HTTP server serving the frontend/ and /api/* endpoints."""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from agent import run_agent
from tools import make_sample, parse_csv

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"

env_file = Path(__file__).resolve().parent / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

STATE = {
    "dataset": {**parse_csv(make_sample()), "name": "Sample sales data"},
    "history": [],
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def _json(self, code: int, body: dict):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/dataset":
            ds = STATE["dataset"]
            return self._json(200, {"name": ds["name"], "cols": ds["cols"], "rows": ds["rows"]})
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        if self.path == "/api/reset":
            STATE["history"] = []
            return self._json(200, {"ok": True})

        if self.path == "/api/load":
            try:
                text = body.get("csv") or make_sample()
                name = body.get("name") or "Sample sales data"
                STATE["dataset"] = {**parse_csv(text), "name": name}
                STATE["history"] = []
                ds = STATE["dataset"]
                return self._json(200, {"name": ds["name"], "cols": ds["cols"], "rows": ds["rows"]})
            except Exception as e:
                return self._json(400, {"error": str(e)})

        if self.path == "/api/ask":
            q = (body.get("question") or "").strip()
            api_key = os.environ.get("GROQ_API_KEY") or body.get("api_key") or ""
            if not q:
                return self._json(400, {"error": "Question is required."})
            if not api_key:
                return self._json(401, {"error": "GROQ_API_KEY missing. Set env var or pass api_key."})
            try:
                result = run_agent(q, STATE["dataset"], STATE["history"], api_key)
                return self._json(200, result)
            except Exception as e:
                return self._json(500, {"error": str(e)})

        return self._json(404, {"error": "Not found"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"DataPilot running at http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
