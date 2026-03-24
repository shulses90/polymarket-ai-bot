## 2026-03-24 - Parallelizing Midpoint Price Fetching
**Learning:** Network-bound operations like fetching prices for multiple positions were a major bottleneck when done sequentially. Parallelizing these with asyncio.gather and a Semaphore significantly reduces cycle time.
**Action:** Always look for opportunities to parallelize network requests in loops, especially when dealing with multiple positions or markets.
