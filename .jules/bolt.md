## 2026-02-19 - Parallelizing I/O-bound tasks in trading cycles

**Learning:** Parallelizing market data fetches and trade executions significantly reduces the bot's cycle time. For example, fetching midpoint prices for 10 positions sequentially takes ~1.0s, while parallelizing with a Semaphore(5) reduces it to ~0.2s (~80% improvement).

**Action:** Always look for opportunities to use `asyncio.gather` with semaphores when iterating over markets or positions for network-bound operations.
