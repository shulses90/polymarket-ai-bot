## 2026-05-06 - [Parallelization of Position Updates]
**Learning:** Sequential I/O in loops is a major bottleneck in trading bots. Using `asyncio.gather` for price updates and state management reduces latency from O(N) to O(1) relative to the number of positions.
**Action:** Always look for loops containing `await` calls that can be parallelized, especially when dealing with external API calls like CLOB midpoint prices.
