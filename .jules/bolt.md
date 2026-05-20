# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2025-05-14 - Optimize MarketScanner loops and sorting
**Learning:** Calling `datetime.now()` or reconstructing configuration sets/enums inside tight loops or sorting key functions is a significant bottleneck. Hoisting these operations outside the loop and using sets for $O(1)$ lookups reduced processing time by ~50% for 1000 markets.
**Action:** Always hoist invariant calculations and use efficient data structures (sets) for lookups inside performance-critical loops.
