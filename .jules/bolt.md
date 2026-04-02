## 2025-04-02 - Parallel Position Updates
**Learning:** Sequential network-bound calls (like fetching midpoint prices for multiple positions) create a linear bottleneck that scales with the number of positions. In this codebase, each `get_midpoint` call adds significant latency (~100ms+ in real scenarios).
**Action:** Use `asyncio.gather` for independent I/O tasks. Always handle exceptions within the parallel tasks to prevent a single failure from blocking the entire batch.
