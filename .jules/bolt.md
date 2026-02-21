## 2025-02-21 - [Parallelization of Position Updates]
**Learning:** Parallelizing market data fetches for open positions using `asyncio.gather` with a `Semaphore` significantly reduces cycle time. For 10 positions, the time dropped from ~1.0s to ~0.2s (with a 100ms per-request latency simulation).
**Action:** Always use `asyncio.gather` with `Semaphore` for I/O-bound tasks involving multiple markets or positions to respect rate limits while maximizing throughput.
