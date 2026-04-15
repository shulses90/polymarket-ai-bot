## 2026-04-15 - [Parallelize Position Price Updates]
**Learning:** Sequential network-bound I/O in position management cycles causes O(N) latency bottlenecks.
**Action:** Use asyncio.gather(return_exceptions=True) to parallelize price fetching for open positions, reducing cycle time from ~1.0s to ~0.1s for 10 positions.
