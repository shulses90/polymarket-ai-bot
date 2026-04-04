# Bolt's Journal ⚡

## 2025-05-14 - Concurrent Position Updates
**Learning:** Sequential network requests in the position update loop create a bottleneck that scales linearly with the number of open positions. Refactoring to `asyncio.gather(return_exceptions=True)` allows for concurrent execution, reducing cycle time to $O(latency)$ instead of $O(n \times latency)$.
**Action:** Parallelized `get_midpoint` calls in `TradeManager.check_and_update_positions`. Measured ~90% reduction in cycle time for 10 positions (1.01s -> 0.11s).
