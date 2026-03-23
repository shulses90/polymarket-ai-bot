## 2025-05-22 - Parallelization of API calls in Position Updates
**Learning:** Sequential network calls (like fetching prices for multiple positions) create a linear bottleneck in the trading cycle. For 10 positions with 200ms latency, the update takes 2 seconds. Parallelizing with `asyncio.gather` and a semaphore reduces this to the time of a single (or few) calls.
**Action:** Always look for loops containing `await` on network-bound operations and consider parallelizing them with `asyncio.gather` and appropriate rate-limiting (semaphores).
