## 2025-05-15 - Parallelizing Midpoint Price Fetching in TradeManager
**Learning:** Sequential network requests in a loop for position updates were creating a $O(N \times \text{latency})$ bottleneck. For 10 positions with 100ms latency, the update cycle took ~1.0s.
**Action:** Use `asyncio.gather(return_exceptions=True)` to parallelize independent network-bound tasks. This reduced cycle time to $O(\text{latency})$, resulting in a ~90% performance improvement (~0.1s for 10 positions).
