"""
Arbitrage Strategy - Stratégie d'arbitrage
============================================
Exploite les inefficiences entre marchés liés.
"""

from typing import Optional, List, Dict
import logging

from .base_strategy import (
    BaseStrategy, StrategyConfig, StrategySignal, StrategyType
)
from config.models import Market, Prediction, OrderSide


class ArbitrageStrategy(BaseStrategy):
    """
    Stratégie Arbitrage.
    
    Principe:
    - Identifie les marchés avec des incohérences de prix
    - YES + NO devrait être proche de 1.00
    - Trade les écarts significatifs
    
    Types d'arbitrage:
    1. Intra-market: YES + NO != 1.00
    2. Cross-market: Marchés liés avec prix incohérents
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                name="arbitrage",
                strategy_type=StrategyType.ARBITRAGE,
                min_confidence=0.50,  # Pas besoin de confidence AI élevée
                min_edge=0.02,        # Edge faible mais sans risque
                min_expected_value=0.005,
                min_volume_24h=1000.0,  # Volume plus bas car on cherche des inefficiences
                max_position_pct=0.20,  # Plus gros sizing car risque faible
            )
        super().__init__(config)
        
        # Seuil minimum pour considérer un arbitrage
        self.min_spread_for_arb = 0.02  # 2%
    
    async def evaluate(
        self,
        market: Market,
        prediction: Optional[Prediction] = None,
    ) -> Optional[StrategySignal]:
        """
        Évalue un marché pour les opportunités d'arbitrage.
        """
        # Vérifier les filtres de base (simplifiés pour arbitrage)
        if not market.is_active:
            return None
        
        # Vérifier l'arbitrage intra-market
        arb_signal = self._check_intra_market_arb(market)
        
        if arb_signal:
            return arb_signal
        
        return None
    
    def _check_intra_market_arb(self, market: Market) -> Optional[StrategySignal]:
        """
        Vérifie les opportunités d'arbitrage au sein d'un même marché.
        
        Si YES + NO < 1.00, on peut acheter les deux et profiter.
        Si YES + NO > 1.00, le marché est "cher" - pas d'arbitrage direct.
        """
        total_price = market.yes_price + market.no_price
        
        # Arbitrage possible si total < 1.00 (rare mais possible)
        if total_price >= 1.00:
            # Pas d'arbitrage simple
            return None
        
        spread = 1.00 - total_price
        
        if spread < self.min_spread_for_arb:
            return None
        
        # Opportunité détectée!
        # Acheter YES et NO pour garantir 1.00 à la résolution
        
        # Profit garanti = spread
        guaranteed_profit = spread
        
        # Choisir le côté le moins cher (meilleur rendement)
        if market.yes_price < market.no_price:
            is_yes = True
            entry_price = market.yes_price
        else:
            is_yes = False
            entry_price = market.no_price
        
        self.logger.info(
            f"Arbitrage detected: {market.question[:40]}... "
            f"spread={spread:.2%}, guaranteed profit"
        )
        
        return StrategySignal(
            strategy_type=StrategyType.ARBITRAGE,
            market=market,
            prediction=None,
            action=OrderSide.BUY,
            is_yes=is_yes,
            confidence=0.99,  # Très confiant car c'est un arbitrage
            edge=spread,
            recommended_size_pct=self.config.max_position_pct,
            reasoning=f"Intra-market arbitrage: spread={spread:.2%}, "
                     f"guaranteed profit at resolution",
        )
    
    async def find_cross_market_opportunities(
        self,
        markets: List[Market],
    ) -> List[StrategySignal]:
        """
        Cherche des opportunités d'arbitrage entre marchés liés.
        
        Exemple: "Trump wins 2024" et "Biden wins 2024"
        devraient avoir des probabilités complémentaires.
        """
        signals = []
        
        # Grouper les marchés par thème (simplification)
        # TODO: Implémenter une vraie détection de marchés liés
        
        # Pour l'instant, on se concentre sur l'arbitrage intra-market
        for market in markets:
            signal = await self.evaluate(market)
            if signal:
                signals.append(signal)
        
        return signals


def create_arbitrage_strategy() -> ArbitrageStrategy:
    """Factory pour créer une stratégie arbitrage"""
    return ArbitrageStrategy()
