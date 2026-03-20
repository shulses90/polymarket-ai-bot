## 2025-03-20 - [Parallel Data Fetching in TradeManager]
**Learning:** Sequential network requests for market data (midpoint prices) across multiple open positions were the primary bottleneck in the main trading loop, causing cycle times to scale linearly with the number of positions.
**Action:** Use `asyncio.gather` with a `Semaphore` (e.g., limit=5) to parallelize price fetching. This reduced execution time by ~80% for 10 positions in benchmarks while staying within API rate limits.
