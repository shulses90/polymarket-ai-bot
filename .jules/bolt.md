## 2025-05-02 - Parallel Position Updates in TradeManager
**Learning:** Sequential I/O calls in a loop (like fetching prices for each position) create a linear bottleneck (O(n) latency). `asyncio.gather` reduces this to O(1) latency relative to the number of items by concurrent processing.
**Action:** Always look for sequential `await` calls in loops that interact with external APIs and parallelize them where independent.
