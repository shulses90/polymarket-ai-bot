## 2026-04-27 - Parallel Data Collection in DataAgent
**Learning:** Sequential I/O in multi-agent pipelines significantly bottlenecks the first stage (Data Collection). Parallelizing these requests with `asyncio.gather(return_exceptions=True)` provides a ~66% speedup while ensuring robustness against individual source failures.
**Action:** Always check for sequential `await` calls in agent data-fetching methods and use parallel execution where possible.

## 2026-04-27 - Floating Point Precision in AI Brain Tests
**Learning:** Tests involving multiplications of probabilities (e.g., `0.8 * 0.9`) can fail due to floating-point precision (e.g., `0.7200000000000001` vs `0.72`).
**Action:** Use `pytest.approx()` for all floating-point assertions in AI Brain and strategy tests.
