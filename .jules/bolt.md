## 2026-03-14 - Sequential price updates bottleneck
**Learning:** Sequential network-bound operations in `TradeManager.check_and_update_positions` create a linear performance bottleneck as the number of open positions increases. With a simulated 100ms latency, 10 positions take ~1.0s to update.
**Action:** Use `asyncio.gather` with a semaphore to parallelize price fetching for open positions while maintaining safety against API rate limits.
