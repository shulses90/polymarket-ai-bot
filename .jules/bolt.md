## 2026-04-10 - Parallel Position Price Updates
**Learning:** Sequential API calls within the position update loop create a bottleneck that scales linearly with the number of open positions ((N \times L)$). Parallelizing these calls using `asyncio.gather` with `return_exceptions=True` reduces the delay to a single latency window ((L)$) while maintaining robustness against individual network failures.
**Action:** Always prefer `asyncio.gather` for independent network requests in loops, especially for market data fetching where speed is critical for trailing stop accuracy.
