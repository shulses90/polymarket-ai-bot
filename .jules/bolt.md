# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-05-14 - Parallelize strategy evaluation in StrategyManager
**Learning:** Evaluating multiple independent trading strategies sequentially is a major bottleneck in the trading cycle. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(max(latency)), which in this case resulted in an 80% performance improvement (0.5s to 0.1s for 5 strategies).
**Action:** Parallelize independent strategy evaluations or market analyses using `asyncio.gather` while ensuring robust error handling so one failing task doesn't crash the entire batch.
