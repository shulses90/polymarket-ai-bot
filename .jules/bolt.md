# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2026-05-16 - Optimize MarketScanner by hoisting now() and pre-computing sets
**Learning:** Calling `datetime.now()` and re-creating configuration-based lists/enums inside tight loops (like sorting keys or filters) introduces significant overhead when processing thousands of items. Hoisting these operations outside the loop and using sets for O(1) lookups can yield ~100% speedup in scanning logic.
**Action:** Always identify operations that can be hoisted out of loops or sorting functions, especially those involving I/O, system calls, or redundant data conversions.
