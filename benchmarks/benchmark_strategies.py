
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock

from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType

# Setup minimal logging
logging.basicConfig(level=logging.INFO)

class MockStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        # Simulate 100ms processing time (e.g. some complex logic or small API call)
        await asyncio.sleep(0.1)
        return None

async def benchmark_strategies():
    sm = StrategyManager()

    # Register 5 mock strategies
    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.MOMENTUM)
        sm.register(MockStrategy(config))

    market = MagicMock()

    print(f"Benchmarking evaluate_market with {len(sm.strategies)} strategies...")
    start_time = time.perf_counter()
    await sm.evaluate_market(market)
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total duration: {duration:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_strategies())
