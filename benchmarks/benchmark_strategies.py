
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType
from config.models import Market, MarketCategory
from datetime import datetime, timedelta

class MockStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        # Simulate network/LLM latency
        await asyncio.sleep(0.1)
        return MagicMock()

async def benchmark_strategies():
    sm = StrategyManager()

    # Register 5 mock strategies
    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.VALUE)
        strategy = MockStrategy(config)
        sm.register(strategy)

    market = Market(
        id="m1",
        question="Test?",
        description="",
        category=MarketCategory.POLITICS,
        end_date=datetime.now() + timedelta(days=1),
        token_yes_id="y",
        token_no_id="n",
        yes_price=0.5,
        no_price=0.5,
        volume_24h=10000,
        liquidity=10000,
        is_active=True
    )

    print(f"Benchmarking StrategyManager.evaluate_market with {len(sm.strategies)} strategies...")

    start_time = time.time()
    signals = await sm.evaluate_market(market)
    end_time = time.time()

    print(f"Sequential duration: {end_time - start_time:.4f} seconds")
    print(f"Signals generated: {len(signals)}")

if __name__ == "__main__":
    asyncio.run(benchmark_strategies())
