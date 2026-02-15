## 2026-02-15 - Parallelizing Price Updates and Trade Execution
**Learning:** Sequential network calls for fetching prices and executing trades are a major bottleneck as the number of open positions or signals increases. Using `asyncio.gather` with a semaphore drastically reduces latency while respecting rate limits.
**Action:** Always prefer batching or parallelizing independent network calls using asyncio with a semaphore (e.g., limit of 5-10) and `return_exceptions=True` for resilience.
