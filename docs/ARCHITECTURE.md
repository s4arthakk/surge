# Architecture

Surge v1 is a single Python program. It reads a scenario, sends requests on a schedule, calculates
the results and saves them to a local SQLite file.

```
 scenario.yaml
      │
      ▼
 ┌──────────┐    ┌──────────┐  HTTP   ┌─────────────────┐
 │ Scenario │───▶│   Load   │────────▶│ API being tested│
 │  loader  │    │  engine  │◀────────│                 │
 └──────────┘    └────┬─────┘         └─────────────────┘
                      │ one result per request
                      ▼
                 ┌──────────┐    ┌──────────────┐
                 │  Stats   │───▶│ Live display │
                 └────┬─────┘    └──────────────┘
                      ▼
                 ┌──────────┐
                 │  SQLite  │◀─── surge list / surge show
                 └──────────┘
```

## Modules

| Module | Responsibility |
|---|---|
| `cli.py` | The `run`, `list` and `show` commands |
| `scenario.py` | Loads and validates the YAML file |
| `load.py` | Decides when each request is due and sends it |
| `stats.py` | Calculates totals, percentiles and the reliability check |
| `display.py` | Live progress and the final summary |
| `storage.py` | Saves and reads runs |

`load.py` takes a list of due times and returns results. It does not print or save anything, so
later versions can run the same engine inside several workers.

## Load engine

The stages determine a due time for every request. At 50 requests per second, one is due every
20 ms. For each due time, the engine waits until that moment and starts the request as a separate
asyncio task. It does not wait for the response before moving on.

Each request produces one result: its name, due time, actual send time, finish time and outcome
(a status code, a timeout or a connection error). Two measurements come from it:

```
send delay = actual send time − due time      how far behind Surge is
latency    = finish time − due time           what a user would have experienced
```

**Limit on waiting requests.** If the API stops responding, unfinished requests would pile up until
the machine ran out of connections. Once `max_in_flight` requests are waiting, the engine skips new
ones and counts them as dropped. Dropped requests are reported separately from errors and from
Surge's own delays, because each points to a different cause.

## Statistics

Results are kept in memory during a run, so percentiles are calculated exactly from the full set of
latencies. They are reported for the whole run, for each second and for each named request.

A run is marked **unreliable** when the p99 send delay is above 50 ms. This starting value
allows for normal timing variation in Python and can be adjusted as measurements are gathered.

## Storage

Runs are saved in `.surge/runs.db` in the directory where Surge is run.

| Table | One row per | Contents |
|---|---|---|
| `runs` | run | Name, target, scenario text, start time, status, totals, error counts by type, percentiles, send delay, reliability |
| `run_seconds` | second of a run | Scheduled, sent, successful, failed and dropped counts; percentiles; send delay |
| `run_requests` | named request in a run | Counts and percentiles |

The per-second table holds what a future dashboard needs to draw charts.

## Sample API

`sut/` contains a small FastAPI shop ("system under test") that runs as a separate process. Its
faults are controlled by environment variables, so a test can have a known expected result.

## Limits

- In v1, all load comes from one process on one machine, which caps the achievable rate. The
  reliability check shows when that cap is reached. Versions 2 to 4 raise it.
- Running Surge and the API on the same machine means they compete for the same processor.
- Only HTTP requests are supported, and each one is independent. A response value cannot be used in
  a later request.
- Surge has no user accounts or hosted service.

## Road to distributed load

The versions after v1 raise the maximum rate by adding workers. The scenario format, the load
engine and the measurements stay the same.

```
 v1   surge ──▶ API

 v2   surge ──┬─▶ worker process ──┐
              └─▶ worker process ──┴─▶ API          one machine

 v3   surge ──▶ coordinator ◀──HTTP──┬── worker ──┐
                                     └── worker ──┴─▶ API    many machines

 v4   as v3, and the coordinator starts more workers when they fall behind
```

### v2: several processes

`surge run --workers 4` starts four processes, so the load can use more than one processor core.

**Splitting the load.** Every worker knows the full schedule and takes its own share: with four
workers, the first sends requests 1, 5, 9 and so on, and the second sends 2, 6, 10. Together they
send the original schedule, and no messages are needed while they run.

**Combining results.** Workers return individual results, not percentiles, because percentiles
cannot be averaged. The main process calculates the final figures from the full set.

### v3: several machines

A FastAPI **coordinator** replaces the main process, and workers connect to it over HTTP. They
register, ask for work, and send back results in batches. Workers can run on separate machines or in
containers.

Clocks differ between machines, so the coordinator tells workers to start "in 5 seconds" instead of
at a clock time. Each worker then measures with its own clock. If a worker disappears during a run,
the run is marked incomplete.

### v4: autoscaling

The coordinator watches send delay. When workers stay behind schedule, it starts another worker
container, up to a configured maximum.

A changing number of workers means shares can no longer be fixed for the whole run. The coordinator
hands out the schedule in short time slices instead, each divided among the workers available at
that point. If the maximum is reached and workers are still behind, the run is marked unreliable, as
in v1.

## Other planned extensions

- **v5, CI support:** scenarios gain limits such as a maximum p99, `surge run` exits with a failure
  code when a limit is broken, and `surge compare` shows the difference between two runs.
- **v6, web dashboard:** `surge ui` starts a local FastAPI server that reads the same SQLite file
  and charts saved runs.
