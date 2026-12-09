"""Run Dungeon Pal and call the project's existing Python models.

Start: python3 web/server.py
Open:  http://localhost:4150
"""
import argparse
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sys
from pathlib import Path
import traceback
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
# Support both `python3 web/server.py` and `python3 -m web.server`.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from web.web_adapter import InputError, solve_payload
MAX_BODY_BYTES = 1_048_576
ASSETS = {
    "/": ("dungeon-pal.html", "text/html; charset=utf-8"),
    "/dungeon-pal.html": ("dungeon-pal.html", "text/html; charset=utf-8"),
    "/web/index.html": ("index.html", "text/html; charset=utf-8"),
    "/web/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/web/data.js": ("data.js", "text/javascript; charset=utf-8"),
    "/web/large-pools.js": ("large-pools.js", "text/javascript; charset=utf-8"),
    "/web/styles.css": ("styles.css", "text/css; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass  # The browser changed inputs while the request was running.

    def send_json(self, status, value):
        self.send_bytes(status, json.dumps(value, allow_nan=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        route = ASSETS.get(urlsplit(self.path).path)
        if not route:
            self.send_json(404, {"error": "Not found."})
            return
        path, content_type = route
        self.send_bytes(200, (ROOT / path).read_bytes(), content_type)

    do_HEAD = do_GET

    def do_POST(self):
        if urlsplit(self.path).path != "/api/solve":
            self.send_json(404, {"error": "Not found."})
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.send_json(415, {"error": "Send application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                raise InputError("Send a JSON request body.")
            if length > MAX_BODY_BYTES:
                self.send_json(413, {"error": "Request is too large."})
                return
            payload = json.loads(self.rfile.read(length), parse_float=Decimal)
            self.send_json(200, solve_payload(payload))
        except (InputError, ValueError, UnicodeDecodeError) as error:
            self.send_json(400, {"error": str(error)})
        except (MemoryError, RecursionError):
            self.send_json(400, {"error": "The Python solver ran out of resources. Reduce the input size."})
        except Exception:
            traceback.print_exc()
            self.send_json(500, {"error": "The Python solver failed. See the server terminal for details."})


def main():
    parser = argparse.ArgumentParser(description="Dungeon Pal: web UI for the project's Python knapsack solvers")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4150)
    args = parser.parse_args()
    with HTTPServer((args.host, args.port), Handler) as server:
        print(f"Dungeon Pal: http://{args.host}:{server.server_port}", flush=True)
        print("Uses models.dp_traditional.solve; comparisons use all five original Python models.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
