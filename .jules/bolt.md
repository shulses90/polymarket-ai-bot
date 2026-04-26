## 2024-04-26 - Parallelize position updates in TradeManager
**Learning:** Sequential network calls in a loop (like fetching prices for multiple positions) create a linear bottleneck that scales with the number of items. Using `asyncio.gather` with `return_exceptions=True` allows parallel execution while maintaining safety.
**Action:** Always look for sequential I/O in loops and parallelize using `asyncio.gather` when operations are independent.
