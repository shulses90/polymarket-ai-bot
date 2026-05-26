# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-05-17 - Parallelize multi-source data collection in DataAgent
**Learning:** The AI Brain pipeline's first stage (DataAgent) was collecting information from multiple APIs sequentially. Refactoring to use `asyncio.gather` allows all sources to be queried simultaneously, effectively capping the latency at the slowest source instead of the sum of all.
**Action:** Identify and parallelize independent I/O tasks within agent execution to minimize overall bot cycle duration.
