## 2026-04-16 - [Parallel Price Fetching in TradeManager]
**Learning:** Sequential price fetching for multiple open positions creates a linear bottleneck ($O(N \times \text{latency})$). Using `asyncio.gather(return_exceptions=True)` allows parallelizing these I/O-bound requests, reducing the total cycle time to $O(\text{latency})$.
**Action:** Always check for loops containing `await` calls to external APIs and consider parallelization with `asyncio.gather` while handling exceptions gracefully.
