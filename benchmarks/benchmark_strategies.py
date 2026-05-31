import asyncio
import time
from typing import Optional, List
from strategies.base_strategy import BaseStrategy, StrategyConfig, StrategyType, StrategySignal, StrategyManager
from config.models import Market, MarketCategory, Prediction
from datetime import datetime, timedelta

class SlowStrategy(BaseStrategy):
    async def evaluate(self, market: Market, prediction: Optional[Prediction] = None) -> Optional[StrategySignal]:
        await asyncio.sleep(0.1)  # Simulate some I/O or heavy computation
        return None

async def run_benchmark():
    manager = StrategyManager()
    for i in range(5):
        config = StrategyConfig(name=f"slow_{i}", strategy_type=StrategyType.VALUE)
        manager.register(SlowStrategy(config))

    market = Market(
        id="test",
        question="Test?",
        description="Test",
        category=MarketCategory.POLITICS,
        end_date=datetime.now() + timedelta(days=7),
        token_yes_id="yes",
        token_no_id="no",
        yes_price=0.5,
        no_price=0.5,
        is_active=True
    )

    print(f"Evaluating market with {len(manager.strategies)} slow strategies...")

    start = time.perf_counter()
    await manager.evaluate_market(market)
    end = time.perf_counter()

    print(f"Total evaluation time: {end - start:.4f}s")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
