# Bolt's Journal - Performance Optimizations

## 2025-05-15 - Optimized Position Updates in TradeManager

**Learning:** Sequential network-bound tasks in a loop (like fetching prices for each position) significantly increase cycle time as the number of items grows. Parallelizing these tasks with `asyncio.gather` reduces the time complexity from O(N * Latency) to O(Latency).

**Action:** Always look for sequential `await` calls inside loops that perform I/O (API calls, DB queries) and consider if they can be executed concurrently.

**Performance Impact:**
- Scenario: 10 open positions, 100ms latency per `get_midpoint` call.
- Before: ~1.01s
- After: ~0.10s (~90% improvement)
