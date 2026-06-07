
import asyncio
import time
import sys
from pathlib import Path

# Add root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from unittest.mock import MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType
from config.models import Market

class MockStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        await asyncio.sleep(0.1) # Simulate I/O or heavy computation
        return None

async def benchmark_strategy_manager():
    manager = StrategyManager()
    num_strategies = 5
    for i in range(num_strategies):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.MOMENTUM)
        manager.register(MockStrategy(config))

    market = MagicMock(spec=Market)
    market.id = "test_market"

    print(f"Benchmarking evaluate_market with {num_strategies} strategies...")
    start_time = time.time()
    await manager.evaluate_market(market)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    if duration >= num_strategies * 0.1:
        print("RESULT: Execution is SEQUENTIAL")
    else:
        print("RESULT: Execution is PARALLEL")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_strategy_manager())
