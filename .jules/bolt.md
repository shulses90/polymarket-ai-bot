## 2026-03-05 - Parallelizing Network I/O in High-Concurrency Loops
**Learning:** In asynchronous trading loops, parallelizing network-bound tasks (like fetching market prices) while keeping state-bound updates (like updating local storage) sequential significantly improves performance without introducing complex lock contention or redundant I/O operations.
**Action:** Use `asyncio.gather` with a `Semaphore` for API calls, followed by a sequential loop for state updates and risk management logic.
