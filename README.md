# Surge

**A distributed load-testing platform with an elastic, self-scaling container fleet.**

Surge spins up a fleet of load-generator containers, drives a precise global request rate at a target system, **automatically scales the fleet when the fleet itself becomes the bottleneck**, and monitors both the load generators and the system under test — aborting automatically if the target breaches its error budget.

> ⚠️ **Status: design complete, implementation starting.** See [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) for the phased build plan.

> 🆕 **New here?** [**Surge, Explained Simply**](docs/PROJECT_EXPLAINED.md) explains what this is and why it's useful with zero jargon — analogies, real-world scenarios, and a glossary.

---

## Why another load tester?

Most load testing tools have a blind spot: **they don't know when they themselves are the bottleneck.** A saturated load generator reports low throughput and *low* latency, which reads as "the target is fine, just not very fast." The conclusion is backwards.

Surge is built around three ideas that follow from taking that problem seriously:

1. **The fleet measures itself.** Workers report *scheduler lag* — the gap between when a request was supposed to be sent and when it actually was. Lag catches CPU throttling, GC pauses, connection-pool exhaustion and port exhaustion, all of which are invisible to CPU monitoring.
2. **The fleet scales on that signal.** A closed control loop with hysteresis, cooldowns and predictive lookahead adds workers *before* a scheduled traffic spike, and drains them gracefully afterwards.
3. **It tells you when not to trust it.** If the fleet hits its ceiling and still can't deliver the requested load, every subsequent metric is flagged `fleet_limited` and the report says so loudly.

---

## Architecture

```
                      ┌────────────────────────────────────────────┐
                      │                CLIENTS                     │
                      │  surge CLI  ·  React Web UI  ·  CI action  │
                      └───────────────────┬────────────────────────┘
                                          │ REST + WebSocket (live run stream)
┌─────────────────────────────────────────▼──────────────────────────────────────┐
│                        CONTROL PLANE  (Python / FastAPI)                        │
│                                                                                 │
│  ┌────────────┐  ┌──────────────┐  ┌───────────────┐  ┌────────────────────┐    │
│  │ API Server │  │ Run Manager  │  │  Autoscaler   │  │ Aggregator         │    │
│  │ (REST/WS)  │  │ (state m/c)  │  │ (control loop)│  │ (HDR merge, 1s)    │    │
│  └────────────┘  └──────┬───────┘  └───────┬───────┘  └─────────┬──────────┘    │
│                         │                  │                    │               │
│                  ┌──────▼──────────────────▼────────┐  ┌────────▼──────────┐    │
│                  │      FleetProvider (ABC)         │  │  Safety Governor  │    │
│                  │  DockerProvider │ K8sProvider    │  │ (SLO auto-abort)  │    │
│                  └──────┬───────────────────────────┘  └───────────────────┘    │
└─────────────────────────┼───────────────────────────────────────────────────────┘
        Docker Engine API │ (or K8s API)          ▲ telemetry        │ control
                          ▼                       │                  ▼
     ┌────────────────────────────────────────────┴──────────────────────────┐
     │                     WORKER FLEET  (Go containers, N×)                  │
     │  token-bucket pacer │ worker pool │ HDR hist │ self-health probe       │
     └───────────────────────────────┬────────────────────────────────────────┘
                                     │ HTTP load
                                     ▼
     ┌───────────────────────────────────────────────────────────────────────┐
     │      SYSTEM UNDER TEST (sample app w/ injectable bottlenecks)         │
     └───────────────────────────────────────────────────────────────────────┘

  NATS JetStream (bus) · Postgres (runs/results) · Prometheus + Grafana · cAdvisor
```

Full detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## Stack

| Layer | Technology |
|---|---|
| Control plane | Python 3.13 · FastAPI · SQLAlchemy · asyncio |
| Load-generator worker | Go 1.23 · HDR histogram · token-bucket pacer |
| Fleet orchestration | Docker Engine API (`aiodocker`), pluggable → Kubernetes |
| Message bus | NATS JetStream |
| Storage | Postgres (+ TimescaleDB) · MinIO/S3 for artifacts |
| Observability | Prometheus · Grafana · cAdvisor · OpenTelemetry |
| Testing | pytest · testcontainers-python · deterministic control-loop simulation |

---

## Example scenario

```yaml
apiVersion: surge/v1
name: checkout-peak

target:
  base_url: http://sut:8080
  allowlist_ack: true

load:
  model: open
  stages:
    - { duration: 30s, ramp_to_rps: 500 }
    - { duration: 2m,  hold_rps: 500 }
    - { duration: 10s, ramp_to_rps: 5000 }   # spike
    - { duration: 1m,  hold_rps: 5000 }

fleet:
  min_workers: 2
  max_workers: 20
  worker_cpu: 1.0
  autoscale:
    enabled: true
    target_utilization: 0.7

scenario:
  - name: browse
    weight: 70
    request: { method: GET, path: /api/products?page=${rand(1,50)} }
    checks: [ { status: 200 }, { max_latency: 800ms } ]

slo:
  abort_if:
    - { metric: error_rate, over: 0.25, for: 15s }
```

```bash
surge run scenario.yaml --watch
```

---

## Engineering highlights

These are the parts worth reading the code for:

| Problem | Approach |
|---|---|
| **You can't average p99s** | Workers ship serialized HDR histograms; the aggregator merges them losslessly. Proven by a property test against pooled raw samples. |
| **Coordinated omission** | Latency measured from *intended* send time, not actual — a stalled worker can't hide its own queueing delay. |
| **Rate accuracy across a changing fleet** | Epoch-fenced rate leases; stale `SET_RATE` messages are rejected, so a rebalance can never leave the fleet permanently off-target. |
| **Detecting load-generator saturation** | Scheduler lag as the primary signal, since CPU% is blind to cgroup throttling, GC pauses and pool exhaustion. |
| **Autoscaler that doesn't oscillate** | Hysteresis band, asymmetric cooldowns, max step factor, stabilization window — tested deterministically in simulation at 1000× speed. |
| **Portability** | A `FleetProvider` interface means the same scenario runs on Docker or Kubernetes with a single flag change. |

Each of these has an ADR explaining the alternatives considered: [`docs/DESIGN_DECISIONS.md`](docs/DESIGN_DECISIONS.md)

---

## Quickstart

> Not yet implemented — target UX for Phase 1.

```bash
brew install go uv        # prerequisites

make up                   # start control plane, NATS, Postgres, Prometheus, Grafana, SUT
make demo                 # run the autoscaling demo scenario end to end

open http://localhost:3000    # Grafana — Run Cockpit dashboard
open http://localhost:8000/docs   # API
```

---

## Documentation

| Document | Contents |
|---|---|
| [`PROJECT_EXPLAINED.md`](docs/PROJECT_EXPLAINED.md) | **Start here** — plain-English explainer, use cases, glossary |
| [`ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Components, protocol, data model, observability plane |
| [`AUTOSCALER.md`](docs/AUTOSCALER.md) | Control loop math, guardrails, failure handling, simulation testing |
| [`DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) | Phased build plan with per-phase milestones |
| [`DESIGN_DECISIONS.md`](docs/DESIGN_DECISIONS.md) | ADR log — the *why* behind every non-obvious choice |

---

## License

MIT
