# Service Telemetry Privacy Replay

Run five fictional HTTP requests through a small WSGI application. Two job IDs share one metric series, two unknown paths share one fallback label, and a failing request produces a 500 response without exposing its planted values in telemetry.

## Run the seeded replay

Use Python 3.12 from this directory.

```sh
python3.12 -I -B replay.py
```

The standard-library runner calls the application in process, prints the observed JSON, and exits zero when it matches the [frozen result](fixtures/replay.expected.json). See the [methods](METHODS.md) for how the requests, events, and counters are checked.
