# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-05-14 - Optimize hot loops in MarketScanner
**Learning:** Redundant system calls like `datetime.now()` and inefficient lookups (list instead of set) in hot loops or sorting keys can significantly slow down market processing. Hoisting these operations outside loops/keys yielded a ~100% speedup for 1000 markets.
**Action:** Always hoist system calls and pre-calculate lookup sets before entering loops or sorting operations.
