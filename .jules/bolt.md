## 2025-03-08 - Parallelize Position Updates
**Learning:** Sequential price fetching in the position update cycle is a significant O(N) bottleneck. For 10 positions with 100ms latency, it takes ~1.0s.
**Action:** Use `asyncio.gather` with a semaphore (e.g., `Semaphore(5)`) to parallelize network-bound price fetches while keeping state updates sequential for consistency. This reduced cycle time by ~80% (from 1.0s to 0.2s).
