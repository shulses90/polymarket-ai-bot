## 2025-05-07 - Parallelizing sequential network I/O in position updates
**Learning:** Sequential network-bound operations (like fetching prices for multiple positions) create a linear performance bottleneck. In this codebase, `TradeManager.check_and_update_positions` was fetching prices one-by-one, leading to significant latency.
**Action:** Use `asyncio.gather` to parallelize independent network requests. Encapsulate the per-item logic in a helper method for cleaner concurrent execution.
