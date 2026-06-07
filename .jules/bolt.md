# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-06-07 - Robust parallelization in StrategyManager
**Learning:** When parallelizing multiple components (like strategies) using `asyncio.gather`, a single component failure can abort the entire process. Wrapping each call in a small helper with error handling ensures partial results are still collected.
**Action:** Use a helper method to wrap `await` calls in `gather` when independence between tasks is required for overall robustness.
