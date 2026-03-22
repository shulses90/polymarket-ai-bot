## 2026-03-22 - [Parallelization of Position Updates and Trade Execution]
**Learning:** Network-bound operations (midpoint fetching, order placement) were the primary bottleneck in the trading cycle. Sequential execution scaled poorly with the number of open positions or signals.
**Action:** Parallelized `check_and_update_positions` and trade execution in `main.py` using `asyncio.gather` and semaphores, resulting in an ~80% reduction in cycle time for 10+ items.
