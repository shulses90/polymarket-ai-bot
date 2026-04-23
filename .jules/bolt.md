## 2025-04-23 - Parallel Strategy Evaluation
**Learning:** Sequential evaluation of multiple trading strategies is a major bottleneck as the number of strategies grows. Using `asyncio.gather(return_exceptions=True)` allows for concurrent execution, reducing the cycle time to the duration of the slowest strategy.
**Action:** Always look for O(n) sequential await loops in managers and convert them to parallel execution when the tasks are independent.
