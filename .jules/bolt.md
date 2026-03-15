## 2025-03-15 - [Sequential Market Data Fetching]
**Learning:** Sequential price fetching for multiple open positions was a significant bottleneck. With 10 positions and 200ms API latency, it took ~2.0s per cycle just for price updates.
**Action:** Parallelize network-bound tasks using `asyncio.gather` with a semaphore (e.g., `asyncio.Semaphore(5)`) while keeping state updates sequential to avoid lock contention. This reduced cycle time by 80%.
