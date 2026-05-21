# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2024-05-14 - Hoist datetime.now() and pre-calculate sets in tight loops
**Learning:** Calling `datetime.now()` inside a loop over hundreds or thousands of objects (like markets) is surprisingly expensive. Similarly, recreating a `set` or list of Enums from config in every iteration adds significant overhead.
**Action:** Always capture `now = datetime.now()` once before the loop and pass it to helper methods. Pre-calculate lookup sets (e.g. `active_categories`) outside the loop or even in `__init__`.
