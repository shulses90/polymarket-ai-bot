## 2026-05-09 - Parallel Position Updates in TradeManager
**Learning:** Sequential network calls for fetching market prices for positions can significantly slow down the bot's cycle, especially when the number of positions grows. Using `asyncio.gather` reduces the total wait time to approximately the time of the single slowest call.
**Action:** Always parallelize independent I/O-bound operations, such as price fetching or status checks for multiple entities, using `asyncio.gather` with a semaphore if needed to prevent rate limiting.
