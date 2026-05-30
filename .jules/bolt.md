# Bolt Performance Journal

## 2025-05-30 - [Parallel Data Collection in AI Brain]
**Learning:** Sequential async I/O-bound operations in the AI Brain data collection stage were causing significant cycle latency. Using `asyncio.gather` reduced execution time from ~300ms to ~100ms in simulated scenarios with multiple data sources.
**Action:** Always check for independent async tasks in the trading cycle (Data collection, Strategy evaluation, Position updates) and parallelize them where possible using `asyncio.gather`.
