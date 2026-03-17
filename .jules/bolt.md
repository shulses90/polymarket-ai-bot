## 2026-03-17 - Parallelizing Position Price Fetches
**Learning:** In the `TradeManager.check_and_update_positions` loop, sequential price fetching for each open position creates a linear performance bottleneck (O(N * Latency)). Parallelizing these I/O-bound calls with `asyncio.gather` while using an `asyncio.Semaphore` to respect API limits significantly reduces cycle time.
**Action:** Always parallelize multiple independent network-bound tasks in core bot cycles. For this bot, a semaphore of 5-10 is a safe default to avoid rate limiting while achieving substantial speedups.
