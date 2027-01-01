# Getting started

> v1 is in development. This guide describes how v1 is designed to work. The sample API
> already runs. `surge run` checks a scenario and prints its plan, but does not send requests yet.

## 1. Install

Surge needs [uv](https://docs.astral.sh/uv/), which also installs the right Python version.
From the repository root:

```bash
uv sync
```

## 2. Start the sample API

In a second terminal:

```bash
cd sut
uv sync
uv run uvicorn sut.app:app --port 8080
```

Opening http://localhost:8080/api/products should show a list of products.

## 3. Run a test

```bash
uv run surge run examples/scenarios/smoke.yaml
```

Surge shows live progress, then a summary with these figures:

| Figure | Meaning |
|---|---|
| Scheduled | Requests the scenario asked for |
| Sent | Requests Surge actually sent |
| Errors | Responses with status 400 or above, timeouts and failed connections |
| Dropped | Requests skipped because too many were still waiting for a response |
| p50 / p95 / p99 | 50%, 95% or 99% of requests finished within this time |
| Send delay | How late Surge was in sending requests (p99) |

Press `Ctrl-C` to stop early. Results collected so far are still saved.

## 4. Look at past runs

```bash
uv run surge list
uv run surge show 1
```

## 5. Watch an API reach its limit

Restart the sample API with 5 simulated database connections, each busy for 50 ms per request:

```bash
SUT_DB_POOL_SIZE=5 SUT_DB_QUERY_MS=50 uv run uvicorn sut.app:app --port 8080
```

It can now serve at most about 100 requests per second (5 connections ÷ 0.05 seconds). A scenario
that asks for 200 should show throughput levelling off near 100 while latency climbs. Once 200
requests are waiting, Surge starts reporting dropped requests.

Other faults are listed in the [sample API guide](sut/README.md).

## Reading the warnings

| Warning | Meaning | What to do |
|---|---|---|
| **Unreliable: Surge fell behind** | Surge sent requests late, so the figures may reflect Surge and not the API | Lower the rate or use a faster machine |
| **Requests dropped** | The API was too slow to clear its waiting requests | Usually a real finding. Raise `max_in_flight` to queue more |

## Scenario file reference

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Label shown in the run history |
| `base_url` | yes | Address of the API being tested |
| `stages` | yes | The load over time, in order |
| `requests` | yes | The requests to send |
| `timeout` | no | Seconds before a request counts as failed (default 5) |
| `max_in_flight` | no | Most requests waiting for a response at once (default 200) |

**Stages** have a `duration` in seconds and exactly one of:

- `rps`: hold this many requests per second
- `ramp_to`: move steadily from the previous stage's rate to this one (the first stage starts at 0)

**Requests** have a `name`, `method` and `path`, plus optional `weight` (default 1), `headers` and
`json` body. Surge picks requests at random in proportion to their weights.

## Testing other systems

Surge only targets `localhost` by default. Use `--allow-remote` for any other address, and only for
systems you own or have permission to test.
