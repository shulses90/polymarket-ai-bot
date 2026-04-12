## 2026-04-12 - Parallelize Price Fetching in TradeManager
**Learning:** Sequential network requests for market data in a trading loop create a significant bottleneck that scales linearly with the number of positions. Using `asyncio.gather(return_exceptions=True)` allows for constant-time fetching (relative to the slowest request) while maintaining robustness against individual API failures.
**Action:** Use `asyncio.gather` for independent network-bound tasks in trading loops. Always handle potential exceptions from the results to prevent batch failures.
