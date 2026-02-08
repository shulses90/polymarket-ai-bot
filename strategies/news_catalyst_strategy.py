"""
News Catalyst Strategy - Stratégie basée sur les événements
============================================================
Trade les marchés suite à des news/événements impactants.
"""

from typing import Optional, List
from datetime import datetime, timedelta
import logging

from .base_strategy import (
    BaseStrategy, StrategyConfig, StrategySignal, StrategyType
)
from config.models import Market, Prediction, OrderSide


class NewsCatalystStrategy(BaseStrategy):
    """
    Stratégie News Catalyst.
    
    Principe:
    - Identifie les marchés impactés par des news récentes
    - Trade rapidement avant que le marché ne s'ajuste
    - Focus sur les catégories sensibles aux news
    
    Conditions d'entrée:
    - News catalyst identifié par l'AI
    - Marché pas encore ajusté au catalyst
    - Timing court (news fraîche < 6h)
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                name="news_catalyst",
                strategy_type=StrategyType.NEWS_CATALYST,
                min_confidence=0.70,
                min_edge=0.06,
                min_expected_value=0.015,
                min_hours_to_resolution=3.0,  # Peut être proche de la résolution
                max_position_pct=0.10,
                allowed_categories=["politics", "crypto", "sports", "entertainment"],
            )
        super().__init__(config)
        
        # Keywords indiquant un catalyst
        self.catalyst_keywords = [
            "breaking", "just announced", "confirmed", "official",
            "breaking news", "update", "latest", "developing",
            "reveals", "declares", "signed", "passed", "approved",
        ]
    
    async def evaluate(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> Optional[StrategySignal]:
        """
        Évalue un marché pour la stratégie news catalyst.
        """
        # Requiert une prédiction AI (qui contient l'analyse des news)
        if prediction is None:
            return None
        
        # Vérifier les filtres de base
        passes, reason = self.passes_filters(market)
        if not passes:
            return None
        
        # Vérifier s'il y a un catalyst dans le reasoning
        has_catalyst = self._detect_catalyst(prediction)
        
        if not has_catalyst:
            self.logger.debug(f"No news catalyst detected for {market.id}")
            return None
        
        # Le catalyst crée de l'urgence, donc on peut être moins strict
        adjusted_min_confidence = self.config.min_confidence - 0.05
        
        if prediction.confidence_score < adjusted_min_confidence:
            return None
        
        # Calculer l'edge
        edge_yes = prediction.probability_yes - market.yes_price
        edge_no = prediction.probability_no - market.no_price
        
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
        
        if edge < self.config.min_edge:
            return None
        
        # EV
        ev = self.calculate_ev(probability, market_price)
        if ev < self.config.min_expected_value:
            return None
        
        # Sizing - plus conservateur car news peuvent être volatile
        kelly = self.calculate_kelly(probability, market_price)
        size_pct = min(kelly * 0.8, self.config.max_position_pct)  # 80% du Kelly
        
        self.logger.info(
            f"News catalyst signal: {market.question[:40]}... "
            f"side={'YES' if is_yes else 'NO'}, edge={edge:.2%}"
        )
        
        return StrategySignal(
            strategy_type=StrategyType.NEWS_CATALYST,
            market=market,
            prediction=prediction,
            action=OrderSide.BUY,
            is_yes=is_yes,
            confidence=prediction.confidence_score,
            edge=edge,
            recommended_size_pct=size_pct,
            reasoning=f"News catalyst detected: {self._extract_catalyst(prediction)}",
        )
    
    def _detect_catalyst(self, prediction: Prediction) -> bool:
        """
        Détecte si la prédiction contient un catalyst.
        """
        text_to_check = prediction.reasoning.lower()
        
        # Vérifier les key factors aussi
        for factor in prediction.key_factors:
            text_to_check += " " + factor.lower()
        
        # Chercher les keywords
        for keyword in self.catalyst_keywords:
            if keyword in text_to_check:
                return True
        
        # Vérifier si les sources incluent des news récentes
        if "news" in prediction.sources_used:
            # Vérifier la confidence - si élevée après news, c'est un catalyst
            if prediction.confidence_score >= 0.80:
                return True
        
        return False
    
    def _extract_catalyst(self, prediction: Prediction) -> str:
        """
        Extrait le catalyst principal du reasoning.
        """
        # Prendre le premier key factor comme résumé
        if prediction.key_factors:
            return prediction.key_factors[0][:100]
        
        # Sinon, première phrase du reasoning
        if prediction.reasoning:
            first_sentence = prediction.reasoning.split('.')[0]
            return first_sentence[:100]
        
        return "Recent news event"


def create_news_catalyst_strategy() -> NewsCatalystStrategy:
    """Factory pour créer une stratégie news catalyst"""
    return NewsCatalystStrategy()
