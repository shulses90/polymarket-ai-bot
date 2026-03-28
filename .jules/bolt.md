# Bolt's Journal - Performance Optimizations

## 2026-03-28 - Parallelize position price updates
**Learning:** Sequential network-bound I/O in a loop is a major bottleneck. For 10 positions with 100ms latency, it takes >1.0s. Using `asyncio.gather` reduces this to ~0.10s.
**Action:** Always look for sequential `await` in loops that perform network requests. Parallelize them while ensuring state updates remain sequential if thread/lock safety is a concern.

## Performance Impact
- **Target:** `TradeManager.check_and_update_positions`
- **Optimization:** Concurrent price fetching using `asyncio.gather(return_exceptions=True)`.
- **Measured Gain:** ~90% reduction in cycle time (from ~1.0s to ~0.10s for 10 positions).
- **Verification:** `tests/benchmark_bolt.py` confirmed the actual parallel performance.
