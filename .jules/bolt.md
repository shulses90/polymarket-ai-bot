## 2026-03-16 - [Initial Exploration]
**Learning:** Found sequential I/O in `TradeManager.check_and_update_positions` which fetches midpoint prices one by one for all open positions. This is a clear bottleneck as the number of positions grows.
**Action:** Parallelize price fetching using `asyncio.gather` while maintaining safe state updates.
