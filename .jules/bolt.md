# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2025-06-03 - Parallelize data collection in DataAgent
**Learning:** Sequential calls to multiple data sources (polling, crypto, sports, news, social) in `DataAgent` created a cumulative latency bottleneck. Parallelizing with `asyncio.gather` reduced collection time from ~300ms to ~100ms in simulated scenarios.
**Action:** When an agent or service needs to fetch data from multiple independent sources, always use `asyncio.gather` to minimize the overall latency of the operation.
