# Bolt's Journal - Polymarket Bot

## 2025-05-14 - Parallel Position Updates in TradeManager
**Learning:** Sequential price fetching in `check_and_update_positions` creates a significant bottleneck when managing multiple positions, especially with network latency. Parallelizing these calls using `asyncio.gather` with a helper method can reduce cycle time by ~90% for 10 positions.
**Action:** Implement `_update_single_position` and use `asyncio.gather` in `check_and_update_positions`.
