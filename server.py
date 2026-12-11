"""server.py - the error interface (Python standard library only).

    python server.py          then open http://localhost:8000
"""
import json, os, sys, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from api import compile_source, grammar_info

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "samples")


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "ui", "index.html"), "rb") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif self.path.startswith("/static/"):
            self.static(self.path.split("?")[0][len("/static/"):])
        elif self.path == "/api/grammar":
            self.send(200, json.dumps(grammar_info()), "application/json; charset=utf-8")
        elif self.path == "/api/samples":
            files = sorted(n for n in os.listdir(SAMPLES) if n.endswith(".yl"))
            data = [{"name": n, "source": open(os.path.join(SAMPLES, n), encoding="utf-8").read()} for n in files]
            self.send(200, json.dumps(data), "application/json; charset=utf-8")
        else:
            self.send(404, "not found", "text/plain")

    def static(self, rel):
        base = os.path.join(HERE, "ui", "static")
        full = os.path.normpath(os.path.join(base, rel))
        if not full.startswith(base + os.sep) or not os.path.isfile(full):
            return self.send(404, "not found", "text/plain")
        types = {".mp4": "video/mp4", ".woff2": "font/woff2", ".css": "text/css; charset=utf-8"}
        size = os.path.getsize(full)
        start, end = 0, size - 1
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):                 # the browser asks for a piece of the video
            a, _, b = rng[6:].split(",")[0].partition("-")
            start = int(a) if a else max(0, size - int(b))
            end = min(int(b), size - 1) if a and b else end
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", types.get(os.path.splitext(full)[1], "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass                                     # the browser stopped the download, that is fine

    def do_POST(self):
        if self.path != "/api/compile":
            return self.send(404, "not found", "text/plain")
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            res = compile_source(req.get("source", ""), req.get("table", "hash"), int(req.get("hash_size", 7)))
            self.send(200, json.dumps(res), "application/json; charset=utf-8")
        except Exception as e:                       # show the problem in the page, not a traceback
            self.send(500, json.dumps({"error": f"{type(e).__name__}: {e}"}), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)     # this computer only
    print(f"Yalla interface running at http://localhost:{port}   (Ctrl+C to stop)")
    try:
        webbrowser.open(f"http://localhost:{port}")
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
