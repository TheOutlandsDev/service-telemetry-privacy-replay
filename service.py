"""A fictional WSGI service with structured request telemetry."""

from collections import Counter
from http import HTTPStatus
import json
import re
from threading import Lock


def read_job():
    return {"state": "found"}


class Telemetry:
    """Log one event and increment one counter per completed request."""

    def __init__(self, event_stream):
        self._event_stream = event_stream
        self._counts = Counter()
        self._lock = Lock()

    def record(self, method, route, status):
        event = {"event": "request_finished", "method": method, "route": route, "status": status}
        with self._lock:
            self._event_stream.write(json.dumps(event) + "\n")
            self._counts[method, route, status] += 1

    def metrics_json(self):
        with self._lock:
            counts = sorted(self._counts.items())
        return json.dumps({
            "name": "service_requests_total",
            "series": [
                {"method": method, "route": route, "status": status, "count": count}
                for (method, route, status), count in counts
            ],
        })


def make_application(telemetry, fictional_failure_detail):
    def fail_job():
        raise RuntimeError(fictional_failure_detail)

    routes = (
        (re.compile(r"/jobs/[0-9]+"), "/jobs/{job_id}", read_job),
        (re.compile(r"/jobs/[0-9]+/fail"), "/jobs/{job_id}/fail", fail_job),
    )

    def application(environ, start_response):
        path = environ["PATH_INFO"]
        method = "GET" if environ["REQUEST_METHOD"] == "GET" else "OTHER"
        route, handler = next(
            ((template, view) for pattern, template, view in routes if pattern.fullmatch(path)),
            ("unmatched", None),
        )
        if handler is None:
            status, body = HTTPStatus.NOT_FOUND, {"error": "not_found"}
        elif method != "GET":
            status, body = HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method_not_allowed"}
        else:
            try:
                body = handler()
                status = HTTPStatus.OK
            except Exception:
                status, body = HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "handler_error"}

        telemetry.record(method, route, status.value)
        payload = json.dumps(body).encode("utf-8")
        headers = [("Content-Type", "application/json"), ("Content-Length", str(len(payload)))]
        if status == HTTPStatus.METHOD_NOT_ALLOWED:
            headers.append(("Allow", "GET"))
        start_response(f"{status.value} {status.phrase}", headers)
        return [payload]

    return application
