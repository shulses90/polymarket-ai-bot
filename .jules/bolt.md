## 2025-05-23 - [Parallelization Pattern]
**Learning:** The codebase already had a pattern for parallel execution in `TradeManager.execute_multiple_signals` using semaphores, but it was not utilized in the main execution loop in `main.py`. Identifying and reusing existing parallelization utilities is more efficient and maintainable than re-implementing them.
**Action:** Always check service classes for existing "multiple" or "batch" methods before implementing parallel loops in the orchestrator or main entry point.
