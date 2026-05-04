## 2026-05-04 - Parallelizing position updates in TradeManager
**Learning:** Sequential price updates for multiple positions introduce O(N) network latency, which can be significant when managing many positions. Using asyncio.gather reduces this to O(1) latency.
**Action:** Always prefer batching or parallelizing external API calls when processing collections of independent objects (like open positions or multiple market scanners).
