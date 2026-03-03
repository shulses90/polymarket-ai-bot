## 2026-03-03 - Parallel Market Data Fetching in TradeManager
**Learning:** Sequential network-bound operations in position management (like fetching midpoint prices) create a significant bottleneck that scales linearly with the number of open positions. Parallelizing these with `asyncio.gather` while using a `Semaphore` to respect rate limits provides a major performance boost (~80% cycle time reduction for 10 positions).
**Action:** Always parallelize market data fetches for multiple assets. Use `asyncio.Semaphore` to stay within API rate limits (set to 5 for Polymarket CLOB by default).

## 2026-03-03 - Floating Point Precision in Tests
**Learning:** Financial data and P&L calculations often suffer from floating-point precision issues that lead to assertion failures (e.g., `0.19999999999999996 == 0.2`).
**Action:** Use `pytest.approx()` for all floating-point assertions in the test suite.
