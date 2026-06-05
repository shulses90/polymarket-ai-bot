import asyncio
import time
from typing import Optional, List
from unittest.mock import MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType, StrategySignal
from config.models import Market, MarketCategory, OrderSide
from datetime import datetime

class MockStrategy(BaseStrategy):
    async def evaluate(self, market: Market, prediction: Optional[None] = None) -> Optional[StrategySignal]:
        # Simulate some work/latency
        await asyncio.sleep(0.1)
        return StrategySignal(
            strategy_type=self.strategy_type,
            market=market,
            prediction=None,
            action=OrderSide.BUY,
            is_yes=True,
            confidence=0.8,
            edge=0.1,
            recommended_size_pct=0.05
        )

async def run_benchmark():
    manager = StrategyManager()
    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.VALUE)
        manager.register(MockStrategy(config))

    market = Market(
        id="test", question="Test?", description="",
        category=MarketCategory.CRYPTO, end_date=datetime.now(),
        token_yes_id="", token_no_id="", yes_price=0.5, no_price=0.5,
        volume_24h=10000, total_volume=100000, liquidity=20000, is_active=True
    )

    print(f"Benchmarking evaluate_market with {len(manager.strategies)} strategies...")
    start = time.perf_counter()
    signals = await manager.evaluate_market(market)
    end = time.perf_counter()

    duration = end - start
    print(f"Duration: {duration:.4f} seconds")
    print(f"Signals generated: {len(signals)}")
    return duration

if __name__ == "__main__":
    asyncio.run(run_benchmark())
