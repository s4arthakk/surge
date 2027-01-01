# Design decisions

The main choices behind Surge, the reasons for them and what they cost.

## 1. Start with one process, then distribute

**Decision:** v1 generates all load from one Python process. Later versions add worker processes,
then workers on other machines, then autoscaling.

**Why:** Distributed load needs coordination, load sharing and a way to merge results. All of that
depends on sending and measuring requests correctly, so that part comes first. Each version is
useful by itself, and one process is enough for local and small-service testing.

**Cost:** Until workers are added, the maximum rate is limited to what one process can send. Surge
reports when it reaches that limit.

## 2. Python for the load engine

**Decision:** Use Python with asyncio and aiohttp.

**Why:** Load generation is mostly waiting on the network, which asyncio handles well. One language
keeps the whole tool easy to read and change.

**Cost:** Go or Rust would send more requests per second with more precise timing. The 50 ms
reliability threshold allows for Python's timing variation.

## 3. Send on a schedule, whatever the API does

**Decision:** Requests go out at their due time even when earlier ones have not finished.

**Why:** The alternative is a fixed set of simulated users who each wait for a response before
sending again. When the API slows down, those users send less, which relieves the overload being
tested.

**Cost:** Waiting requests can pile up, so the number in flight needs a limit.

## 4. Measure latency from the due time

**Decision:** Latency runs from when a request was due, not from when it was sent.

**Why:** If a request goes out 500 ms late and the API answers in 20 ms, the real wait was 520 ms.
Reporting 20 ms would hide the problem, an error known as *coordinated omission*.

**Cost:** Figures can be higher than those from tools that measure from the actual send time.

## 5. Report when results are unreliable

**Decision:** Record the send delay of every request and mark the run when it is too high.

**Why:** Processor usage alone does not show whether requests left on time. Send delay measures
that directly.

**Cost:** Some runs end with a warning instead of a clean result.

## 6. Calculate percentiles from every result

**Decision:** Keep all latencies in memory until the run ends.

**Why:** It is exact and simple. Percentiles from separate groups cannot be averaged into a correct
overall figure, so the overall value is always calculated from the full set.

**Cost:** Memory grows with the number of requests. Very long tests, or many distributed workers,
may need mergeable histograms instead.

## 7. SQLite for run history

**Decision:** Save runs to a local SQLite file.

**Why:** It needs no server, ships with Python and can be queried by a future dashboard.

**Cost:** It suits one person on one machine, which is the intended use.

## 8. Local targets by default

**Decision:** Addresses other than `localhost` need the `--allow-remote` option.

**Why:** A mistyped address should not send heavy traffic to someone else's system.

**Cost:** One extra option when testing a remote system.
