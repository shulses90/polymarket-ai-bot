# ⚡ BOLT'S JOURNAL - PERFORMANCE OPTIMIZATIONS

## 2026-04-05 - [TradeManager: Concurrent Price Fetching]
**Learning:** Sequential network calls in a loop (e.g., position updates) create linear bottlenecks. For a trading bot with multiple open positions, this significantly increases cycle time and risks using stale data for late positions.
**Impact:** ~90% reduction in `check_and_update_positions` cycle time (from ~1.01s to ~0.11s for 10 positions with 100ms latency simulation).
**Action:** Always use `asyncio.gather(return_exceptions=True)` when fetching data for multiple independent entities in a single step.

---
*Bolt ⚡ - Speed is a feature.*
