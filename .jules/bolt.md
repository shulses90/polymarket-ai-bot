## 2024-04-01 - Parallelizing position updates
**Learning:** Sequential API calls in a loop are a major bottleneck for trading bots with multiple open positions. Using `asyncio.gather` with `return_exceptions=True` allows for concurrent price fetching while maintaining robustness against individual failures.
**Action:** Always look for sequential I/O in loops (like price updates or order status checks) and parallelize them to keep cycle times low.
