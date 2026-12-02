# Methods

The [seed](fixtures/seed.json) supplies five fictional paths. The runner builds WSGI request environments and passes them through Python's WSGI validator into the application. It captures each status and JSON response, one event per request, and a snapshot of the request counter series. The application runs in process and the replay needs only the Python standard library.

| Case | Frozen result |
| --- | --- |
| Two job IDs | Both return 200 and share one `GET /jobs/{job_id}` series with a count of two. |
| Two unknown paths | Both return 404 and share one `unmatched` series with a count of two. |
| Failing request | Returns 500 with a fixed error body. Its series and event use the failing route template. Across all events and counter output, the raw paths, fake authorization token, query value, and exception detail are absent. |

The router chooses a fixed template or the `unmatched` label. The telemetry recorder receives only the method label, route label, and status. The failing fixture includes its authorization value and encoded query in the actual request environment. Its handler raises the planted exception detail. The replay scans both emitted telemetry streams for the raw values and compares the complete result with [the frozen JSON](fixtures/replay.expected.json).

The metric output is a JSON snapshot. Requests using methods other than GET share the `OTHER` label. This example covers the application's own events and counters. A deployment's proxy, server access log, and telemetry exporters have their own logging behavior.
