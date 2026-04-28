## 2025-05-15 - Parallel Position Updates in TradeManager
**Learning:** Sequential processing of multiple open positions in `TradeManager.check_and_update_positions` was causing a linear bottleneck (O(N * latency)) due to repeated `get_midpoint` network calls.
**Action:** Use `asyncio.gather(return_exceptions=True)` to parallelize I/O-bound position updates, reducing cycle time to approximately O(1 * latency). Encapsulate individual update logic in a helper method for better error handling and readability.
