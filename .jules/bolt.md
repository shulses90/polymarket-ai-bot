## 2025-05-15 - [TradeManager] Parallelize position updates
**Learning:** Sequential I/O-bound operations in a loop (like fetching market prices for multiple positions) create a linear bottleneck that scales poorly. Using `asyncio.gather` with `return_exceptions=True` allows concurrent execution while maintaining robustness against individual failures.
**Action:** Always identify loops containing `await` calls to external APIs or state persistence and consider parallelization if the operations are independent.
