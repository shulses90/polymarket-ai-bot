## 2026-04-21 - Parallelizing sequential I/O in TradeManager
**Learning:** Sequential network calls in a loop (e.g., fetching prices for multiple positions) create a significant performance bottleneck that scales linearly with the number of items. Parallelizing these calls using `asyncio.gather(return_exceptions=True)` reduced cycle time from ~1.0s to ~0.1s for 10 positions.
**Action:** Always identify loops containing awaitable network requests and evaluate if they can be executed concurrently using `asyncio.gather` with proper exception handling.
