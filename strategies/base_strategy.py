"""
Base Strategy - Classe abstraite pour toutes les stratégies
============================================================
Pattern commun pour les stratégies de trading.
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

from config.models import Market, Signal, Prediction, OrderSide


class StrategyType(str, Enum):
    """Types de stratégies disponibles"""
    MOMENTUM = "momentum"
    VALUE = "value"
    NEWS_CATALYST = "news_catalyst"
    ARBITRAGE = "arbitrage"


@dataclass
class StrategyConfig:
    """Configuration d'une stratégie"""
    name: str
    strategy_type: StrategyType
    
    # Activation
    enabled: bool = True
    
    # Seuils
    min_confidence: float = 0.70
    min_edge: float = 0.05
    min_expected_value: float = 0.01
    
    # Sizing
    max_position_pct: float = 0.10  # % du capital max par position
    kelly_fraction: float = 0.25   # Fraction de Kelly à utiliser
    
    # Filtres
    min_volume_24h: float = 5000.0
    min_liquidity: float = 10000.0
    allowed_categories: List[str] = field(default_factory=lambda: ["politics", "crypto", "sports"])
    
    # Timing
    min_hours_to_resolution: float = 6.0
    max_hours_to_resolution: float = 720.0  # 30 jours


@dataclass
class StrategySignal:
    """Signal généré par une stratégie"""
    strategy_type: StrategyType
    market: Market
    prediction: Optional[Prediction]
    
    # Recommandation
    action: OrderSide
    is_yes: bool
    confidence: float
    edge: float
    
    # Sizing
    recommended_size_pct: float
    
    # Métadonnées
    reasoning: str = ""
    created_at: datetime = field(default_factory=datetime.now)


class BaseStrategy(ABC):
    """
    Classe de base pour les stratégies de trading.
    
    Chaque stratégie:
    - Évalue si un marché est intéressant
    - Génère un signal si les conditions sont remplies
    - Calcule le sizing optimal
    """
    
    def __init__(self, config: StrategyConfig):
        self.config = config
        self.logger = logging.getLogger(f"strategy.{config.name}")
    
    @property
    def name(self) -> str:
        return self.config.name
    
    @property
    def strategy_type(self) -> StrategyType:
        return self.config.strategy_type
    
    @abstractmethod
    async def evaluate(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> Optional[StrategySignal]:
        """
        Évalue un marché et génère un signal si approprié.
        
        Args:
            market: Le marché à évaluer
            prediction: Prédiction AI si disponible
        
        Returns:
            StrategySignal si un trade est recommandé, None sinon
        """
        pass
    
    def passes_filters(self, market: Market) -> tuple[bool, str]:
        """
        Vérifie les filtres de base.
        
        Returns:
            (passes, reason)
        """
        # Volume
        if market.volume_24h < self.config.min_volume_24h:
            return False, f"Volume trop faible: {market.volume_24h}"
        
        # Liquidité
        if market.liquidity < self.config.min_liquidity:
            return False, f"Liquidité trop faible: {market.liquidity}"
        
        # Catégorie
        if market.category.value not in self.config.allowed_categories:
            return False, f"Catégorie non autorisée: {market.category}"
        
        # Temps avant résolution
        hours = market.time_to_resolution
        if hours < self.config.min_hours_to_resolution:
            return False, f"Trop proche de la résolution: {hours:.1f}h"
        if hours > self.config.max_hours_to_resolution:
            return False, f"Trop loin de la résolution: {hours:.1f}h"
        
        # Prix valides
        if market.yes_price < 0.02 or market.yes_price > 0.98:
            return False, f"Prix extrême: {market.yes_price}"
        
        return True, "OK"
    
    def calculate_edge(
        self,
        our_probability: float,
        market_price: float,
    ) -> float:
        """Calcule l'edge entre notre estimation et le marché"""
        return our_probability - market_price
    
    def calculate_ev(
        self,
        probability: float,
        price: float,
    ) -> float:
        """Calcule l'Expected Value"""
        # EV = P(win) * profit - P(lose) * loss
        profit_if_win = 1 - price
        loss_if_lose = price
        return (probability * profit_if_win) - ((1 - probability) * loss_if_lose)
    
    def calculate_kelly(
        self,
        probability: float,
        price: float,
    ) -> float:
        """Calcule la fraction Kelly optimale"""
        if price <= 0 or price >= 1:
            return 0.0
        
        odds = (1 - price) / price
        kelly = (probability * odds - (1 - probability)) / odds
        
        # Appliquer la fraction configurée
        return max(0, kelly * self.config.kelly_fraction)


class StrategyManager:
    """
    Gestionnaire des stratégies.
    
    Permet d'exécuter plusieurs stratégies sur un même marché
    et de combiner leurs signaux.
    """
    
    def __init__(self):
        self.strategies: Dict[str, BaseStrategy] = {}
        self.logger = logging.getLogger("strategy_manager")
    
    def register(self, strategy: BaseStrategy) -> None:
        """Enregistre une stratégie"""
        self.strategies[strategy.name] = strategy
        self.logger.info(f"Registered strategy: {strategy.name}")
    
    def get_strategy(self, name: str) -> Optional[BaseStrategy]:
        """Récupère une stratégie par nom"""
        return self.strategies.get(name)
    
    async def evaluate_market(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> List[StrategySignal]:
        """
        Évalue un marché avec toutes les stratégies actives en parallèle.
        
        Returns:
            Liste des signaux générés
        """
        active_strategies = [
            s for s in self.strategies.values()
            if s.config.enabled
        ]
        
        if not active_strategies:
            return []

        # Création des tâches pour évaluation parallèle
        tasks = [
            strategy.evaluate(market, prediction)
            for strategy in active_strategies
        ]

        # Exécution parallèle avec asyncio.gather
        # return_exceptions=True permet de ne pas bloquer si une stratégie échoue
        results = await asyncio.gather(*tasks, return_exceptions=True)

        signals = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"Strategy {active_strategies[i].name} error: {result}")
                continue
            
            if result:
                signals.append(result)
        
        return signals

    async def evaluate_all(self, market: Market, prediction: Optional[Prediction] = None) -> List[StrategySignal]:
        """Alias pour evaluate_market (pour compatibilité avec les tests legacy)"""
        return await self.evaluate_market(market, prediction)
    
    @property
    def active_strategies(self) -> List[str]:
        """Liste des stratégies actives"""
        return [
            s.name for s in self.strategies.values()
            if s.config.enabled
        ]
