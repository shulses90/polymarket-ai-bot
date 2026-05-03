## 2025-05-03 - Parallelizing Position Updates in TradeManager

**Learning:** Sequential asynchronous I/O in position management loops was a significant bottleneck. When managing multiple open positions, the bot spent most of its time waiting for individual price midpoint responses from the Polymarket CLOB API. For 10 positions, this resulted in a ~1.0s delay per cycle under 100ms latency.

**Action:** Refactored `check_and_update_positions` to use `asyncio.gather`. By encapsulating the update logic for a single position into a helper method, the bot can now fetch all prices concurrently, reducing the cycle time from O(N * latency) to O(latency), achieving a ~90% speedup for 10 positions.
