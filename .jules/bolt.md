## 2025-02-16 - Parallelizing I/O-bound Trading Operations
**Learning:** Sequential loops for API-dependent tasks (like fetching midpoints or placing orders) create significant latency that grows linearly with the number of positions/signals. Using `asyncio.gather` with a `Semaphore` allows for controlled concurrency, respecting rate limits while reducing total execution time to approximately the latency of a single request (or N/limit requests).
**Action:** Always prefer `asyncio.gather` with a `Semaphore` for batch API operations.
