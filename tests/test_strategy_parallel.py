
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType
from config.models import Market

class FastStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        return MagicMock(name="signal")

class FailingStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        raise ValueError("Simulated failure")

@pytest.mark.asyncio
async def test_evaluate_market_parallel_success():
    manager = StrategyManager()
    s1 = FastStrategy(StrategyConfig(name="s1", strategy_type=StrategyType.MOMENTUM))
    s2 = FastStrategy(StrategyConfig(name="s2", strategy_type=StrategyType.VALUE))
    manager.register(s1)
    manager.register(s2)

    market = MagicMock(spec=Market)
    market.id = "m1"

    signals = await manager.evaluate_market(market)
    assert len(signals) == 2

@pytest.mark.asyncio
async def test_evaluate_market_parallel_partial_failure():
    manager = StrategyManager()
    s1 = FastStrategy(StrategyConfig(name="s1", strategy_type=StrategyType.MOMENTUM))
    s2 = FailingStrategy(StrategyConfig(name="s2", strategy_type=StrategyType.VALUE))
    manager.register(s1)
    manager.register(s2)

    market = MagicMock(spec=Market)
    market.id = "m1"

    # Should not raise exception
    signals = await manager.evaluate_market(market)
    assert len(signals) == 1
