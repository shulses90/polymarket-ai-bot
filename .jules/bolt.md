## 2025-05-01 - Parallelizing Position Updates in TradeManager
**Learning:** Sequential price fetching for multiple open positions creates a linear bottleneck ($O(N \times \text{latency})$). By parallelizing these I/O-bound calls using `asyncio.gather`, we can achieve a ~90% reduction in cycle time for 10+ positions.
**Action:** Always look for sequential loops containing `await` calls to external APIs or services and evaluate if they can be parallelized safely.
