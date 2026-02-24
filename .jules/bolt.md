# Bolt's Performance Journal

## 2026-02-24 - Parallelizing Market Data Fetches
**Learning:** Sequential network calls for position price updates create a linear bottleneck (O(n) where n is number of positions). Using `asyncio.gather` with a `Semaphore` significantly reduces cycle time without hitting rate limits.
**Action:** Always prefer batched or parallel fetches for market data when dealing with multiple assets. Use a Semaphore to stay within safe API limits.
