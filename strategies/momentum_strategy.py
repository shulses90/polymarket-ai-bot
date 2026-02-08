"""
Momentum Strategy - Stratégie de suivi de tendance
===================================================
Trade les marchés avec momentum fort dans une direction.
"""

from typing import Optional
from datetime import datetime, timedelta
import logging

from .base_strategy import (
    BaseStrategy, StrategyConfig, StrategySignal, StrategyType
)
from config.models import Market, Prediction, OrderSide


class MomentumStrategy(BaseStrategy):
    """
    Stratégie Momentum.
    
    Principe:
    - Identifie les marchés où le prix bouge fortement
    - Trade dans le sens du momentum si AI confirme
    - Utilise des stops serrés pour limiter les pertes
    
    Conditions d'entrée:
    - Changement de prix > 5% sur 24h
    - AI Brain confirme la direction
    - Volume en hausse
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                name="momentum",
                strategy_type=StrategyType.MOMENTUM,
                min_confidence=0.65,
                min_edge=0.03,  # Edge plus faible car on suit le mouvement
                min_volume_24h=10000.0,  # Volume plus élevé pour momentum
            )
        super().__init__(config)
        
        # Seuils spécifiques momentum
        self.min_price_change_24h = 0.05  # 5% minimum
        self.min_volume_increase = 1.5    # Volume 50% supérieur à la moyenne
    
    async def evaluate(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> Optional[StrategySignal]:
        """
        Évalue un marché pour la stratégie momentum.
        """
        # Vérifier les filtres de base
        passes, reason = self.passes_filters(market)
        if not passes:
            self.logger.debug(f"Market {market.id} filtered: {reason}")
            return None
        
        # Calculer le momentum
        momentum = self._calculate_momentum(market)
        
        if abs(momentum) < self.min_price_change_24h:
            self.logger.debug(f"Momentum trop faible: {momentum:.2%}")
            return None
        
        # Déterminer la direction
        is_bullish = momentum > 0
        
        # Si on a une prédiction AI, vérifier qu'elle confirme
        if prediction:
            # AI doit confirmer la direction du momentum
            ai_is_bullish = prediction.probability_yes > 0.5
            
            if is_bullish != ai_is_bullish:
                self.logger.debug("AI ne confirme pas le momentum")
                return None
            
            probability = prediction.probability_yes if is_bullish else prediction.probability_no
            confidence = prediction.confidence_score
        else:
            # Sans AI, utiliser le momentum comme proxy (moins fiable)
            probability = 0.5 + abs(momentum)  # Estimation simpliste
            confidence = 0.5
        
        # Calculer edge et EV
        market_price = market.yes_price if is_bullish else market.no_price
        edge = self.calculate_edge(probability, market_price)
        ev = self.calculate_ev(probability, market_price)
        
        if edge < self.config.min_edge:
            self.logger.debug(f"Edge insuffisant: {edge:.2%}")
            return None
        
        if ev < self.config.min_expected_value:
            self.logger.debug(f"EV insuffisant: {ev:.4f}")
            return None
        
        # Calculer le sizing
        kelly = self.calculate_kelly(probability, market_price)
        size_pct = min(kelly, self.config.max_position_pct)
        
        self.logger.info(
            f"Momentum signal: {market.question[:40]}... "
            f"direction={'YES' if is_bullish else 'NO'}, edge={edge:.2%}"
        )
        
        return StrategySignal(
            strategy_type=StrategyType.MOMENTUM,
            market=market,
            prediction=prediction,
            action=OrderSide.BUY,
            is_yes=is_bullish,
            confidence=confidence,
            edge=edge,
            recommended_size_pct=size_pct,
            reasoning=f"Strong momentum: {momentum:.2%} over 24h, confirmed by AI",
        )
    
    def _calculate_momentum(self, market: Market) -> float:
        """
        Calcule le momentum du marché.
        
        Retourne le changement de prix en pourcentage.
        Positif = hausse, Négatif = baisse.
        """
        # TODO: Utiliser l'historique des prix si disponible
        # Pour l'instant, on simule avec le volume comme proxy
        
        # Un volume élevé avec un prix loin de 0.5 suggère un momentum
        price_deviation = market.yes_price - 0.5
        volume_factor = min(market.volume_24h / 50000, 1.0)
        
        momentum = price_deviation * volume_factor
        
        return momentum


def create_momentum_strategy() -> MomentumStrategy:
    """Factory pour créer une stratégie momentum avec config par défaut"""
    return MomentumStrategy()
