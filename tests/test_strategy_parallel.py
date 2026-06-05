import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType, StrategySignal
from config.models import Market, MarketCategory, OrderSide
from datetime import datetime

class MockStrategy(BaseStrategy):
    async def evaluate(self, market: Market, prediction=None):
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

@pytest.mark.asyncio
async def test_strategy_manager_parallel_evaluation():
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

    import time
    start = time.perf_counter()
    signals = await manager.evaluate_market(market)
    end = time.perf_counter()

    # Sequential would take > 0.5s, parallel should take ~0.1s
    assert end - start < 0.2
    assert len(signals) == 5

@pytest.mark.asyncio
async def test_strategy_manager_error_handling():
    class FailingStrategy(BaseStrategy):
        async def evaluate(self, market, prediction=None):
            raise Exception("Strategy failure")

    manager = StrategyManager()
    config1 = StrategyConfig(name="fail", strategy_type=StrategyType.VALUE)
    manager.register(FailingStrategy(config1))

    config2 = StrategyConfig(name="success", strategy_type=StrategyType.VALUE)
    manager.register(MockStrategy(config2))

    market = MagicMock()

    signals = await manager.evaluate_market(market)

    # Should still return signal from success strategy despite failure in the other
    assert len(signals) == 1
    assert signals[0].strategy_type == StrategyType.VALUE
