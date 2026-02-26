## 2025-02-26 - [Parallel Position Updates]
**Learning:** Sequential I/O operations (like fetching market prices for multiple positions) create a linear bottleneck in the trading cycle. Parallelizing these fetches with a Semaphore to respect rate limits can significantly reduce cycle time. Measured ~80% reduction in cycle time (1.0s to 0.2s) for 10 positions.
**Action:** Always check for loops containing async I/O and consider `asyncio.gather` with a concurrency limit.
