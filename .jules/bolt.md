## 2024-04-22 - Parallel API Calls in Position Management
**Learning:** Sequential I/O in loops is a major bottleneck in trading bots. Parallelizing price fetching for $N$ positions reduces latency from $O(N \times L)$ to $O(L)$.
**Action:** Use `asyncio.gather(return_exceptions=True)` for independent network requests in loops, and always handle the resulting exceptions/null values.
