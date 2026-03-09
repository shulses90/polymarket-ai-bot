# Bolt's Performance Journal

## 2026-03-09 - Parallelizing Market Data Fetches
**Learning:** Sequential price fetching for multiple open positions created a linear bottleneck (O(n)). By using `asyncio.gather` with a `Semaphore`, we can achieve near-constant time (O(1)) for reasonably sized portfolios while respecting API rate limits.
**Action:** Always look for sequential I/O loops in services and parallelize them using `asyncio.gather` and `asyncio.Semaphore` for network-bound tasks.

## 2026-03-09 - Hybrid Concurrency Pattern for State Management
**Learning:** While network-bound tasks should be parallelized, state updates (especially those involving file I/O or shared locks) should remain sequential within the loop to avoid lock contention and redundant disk writes (e.g., multiple `save()` calls).
**Action:** Parallelize the "Fetch" phase, then process the "Update" phase sequentially to maintain data integrity and minimize overhead.
