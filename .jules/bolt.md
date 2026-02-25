# ⚡ Bolt's Performance Journal

## 2025-02-25 - Parallelizing Market Data Fetches
**Learning:** Sequential network requests in the trading cycle (e.g., fetching midpoints for 10+ positions) created a major bottleneck, taking >1s per cycle. Parallelizing these with `asyncio.gather` and a semaphore reduces this by ~80%.
**Action:** Always look for loops containing awaitable network calls and parallelize them with concurrency limits (semaphores) to respect rate limits while gaining speed.

## 2025-02-25 - Trade Execution Concurrency
**Learning:** Executing trading signals sequentially in the main loop can lead to missed opportunities if execution is slow. Using a dedicated `execute_multiple_signals` method with controlled concurrency (e.g., max 2) optimizes the "hot path" of the bot.
**Action:** Use batch execution methods for trading signals instead of simple loops to minimize the time between signal generation and order placement.
