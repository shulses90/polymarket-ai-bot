## 2025-03-20 - [Parallelizing Price Fetching]
**Learning:** Sequential API calls for market data (e.g., in position updates) are a major bottleneck. Parallelizing with `asyncio.gather` and a semaphore significantly reduces cycle time without risking rate limits.
**Action:** Always check for loops containing I/O-bound tasks like `get_midpoint` or `get_price` and consider parallelization with concurrency control.
