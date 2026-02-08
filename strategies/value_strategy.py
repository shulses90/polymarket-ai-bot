"""
Value Strategy - Stratégie de recherche de valeur
=================================================
Identifie les marchés sous-évalués par rapport à l'estimation AI.
"""

from typing import Optional
import logging

from .base_strategy import (
    BaseStrategy, StrategyConfig, StrategySignal, StrategyType
)
from config.models import Market, Prediction, OrderSide


class ValueStrategy(BaseStrategy):
    """
    Stratégie Value.
    
    Principe:
    - Trouve les marchés où le prix de marché diverge de notre estimation
    - Requiert une prédiction AI solide
    - Trade l'écart jusqu'à convergence
    
    Conditions d'entrée:
    - Edge minimum de 8% (notre estimation vs marché)
    - Confidence AI élevée (>75%)
    - Temps suffisant avant résolution pour convergence
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                name="value",
                strategy_type=StrategyType.VALUE,
                min_confidence=0.75,  # Confiance élevée requise
                min_edge=0.08,        # Edge minimum 8%
                min_expected_value=0.02,
                min_hours_to_resolution=24.0,  # Min 1 jour
                max_position_pct=0.15,  # Positions plus grosses car plus confiant
            )
        super().__init__(config)
    
    async def evaluate(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> Optional[StrategySignal]:
        """
        Évalue un marché pour la stratégie value.
        Requiert une prédiction AI.
        """
        # Cette stratégie NÉCESSITE une prédiction AI
        if prediction is None:
            self.logger.debug("Value strategy requires AI prediction")
            return None
        
        # Vérifier les filtres de base
        passes, reason = self.passes_filters(market)
        if not passes:
            self.logger.debug(f"Market {market.id} filtered: {reason}")
            return None
        
        # Vérifier la confidence AI
        if prediction.confidence_score < self.config.min_confidence:
            self.logger.debug(
                f"Confidence trop faible: {prediction.confidence_score:.2%}"
            )
            return None
        
        # Calculer l'edge pour les deux côtés
        edge_yes = prediction.probability_yes - market.yes_price
        edge_no = prediction.probability_no - market.no_price
        
        # Choisir le meilleur côté
        if abs(edge_yes) > abs(edge_no):
            is_yes = True
            edge = edge_yes
            probability = prediction.probability_yes
            market_price = market.yes_price
        else:
            is_yes = False
            edge = edge_no
            probability = prediction.probability_no
            market_price = market.no_price
        
        # Vérifier l'edge minimum
        if edge < self.config.min_edge:
            self.logger.debug(f"Edge insuffisant: {edge:.2%}")
            return None
        
        # Calculer EV
        ev = self.calculate_ev(probability, market_price)
        
        if ev < self.config.min_expected_value:
            self.logger.debug(f"EV insuffisant: {ev:.4f}")
            return None
        
        # Calculer le sizing avec Kelly
        kelly = self.calculate_kelly(probability, market_price)
        size_pct = min(kelly, self.config.max_position_pct)
        
        # Bonus: augmenter légèrement si l'edge est très élevé
        if edge > 0.15:  # >15% edge
            size_pct = min(size_pct * 1.2, self.config.max_position_pct)
        
        self.logger.info(
            f"Value signal: {market.question[:40]}... "
            f"side={'YES' if is_yes else 'NO'}, edge={edge:.2%}, "
            f"confidence={prediction.confidence_score:.2%}"
        )
        
        return StrategySignal(
            strategy_type=StrategyType.VALUE,
            market=market,
            prediction=prediction,
            action=OrderSide.BUY,
            is_yes=is_yes,
            confidence=prediction.confidence_score,
            edge=edge,
            recommended_size_pct=size_pct,
            reasoning=self._build_reasoning(prediction, edge),
        )
    
    def _build_reasoning(self, prediction: Prediction, edge: float) -> str:
        """Construit l'explication du signal"""
        factors = prediction.key_factors[:3] if prediction.key_factors else []
        factors_str = ", ".join(factors) if factors else "AI analysis"
        
        return (
            f"Value opportunity: {edge:.1%} edge based on {factors_str}. "
            f"AI confidence: {prediction.confidence_score:.0%}"
        )


def create_value_strategy() -> ValueStrategy:
    """Factory pour créer une stratégie value avec config par défaut"""
    return ValueStrategy()
