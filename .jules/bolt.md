## 2026-03-13 - [Parallelizing market data fetching]
**Learning:** Sequential network calls in the trading cycle (like fetching midpoint prices for multiple positions) create a bottleneck that scales linearly with the number of positions. Using `asyncio.gather` with a semaphore allows for significant speedups while staying within API rate limits.
**Action:** Always look for I/O bound loops that can be parallelized, especially when dealing with external APIs.

## 2026-03-13 - [Pre-existing test regressions]
**Learning:** The repository contains several naming inconsistencies between the implementation and the test suite (e.g., `get_llm_config` vs `get_openrouter_config`). These must be resolved to establish a clean baseline for verification.
**Action:** Fix naming inconsistencies in tests and services to ensure a stable baseline before verifying performance improvements.
