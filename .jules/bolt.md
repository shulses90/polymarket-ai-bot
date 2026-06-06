# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2026-06-06 - Parallelize multi-source data collection in DataAgent
**Learning:** Sequential data fetching from multiple APIs (news, social, category-specific) is a major bottleneck in the AI pipeline. Using `asyncio.gather` allows fetching all sources concurrently, reducing latency from O(N * latency) to O(max(latency)).
**Action:** Identify methods that call multiple independent async fetchers and refactor them to use `asyncio.gather` for concurrent execution.
