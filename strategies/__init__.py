# Strategies Module
from .base_strategy import (
    BaseStrategy,
    StrategyConfig,
    StrategySignal,
    StrategyType,
    StrategyManager,
)
from .momentum_strategy import MomentumStrategy, create_momentum_strategy
from .value_strategy import ValueStrategy, create_value_strategy
from .news_catalyst_strategy import NewsCatalystStrategy, create_news_catalyst_strategy
from .arbitrage_strategy import ArbitrageStrategy, create_arbitrage_strategy

__all__ = [
    # Base
    "BaseStrategy",
    "StrategyConfig",
    "StrategySignal",
    "StrategyType",
    "StrategyManager",
    # Strategies
    "MomentumStrategy",
    "ValueStrategy",
    "NewsCatalystStrategy",
    "ArbitrageStrategy",
    # Factories
    "create_momentum_strategy",
    "create_value_strategy",
    "create_news_catalyst_strategy",
    "create_arbitrage_strategy",
]


def create_all_strategies() -> StrategyManager:
    """
    Crée un StrategyManager avec toutes les stratégies activées.
    """
    manager = StrategyManager()
    
    manager.register(create_momentum_strategy())
    manager.register(create_value_strategy())
    manager.register(create_news_catalyst_strategy())
    manager.register(create_arbitrage_strategy())
    
    return manager
