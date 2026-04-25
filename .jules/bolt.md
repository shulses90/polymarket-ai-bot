## 2026-04-25 - [Concurrent Position Updates]
**Learning:** Sequential I/O-bound operations in position management (like fetching midpoint prices for 10+ positions) created a linear bottleneck. Parallelizing these calls with asyncio.gather(return_exceptions=True) reduced cycle time by ~90% while maintaining safety.
**Action:** Always look for sequential network requests in loops, especially in 'manager' services, and convert them to concurrent tasks using asyncio.gather with exception handling.
