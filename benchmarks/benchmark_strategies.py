
import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add current directory to path to allow imports
sys.path.append(os.getcwd())

from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType

class MockStrategy(BaseStrategy):
    def __init__(self, name, latency=0.1):
        config = StrategyConfig(name=name, strategy_type=StrategyType.MOMENTUM)
        super().__init__(config)
        self.latency = latency

    async def evaluate(self, market, prediction=None):
        await asyncio.sleep(self.latency)
        return None

async def benchmark():
    num_strategies = 5
    latency = 0.1
    manager = StrategyManager()

    for i in range(num_strategies):
        manager.register(MockStrategy(f"strat_{i}", latency=latency))

    market = MagicMock()

    print(f"Benchmarking StrategyManager with {num_strategies} strategies and {latency}s latency per call...")

    start_time = time.perf_counter()
    await manager.evaluate_market(market)
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Execution time: {duration:.4f}s")
    print(f"Expected sequential time: ~{num_strategies * latency:.1f}s")

if __name__ == "__main__":
    asyncio.run(benchmark())
