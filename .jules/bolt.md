# Bolt's Performance Journal ⚡

This journal records critical performance learnings and optimizations for the Polymarket Bot.

## 2026-04-17 - Parallel Price Fetching in TradeManager
**Learning:** Sequential network requests in the position update loop create a significant bottleneck as the number of open positions grows. For 10 positions with 100ms latency, the cycle time was ~1.0s.
**Action:** Use `asyncio.gather(return_exceptions=True)` to parallelize independent network-bound tasks. This reduced cycle time to ~0.1s for 10 positions (~90% improvement), making the bot more responsive. Always handle exceptions within the results list to prevent a single failure from blocking the entire batch.
