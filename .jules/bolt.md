## 2025-05-12 - Parallel Async I/O in Trading Loops
**Learning:** Sequential await calls in loops (like fetching market prices for multiple positions) create O(N * latency) bottlenecks that significantly delay the bot cycle.
**Action:** Use `asyncio.gather` to parallelize I/O-bound tasks in managers, especially when dealing with multiple positions or signals.

## 2025-05-12 - Redundant Allocations in Scoring Functions
**Learning:** Initializing sets or lists inside a scoring function used by `sorted()` causes redundant allocations for every comparison (O(N log N) or O(N)).
**Action:** Move configuration-based set/list creations outside the scoring function to ensure they are allocated only once per scan.
