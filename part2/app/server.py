"""Plain-text HTTP API for the lab queue."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

from app.queue import join, take


class QueueServer(ThreadingHTTPServer):
    request_queue_size = 256


def serve(host, port, data_dir, *, add=join, remove=take, metrics=None, observe=None):
    """Serve the queue until the process stops."""
    queue_path = None
    if data_dir is not None:
        directory = Path(data_dir)
        directory.mkdir(parents=True, exist_ok=True)
        queue_path = directory / "queue.txt"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body, content_type="text/plain; charset=utf-8"):
            payload = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                self.wfile.write(payload)
            finally:
                if observe is not None:
                    observe(self.command, self.path, status, perf_counter() - self.started)

        def do_GET(self) -> None:
            self.started = perf_counter()
            if self.path == "/health":
                self.reply(200, "ok")
            elif self.path == "/metrics" and metrics is not None:
                body, content_type = metrics()
                self.reply(200, body, content_type)
            else:
                self.reply(404, "not found")

        def do_POST(self) -> None:
            self.started = perf_counter()
            if self.path == "/join":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 65536:
                        raise ValueError("invalid content length")
                    payload = json.loads(self.rfile.read(length))
                    if not isinstance(payload, dict):
                        raise ValueError("expected an object")
                    ticket = add(queue_path, payload.get("name"))
                except ValueError:
                    self.reply(400, "invalid name")
                except OSError:
                    self.reply(503, "unavailable")
                else:
                    self.reply(200, str(ticket))
            elif self.path == "/next":
                try:
                    name = remove(queue_path)
                except LookupError:
                    self.reply(404, "empty")
                except OSError:
                    self.reply(503, "unavailable")
                else:
                    self.reply(200, name)
            else:
                self.reply(404, "not found")

    with QueueServer((host, port), Handler) as server:
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
