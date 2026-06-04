# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-05-13 - Parallelize multi-source data collection in DataAgent
**Learning:** The AI pipeline's latency is heavily dominated by the first stage (DataAgent) when it performs multiple sequential API calls for news, social, and category-specific data. Parallelizing these with `asyncio.gather` reduces the stage latency from O(N * latency) to O(latency), which is critical for staying within cycle time limits.
**Action:** When an agent needs to aggregate data from multiple independent sources, always use `asyncio.gather` instead of sequential `await` calls.
