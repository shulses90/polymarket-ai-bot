## 2025-02-20 - [Parallelization of Market Data Fetching]
**Learning:** Parallelizing network-bound operations (like fetching midpoint prices for multiple positions) using `asyncio.gather` with a `Semaphore` significantly reduces cycle time. In a test with 10 positions, cycle time dropped from ~1.0s to ~0.2s.
**Action:** Always look for sequential loops containing `await` calls to external APIs and consider parallelizing them with a concurrency limit.
