## 2025-05-15 - Concurrent Price Fetching in TradeManager
**Learning:** Sequential network requests in a loop for position updates are a significant bottleneck. For 10 positions with 100ms latency, the sequential approach took ~1.0s, while parallelizing with `asyncio.gather` took only ~0.1s.
**Action:** Always identify loops containing `await` calls to external APIs (like `get_midpoint`) and use `asyncio.gather(return_exceptions=True)` to parallelize them, ensuring that a single failure doesn't block the entire batch.
