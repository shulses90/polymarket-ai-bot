## 2025-04-19 - Parallelize position price updates
**Learning:** Sequential price fetching for multiple open positions creates a linear bottleneck ($O(N \times \text{latency})$). Using `asyncio.gather` with `return_exceptions=True` safely reduces this to $O(\text{latency})$.
**Action:** Always look for loops containing `await` calls to independent network resources and parallelize them using `asyncio.gather`.
