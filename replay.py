"""Run the fictional WSGI requests and compare the emitted telemetry."""

from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from service import Telemetry, make_application


def send_request(application, request):
    environ = {
        "REQUEST_METHOD": "GET",
        "SCRIPT_NAME": "",
        "PATH_INFO": request["path"],
        "QUERY_STRING": urlencode(request.get("query", {})),
    }
    if "authorization" in request:
        environ["HTTP_AUTHORIZATION"] = request["authorization"]
    setup_testing_defaults(environ)
    status_lines = []
    chunks = []

    def start_response(status, headers, exc_info=None):
        status_lines.append(int(status.split(" ", 1)[0]))
        return chunks.append

    response = application(environ, start_response)
    try:
        chunks.extend(response)
    finally:
        response.close()
    (status,) = status_lines
    body = json.loads(b"".join(chunks))
    return {"case": request["case"], "status": status, "body": body}


def replay(seed):
    requests = seed["requests"]
    failure = requests[-1]
    if failure["case"] != "failed_job":
        raise ValueError("Expected the frozen failure fixture")
    events = StringIO()
    telemetry = Telemetry(events)
    application = validator(make_application(telemetry, seed["failure_detail"]))
    responses = [send_request(application, request) for request in requests]
    event_output = events.getvalue()
    metric_output = telemetry.metrics_json()
    combined = event_output + metric_output

    return {
        "schema_version": 1,
        "fixture_id": seed["fixture_id"],
        "synthetic_fixture": True,
        "responses": responses,
        "metrics": json.loads(metric_output),
        "events": [json.loads(line) for line in event_output.splitlines()],
        "privacy": {
            "raw_paths_omitted": all(request["path"] not in combined for request in requests),
            "authorization_omitted": failure["authorization"] not in combined
            and failure["authorization"].removeprefix("Bearer ") not in combined,
            "query_value_omitted": all(value not in combined for value in failure["query"].values()),
            "exception_message_omitted": seed["failure_detail"] not in combined,
        },
    }


def main():
    fixtures = ROOT / "fixtures"
    seed = json.loads((fixtures / "seed.json").read_text(encoding="utf-8"))
    expected = json.loads((fixtures / "replay.expected.json").read_text(encoding="utf-8"))
    if seed["schema_version"] != 1 or seed["synthetic_fixture"] is not True:
        raise ValueError("Expected the frozen fictional request seed")
    observed = replay(seed)
    print(json.dumps(observed, indent=2))
    if observed != expected:
        print("Observed results differ from the frozen expectations.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
