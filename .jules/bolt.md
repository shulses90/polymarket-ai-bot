## 2025-05-22 - Initial Performance Audit
**Learning:** Found that `TradeManager.check_and_update_positions` processes positions sequentially, even though price fetching and state updates for each position are independent.
**Action:** Parallelize position updates in `TradeManager.check_and_update_positions` using `asyncio.gather`.
