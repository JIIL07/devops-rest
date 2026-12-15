"""Bounded local HTTP load test using the Python standard library."""
import argparse
import concurrent.futures
import json
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--duration", type=int, default=20)
    parser.add_argument("--rate", type=int, default=10, help="requests per second")
    parser.add_argument("--output", default="load/results.json")
    args = parser.parse_args()
    if urlsplit(args.url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("The load test only accepts localhost addresses")
    if not 1 <= args.duration <= 300 or not 1 <= args.rate <= 100:
        parser.error("duration must be 1..300 seconds and rate 1..100 requests/s")

    def request(index):
        path = "/health" if index % 2 == 0 else "/api/hello"
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(args.url.rstrip("/") + path, timeout=5) as response:
                status = str(response.status)
                response.read()
        except urllib.error.HTTPError as error:
            status = str(error.code)
        except (urllib.error.URLError, TimeoutError, OSError):
            status = "connection_error"
        return status, (time.perf_counter() - start) * 1000

    started_at = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    futures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        for i in range(args.duration * args.rate):
            delay = start + i / args.rate - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            futures.append(pool.submit(request, i))
        results = [future.result() for future in futures]
    times = sorted(duration for _, duration in results)
    statuses = Counter(status for status, _ in results)
    output = {
        "started_at_utc": started_at, "url": args.url,
        "scenario": ["GET /health", "GET /api/hello"],
        "duration_seconds_configured": args.duration,
        "duration_seconds_actual": round(time.monotonic() - start, 3),
        "target_requests_per_second": args.rate, "requests": len(results),
        "status_counts": dict(statuses),
        "errors": sum(count for status, count in statuses.items() if not status.startswith("2")),
        "response_ms_mean": round(sum(times) / len(times), 3),
        "response_ms_p95": round(times[max(0, (len(times) * 95 + 99) // 100 - 1)], 3),
        "response_ms_max": round(times[-1], 3),
    }
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
