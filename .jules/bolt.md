## 2025-02-17 - [Parallel API Fetching with Semaphore]
**Learning:** Sequential API calls for market data (like midpoint prices) create a significant bottleneck when the number of open positions grows. Using `asyncio.gather` with a semaphore allows for efficient parallelization without hitting rate limits.
**Action:** Always use `asyncio.gather` with a `Semaphore(5)` for batch API requests to Polymarket (Gamma or CLOB).
