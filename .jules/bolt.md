# Bolt Performance Journal

## 2024-04-29 - Parallel Position Updates in TradeManager
**Learning:** Sequential price fetching in `TradeManager.check_and_update_positions` creates a bottleneck proportional to the number of open positions and network latency (O(N * Latency)).
**Action:** Use `asyncio.gather` to parallelize price fetching and state updates, reducing cycle time to nearly O(Latency).

### Optimization Details
- **Target:** `TradeManager.check_and_update_positions`
- **Before:** O(N) sequential `get_midpoint` calls. 10 positions with 100ms latency took ~1.01s.
- **After:** Concurrent execution using `asyncio.gather`. 10 positions with 100ms latency took ~0.10s.
- **Impact:** ~90% reduction in cycle time for position management.
