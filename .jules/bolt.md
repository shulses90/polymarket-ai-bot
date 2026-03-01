## 2025-03-01 - Parallelizing Network I/O in Trading Loops
**Learning:** Sequential network calls (e.g., fetching midpoint prices for multiple positions) are a major bottleneck in trading bots. For 10 positions with a 100ms latency, sequential execution takes ~1.0s, while parallelizing with `asyncio.gather` and a `Semaphore(5)` reduces it to ~0.2s.
**Action:** Always parallelize network-bound tasks in loops, but use a `Semaphore` to respect API rate limits and avoid overwhelming external services.

## 2025-03-01 - Fixing Drifting Test Suites
**Learning:** Test suites can drift from the implementation (e.g., renamed config methods, changed model field names). Fixing these regressions is essential to establish a clean baseline for performance verification.
**Action:** Before optimizing, run the full test suite and fix any pre-existing failures to ensure that measurements are taken against a stable and correct codebase.
