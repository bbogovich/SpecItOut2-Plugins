"""{{name}} service: configuration from the environment, JSON logs, /health, clean shutdown (policy impl-headless)."""
import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("{{env}}_PORT", "8080"))


def log(event: str, **kw) -> None:
    print(json.dumps({"ts": time.time(), "event": event, **kw}), file=sys.stderr, flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = json.dumps({"status": "ok"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def log_message(self, fmt, *args):
        log("http", line=fmt % args)


def serve(port: int = PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> int:
    srv = serve()
    signal.signal(signal.SIGTERM, lambda *_: srv.shutdown())
    log("start", port=PORT)
    srv.serve_forever()
    log("stop")
    return 0


if __name__ == "__main__":
    sys.exit(main())
