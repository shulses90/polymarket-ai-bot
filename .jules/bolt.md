# Bolt's Journal

## 2024-05-13 - Parallelize position updates in TradeManager
**Learning:** Sequential async I/O-bound operations (like fetching midpoints for multiple positions) are a major bottleneck. Using `asyncio.gather` reduces the time complexity from O(N * latency) to O(latency).
**Action:** Always look for sequential loops containing `await` calls to network APIs or database and parallelize them when order doesn't matter.

## 2024-05-13 - AsyncMock for awaited dependencies
**Learning:** When unit testing async code, dependencies that are awaited (like `StateManager.update_position`) MUST be mocked using `AsyncMock`. Using `MagicMock` will result in `TypeError: object MagicMock can't be used in await expression`.
**Action:** Use `unittest.mock.AsyncMock` for all async dependency mocks in the test suite.

## 2026-05-22 - Pre-computing sets and hoisting syscalls in tight loops
**Learning:** Re-creating lists or calling expensive syscalls like `datetime.now()` inside loops or sorting keys (which are called O(N log N) times) is a major hidden bottleneck. Moving them outside and using sets for O(1) lookups significantly improves performance.
**Action:** Always hoist invariant expressions and syscalls out of loops. Use sets instead of lists for membership tests in hot paths.
