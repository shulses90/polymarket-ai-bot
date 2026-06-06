
import asyncio
import time
from unittest.mock import MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType

async def benchmark_strategies():
    sm = StrategyManager()

    class SlowStrategy(BaseStrategy):
        async def evaluate(self, market, prediction=None):
            await asyncio.sleep(0.1)
            return None

    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.MOMENTUM)
        sm.register(SlowStrategy(config))

    market = MagicMock()

    print("Benchmarking StrategyManager.evaluate_market (sequential)...")
    start_time = time.time()
    await sm.evaluate_market(market)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    # Expected: ~0.5s
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_strategies())
