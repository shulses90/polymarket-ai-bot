# Bolt's Performance Journal ⚡

## 2025-05-14 - Parallel Price Fetching in TradeManager
**Learning:** Sequential network calls in the position management loop create a bottleneck that scales linearly with the number of open positions. Using `asyncio.gather` can reduce this to the time of the slowest single request.
**Action:** Parallelize midpoint price fetching in `check_and_update_positions`.
