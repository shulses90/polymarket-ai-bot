# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-06-01 - Parallelize multi-source data collection in DataAgent
**Learning:** Collecting data from multiple independent sources (News, Social, Category-specific) sequentially in the AI pipeline adds up latency significantly. Parallelizing these fetches with `asyncio.gather` reduces the stage duration to the slowest single request.
**Action:** In data-gathering or research agents, identify independent I/O tasks and execute them concurrently to minimize the overall bot cycle time.
