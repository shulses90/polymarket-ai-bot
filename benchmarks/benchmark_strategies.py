import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add root to sys.path
sys.path.append(os.getcwd())

from config.models import Market, MarketCategory, Prediction
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType

class SlowStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        await asyncio.sleep(0.1) # Simulate 100ms processing
        return None

async def benchmark_strategies():
    manager = StrategyManager()

    # Register 5 slow strategies
    for i in range(5):
        config = StrategyConfig(name=f"Slow{i}", strategy_type=StrategyType.MOMENTUM)
        strategy = SlowStrategy(config)
        manager.register(strategy)

    market = Market(
        id="m1", question="Q", description="D",
        category=MarketCategory.POLITICS,
        end_date=None, token_yes_id="y", token_no_id="n",
        yes_price=0.5, no_price=0.5
    )

    print(f"Evaluating market with {len(manager.strategies)} strategies sequentially...")
    start_time = time.perf_counter()
    await manager.evaluate_market(market)
    end_time = time.perf_counter()
    print(f"Sequential evaluation time: {end_time - start_time:.4f}s")

if __name__ == "__main__":
    asyncio.run(benchmark_strategies())
