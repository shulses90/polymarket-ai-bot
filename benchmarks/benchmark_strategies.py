import asyncio
import time
import logging
from datetime import datetime
from typing import List, Optional
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType, StrategySignal
from config.models import Market, MarketCategory

# Mocking a concrete strategy
class MockStrategy(BaseStrategy):
    def __init__(self, config: StrategyConfig, latency: float = 0.1):
        super().__init__(config)
        self.latency = latency

    async def evaluate(self, market: Market, prediction: Optional[any] = None) -> Optional[StrategySignal]:
        await asyncio.sleep(self.latency)
        return None # Return None just to avoid creating complex StrategySignal objects

async def run_benchmark():
    sm = StrategyManager()

    # Register 5 strategies, each with 100ms latency
    for i in range(5):
        config = StrategyConfig(name=f"strat_{i}", strategy_type=StrategyType.MOMENTUM)
        sm.register(MockStrategy(config, latency=0.1))

    market = Market(
        id="1",
        question="Will it rain?",
        description="Rain test",
        category=MarketCategory.CRYPTO,
        end_date=datetime.now(),
        token_yes_id="yes_token",
        token_no_id="no_token",
        yes_price=0.5,
        no_price=0.5,
        is_active=True
    )

    print("Starting parallel evaluation (New implementation)...")
    start = time.perf_counter()
    results = await sm.evaluate_market(market)
    end = time.perf_counter()
    par_time = end - start
    print(f"Parallel: {len(results)} signals in {par_time:.4f}s")

    # Simulate sequential for comparison
    print("\nSimulating sequential evaluation (Old implementation)...")
    start = time.perf_counter()
    for strategy in sm.strategies.values():
        await MockStrategy.evaluate(strategy, market)
    end = time.perf_counter()
    seq_time = end - start
    print(f"Sequential: 0 signals in {seq_time:.4f}s")

    improvement = (seq_time - par_time) / seq_time * 100
    print(f"\nMeasured Speedup: {improvement:.1f}%")

if __name__ == "__main__":
    # Ensure PYTHONPATH is set to current directory
    import sys
    import os
    sys.path.append(os.getcwd())

    asyncio.run(run_benchmark())
