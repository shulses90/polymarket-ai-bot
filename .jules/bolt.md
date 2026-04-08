## 2026-04-08 - Parallelize price fetching in TradeManager
**Learning:** Sequential network requests for position price updates created a linear bottleneck (O(n) latency). For 10 positions with 200ms latency, the cycle took ~2s, which is unacceptable for a high-frequency trading bot.
**Action:** Use `asyncio.gather(return_exceptions=True)` to parallelize independent network calls. This reduced cycle time by ~90% (from 2.0s to 0.2s for 10 positions). Always handle exceptions in `gather` results to prevent one failed API call from crashing the entire batch update.
