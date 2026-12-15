"""Small HTTP service with Prometheus instrumentation."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("http_requests_total", "HTTP requests", ["endpoint", "status"])
DURATION = Histogram("http_request_duration_seconds", "HTTP response time", ["endpoint"])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start = time.perf_counter()
        path = urlsplit(self.path).path
        endpoint = path if path in {"/health", "/api/hello", "/metrics"} else "other"
        status = 200
        if path == "/health":
            body = json.dumps({"status": "ok"}).encode()
            content_type = "application/json"
        elif path == "/api/hello":
            body = json.dumps({"message": "Hello, DevOps!"}).encode()
            content_type = "application/json"
        elif path == "/metrics":
            body = generate_latest()
            content_type = CONTENT_TYPE_LATEST
        else:
            status = 404
            body = json.dumps({"error": "not found"}).encode()
            content_type = "application/json"
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        finally:
            REQUESTS.labels(endpoint=endpoint, status=str(status)).inc()
            DURATION.labels(endpoint=endpoint).observe(time.perf_counter() - start)


def main():
    port = int(os.environ.get("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
