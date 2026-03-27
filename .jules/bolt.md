## 2026-03-27 - [Parallelized Position Updates]
**Learning:** Parallelizing network-bound tasks (like midpoint price fetching) using `asyncio.gather` significantly reduces cycle time. However, when using `asyncio.gather`, it's critical to use `return_exceptions=True` if you want to avoid a single failure blocking the entire batch.
**Action:** Always use `return_exceptions=True` in `asyncio.gather` for independent tasks and check the result types in the subsequent loop.
