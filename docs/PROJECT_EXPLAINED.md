# Surge, explained simply

## The idea

Before opening a bridge, engineers drive heavy trucks over it to learn how much it can carry. Load
testing does the same for software: it sends a lot of traffic to an API on purpose, before real
users do.

Surge is a tool for doing that. You describe the traffic, for example "climb to 200 requests per
second and stay there for a minute". Surge sends it and reports how the API coped.

## What you learn

- **How much traffic the API handles** before it slows down.
- **What happens past that point:** slower answers, errors or no answers at all.
- **Whether a change helped**, by looking at the runs before and after it.

For example, an online shop expects 200 requests per second during a sale. A test shows that
responses are quick up to 100, then get slower every second. The shop's database connections are
all busy, and new requests are queuing for one. The team can fix that before the sale.

Surge shows *when* the slowdown starts. Finding the cause still means looking inside the API.

## The problem with many load tests

Suppose you ask for 1,000 requests per second, but the testing tool can only send 600. A simple
report would say the API handled 600. It sounds like the API's limit, but it was the tool's.

Surge checks for this. Every request has a time when it should leave, and Surge records how late it
really left. If requests are leaving late, the report says the result is unreliable.

The first version stops at that warning. Later versions will act on it: several copies of Surge,
called workers, will share the traffic, and eventually Surge will add workers by itself when it
falls behind.

## Why the average is not enough

Imagine 100 requests. Ninety-eight take 0.1 seconds and two take 10 seconds. The average is about
0.3 seconds, which sounds fine, but two users had a terrible wait.

Percentiles show this. A **p95** of 0.1 seconds means 95% of requests finished within 0.1 seconds.
A **p99** of 10 seconds reveals the slow ones that the average hides.

## Words used in the docs

| Word | Meaning |
|---|---|
| **Scenario** | The file that describes a test |
| **Stage** | One part of a test, such as "climb to 50" or "hold at 50" |
| **RPS** | Requests per second |
| **Latency** | How long a request takes, including any wait before it was sent |
| **Throughput** | How many requests are completed per second |
| **Send delay** | How late Surge was in sending a request |
| **In flight** | Sent, but not answered yet |
| **Worker** | One of several programs sharing the load (planned) |
| **Distributed** | Spread across several machines (planned) |

## Next

[Getting started](../GETTING_STARTED.md) walks through a first test. [Architecture](ARCHITECTURE.md)
explains how Surge works inside.
