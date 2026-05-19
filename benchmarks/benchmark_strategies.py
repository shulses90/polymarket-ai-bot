
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType
from config.models import Market, MarketCategory
from datetime import datetime

async def benchmark_evaluate_market():
    manager = StrategyManager()

    # Create 5 mock strategies with 100ms latency each
    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.MOMENTUM, enabled=True)
        strat = MagicMock(spec=BaseStrategy)
        strat.config = config
        strat.name = config.name

        # Simulate 100ms latency for each strategy evaluation
        async def mocked_evaluate(market, prediction=None):
            await asyncio.sleep(0.1)
            return None

        strat.evaluate = mocked_evaluate
        manager.register(strat)

    market = Market(
        id="m1",
        question="Will it rain?",
        description="",
        category=MarketCategory.OTHER,
        end_date=datetime.now(),
        token_yes_id="y",
        token_no_id="n",
        yes_price=0.5,
        no_price=0.5
    )

    print(f"Benchmarking evaluate_market with {len(manager.strategies)} strategies...")
    start_time = time.time()
    await manager.evaluate_market(market)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_evaluate_market())
