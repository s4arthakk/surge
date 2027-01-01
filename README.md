# Surge

**A command-line load-testing tool that tells you when not to trust its results.**

Surge sends HTTP requests to an API at a rate you choose, measures how the API copes, and reports
latency, errors and throughput. It also measures itself. If Surge could not keep up with the rate
you asked for, it says so instead of blaming the API.

> **Status:** v1 is in development. The documentation describes the v1 design. So far,
> `surge run` checks a scenario and prints its plan, but does not send requests yet.

## Why Surge

A load-testing tool can run out of capacity before the API does. When that happens the report
shows low throughput, and it looks as if the API is the limit. Surge avoids this in three ways:

- **It sends on a schedule.** A slow response does not delay the next request, just as real users
  do not wait for each other.
- **It counts waiting time.** Latency is measured from when a request was *due*, so delays
  are never hidden.
- **It checks itself.** Surge records how late each request was sent and marks the run unreliable
  if it fell behind.

## Example

Describe the test in YAML:

```yaml
name: browse-and-buy
base_url: http://localhost:8080

stages:
  - { duration: 10, ramp_to: 50 }   # climb from 0 to 50 requests per second
  - { duration: 30, rps: 50 }       # stay there for 30 seconds

requests:
  - { name: browse, method: GET, path: /api/products, weight: 70 }
  - { name: create-cart, method: POST, path: /api/cart, weight: 30 }
```

Run it:

```bash
surge run scenario.yaml
```

Surge shows live progress, prints a summary and saves the run.

| Command | What it does |
|---|---|
| `surge run <file>` | Runs a scenario and saves the result |
| `surge list` | Lists saved runs |
| `surge show <id>` | Shows the full result of a saved run |

## Built with

Python 3.13, asyncio, aiohttp, Typer, Rich, Pydantic and SQLite. There are no servers to set up.

The repository also includes a [sample API](sut/README.md) with faults that can be switched on,
such as slow responses, errors or a small connection pool. It gives Surge something safe to test.

## Roadmap

Surge starts as a single program and grows into a distributed load tester one step at a time.

| Version | Focus |
|---|---|
| **v1** (in development) | Command-line tool: run scenarios, see live progress, keep a history |
| **v2** | Several worker processes on one machine, sharing the load |
| **v3** | Distributed workers on several machines or containers, managed by a coordinator |
| **v4** | Autoscaling: Surge adds workers when it cannot keep up |
| **v5** | CI support: pass/fail limits, run comparison, a GitHub Actions example |
| **v6** | Local web dashboard: charts for saved runs and side-by-side comparison |

The [architecture guide](docs/ARCHITECTURE.md#road-to-distributed-load) explains how each step
builds on the last.

## Documentation

- [Surge, explained simply](docs/PROJECT_EXPLAINED.md): the idea, without jargon
- [Getting started](GETTING_STARTED.md): a walkthrough and the scenario file reference
- [Architecture](docs/ARCHITECTURE.md): how the tool works inside
- [Design decisions](docs/DESIGN_DECISIONS.md): what was chosen and why

## License

MIT
