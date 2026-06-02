
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType, StrategySignal
from config.models import Market, MarketCategory, OrderSide

class MockStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        # Simulate some I/O or computation delay
        await asyncio.sleep(0.1)
        return StrategySignal(
            strategy_type=self.strategy_type,
            market=market,
            prediction=prediction,
            action=OrderSide.BUY,
            is_yes=True,
            confidence=0.8,
            edge=0.1,
            recommended_size_pct=0.05
        )

async def benchmark_evaluate_market():
    manager = StrategyManager()

    # Register 5 mock strategies
    for i in range(5):
        config = StrategyConfig(
            name=f"Strategy_{i}",
            strategy_type=StrategyType.VALUE,
            enabled=True
        )
        strategy = MockStrategy(config)
        manager.register(strategy)

    market = Market(
        id="m1",
        question="Will it rain?",
        description="",
        category=MarketCategory.OTHER,
        end_date=MagicMock(),
        token_yes_id="y1",
        token_no_id="n1",
        yes_price=0.5,
        no_price=0.5
    )

    print(f"Benchmarking evaluate_market with {len(manager.strategies)} strategies...")
    start_time = time.time()
    signals = await manager.evaluate_market(market)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    print(f"Signals generated: {len(signals)}")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_evaluate_market())
