
import asyncio
import pytest
from unittest.mock import MagicMock
from strategies.base_strategy import StrategyManager, BaseStrategy, StrategyConfig, StrategyType, StrategySignal
from config.models import Market, MarketCategory, OrderSide

class MockStrategy(BaseStrategy):
    async def evaluate(self, market, prediction=None):
        if self.name == "FailingStrategy":
            raise Exception("Strategy failed")

        await asyncio.sleep(0.01)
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

@pytest.mark.asyncio
async def test_evaluate_market_parallel_success():
    manager = StrategyManager()

    # Register 3 strategies
    for i in range(3):
        config = StrategyConfig(
            name=f"Strategy_{i}",
            strategy_type=StrategyType.VALUE,
            enabled=True
        )
        manager.register(MockStrategy(config))

    market = Market(
        id="m1",
        question="Test?",
        description="",
        category=MarketCategory.OTHER,
        end_date=MagicMock(),
        token_yes_id="y1",
        token_no_id="n1",
        yes_price=0.5,
        no_price=0.5
    )

    signals = await manager.evaluate_market(market)
    assert len(signals) == 3
    for signal in signals:
        assert isinstance(signal, StrategySignal)

@pytest.mark.asyncio
async def test_evaluate_market_parallel_with_failure():
    manager = StrategyManager()

    # One successful strategy
    config1 = StrategyConfig(
        name="SuccessStrategy",
        strategy_type=StrategyType.VALUE,
        enabled=True
    )
    manager.register(MockStrategy(config1))

    # One failing strategy
    config2 = StrategyConfig(
        name="FailingStrategy",
        strategy_type=StrategyType.VALUE,
        enabled=True
    )
    manager.register(MockStrategy(config2))

    market = Market(
        id="m1",
        question="Test?",
        description="",
        category=MarketCategory.OTHER,
        end_date=MagicMock(),
        token_yes_id="y1",
        token_no_id="n1",
        yes_price=0.5,
        no_price=0.5
    )

    # Should still get 1 signal despite the failure
    signals = await manager.evaluate_market(market)
    assert len(signals) == 1
    assert signals[0].strategy_type == StrategyType.VALUE

@pytest.mark.asyncio
async def test_evaluate_market_none_enabled():
    manager = StrategyManager()

    config = StrategyConfig(
        name="DisabledStrategy",
        strategy_type=StrategyType.VALUE,
        enabled=False
    )
    manager.register(MockStrategy(config))

    market = Market(
        id="m1",
        question="Test?",
        description="",
        category=MarketCategory.OTHER,
        end_date=MagicMock(),
        token_yes_id="y1",
        token_no_id="n1",
        yes_price=0.5,
        no_price=0.5
    )

    signals = await manager.evaluate_market(market)
    assert len(signals) == 0
