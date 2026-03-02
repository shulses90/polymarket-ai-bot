## 2026-03-02 - Parallelizing Market Data Fetches
**Learning:** Sequential price fetching for multiple positions created a significant bottleneck in the trading cycle, especially with API latency. Parallelizing with `asyncio.gather` while using a `Semaphore` to respect rate limits is a robust pattern here.
**Action:** Use `asyncio.gather` with a `Semaphore` for all batch network operations, but keep state updates sequential to avoid lock contention and ensure data consistency.
