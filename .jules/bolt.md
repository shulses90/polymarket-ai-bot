## 2026-03-04 - Parallelizing Market Data Fetches
**Learning:** Sequential network calls in periodic loops (like position updates) create linear scaling bottlenecks. Parallelizing with asyncio.gather and a Semaphore significantly reduces cycle time without hitting rate limits.
**Action:** Always check for loops containing awaitable network calls and use asyncio.gather with concurrency control.
