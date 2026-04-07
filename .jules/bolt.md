## 2026-04-07 - [Parallel Midpoint Fetching in TradeManager]
**Learning:** Sequential network calls in a trading loop (like position updates) create O(N) bottlenecks that scale poorly. Parallelizing these with `asyncio.gather` reduces cycle time to O(1) relative to number of positions.
**Action:** Always look for loops containing `await` calls to network resources and consider parallelizing with `asyncio.gather(return_exceptions=True)`.
