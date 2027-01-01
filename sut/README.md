# Sample API

A small FastAPI shop with faults that can be switched on, used as a safe target for Surge.
"SUT" stands for "system under test". All faults are off by default.

## Run

```bash
uv sync
uv run uvicorn sut.app:app --port 8080
```

Set environment variables to switch on faults:

```bash
SUT_DB_POOL_SIZE=5 SUT_DB_QUERY_MS=50 uv run uvicorn sut.app:app --port 8080
```

## Endpoints

| Endpoint | Returns |
|---|---|
| `GET /api/products?page=N` | 10 products |
| `POST /api/cart` | A new cart ID |
| `POST /api/checkout/{id}` | Confirmation for a cart |
| `GET /healthz` | Health status, never affected by faults |

## Faults

| Variable | Effect |
|---|---|
| `SUT_ARTIFICIAL_LATENCY_MS` | Adds a fixed delay to each request |
| `SUT_ERROR_RATE` | Share of requests that return a 500 error, from 0 to 1 |
| `SUT_CPU_BURN_MS` | Keeps the processor busy, blocking all other requests meanwhile |
| `SUT_DB_POOL_SIZE` | Number of simulated database connections (0 means no limit) |
| `SUT_DB_QUERY_MS` | How long each request takes in the simulated database (default 5) |
| `SUT_MEMORY_LEAK_KB_PER_REQ` | Memory kept after each request |

With a connection limit set, the most the API can serve is about
`SUT_DB_POOL_SIZE ÷ (SUT_DB_QUERY_MS ÷ 1000)` requests per second. The example above allows
about 100.
