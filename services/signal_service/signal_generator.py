"""
Signal Generator - Génération des signaux de trading
=====================================================
Orchestre l'analyse AI Brain et génère des signaux tradables.
"""

import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging
import uuid

from services.ai_brain.orchestrator import AIBrainOrchestrator, PipelineResult
from services.state_manager import StateManager
from config.config import get_trading_config
from config.models import Market, Prediction, Signal, OrderSide

logger = logging.getLogger(__name__)


@dataclass
class SignalGeneratorResult:
    """Résultat de la génération de signaux"""
    signals: List[Signal]
    predictions: List[Prediction]
    markets_analyzed: int
    signals_generated: int
    execution_time_ms: float


class SignalGenerator:
    """
    Générateur de signaux de trading.
    
    Workflow:
    1. Reçoit des marchés du scanner
    2. Analyse chaque marché via AI Brain
    3. Calcule EV et sizing optimal
    4. Génère des signaux tradables
    """
    
    def __init__(
        self,
        ai_brain: Optional[AIBrainOrchestrator] = None,
        state_manager: Optional[StateManager] = None,
    ):
        self.ai_brain = ai_brain or AIBrainOrchestrator()
        self.state = state_manager
        self.trading_config = get_trading_config()
        
        self.logger = logging.getLogger("signal_generator")
    
    async def generate_signals(
        self,
        markets: List[Market],
        max_concurrent: int = 3,
    ) -> SignalGeneratorResult:
        """
        Génère des signaux pour une liste de marchés.
        
        Args:
            markets: Marchés à analyser
            max_concurrent: Analyses parallèles max
        
        Returns:
            SignalGeneratorResult avec les signaux générés
        """
        start_time = datetime.now()
        
        self.logger.info(f"Generating signals for {len(markets)} markets")
        
        # Analyser les marchés via AI Brain
        pipeline_results = await self.ai_brain.analyze_multiple(
            markets,
            max_concurrent=max_concurrent
        )
        
        signals = []
        predictions = []
        
        for result in pipeline_results:
            if not result.success or not result.prediction:
                continue
            
            prediction = result.prediction
            predictions.append(prediction)
            
            # Vérifier si la prédiction justifie un signal
            signal = self._prediction_to_signal(prediction)
            if signal:
                signals.append(signal)
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        self.logger.info(
            f"Signal generation complete: {len(predictions)} predictions, "
            f"{len(signals)} signals"
        )
        
        return SignalGeneratorResult(
            signals=signals,
            predictions=predictions,
            markets_analyzed=len(markets),
            signals_generated=len(signals),
            execution_time_ms=execution_time,
        )
    
    def _prediction_to_signal(
        self,
        prediction: Prediction,
    ) -> Optional[Signal]:
        """
        Convertit une prédiction en signal tradable.
        
        Vérifie:
        - La prédiction est actionable
        - L'edge est suffisant
        - L'EV est positif
        """
        # Vérifier si actionable
        if not prediction.is_actionable:
            self.logger.debug(f"Prediction {prediction.id} not actionable")
            return None
        
        # Vérifier la confidence minimum
        if prediction.confidence_score < self.trading_config.MIN_CONFIDENCE_THRESHOLD:
            self.logger.debug(
                f"Prediction {prediction.id} below confidence threshold: "
                f"{prediction.confidence_score:.2f}"
            )
            return None
        
        # Déterminer le côté du trade
        edge_yes = prediction.probability_yes - prediction.market_yes_price
        edge_no = prediction.probability_no - (1 - prediction.market_yes_price)
        
        if abs(edge_yes) > abs(edge_no):
            is_yes = True
            edge = edge_yes
            entry_price = prediction.market_yes_price
        else:
            is_yes = False
            edge = edge_no
            entry_price = 1 - prediction.market_yes_price
        
        # Vérifier l'edge minimum (5%)
        if abs(edge) < 0.05:
            return None
        
        # Calculer la taille recommandée (Kelly)
        recommended_size = self._calculate_kelly_size(
            probability=prediction.probability_yes if is_yes else prediction.probability_no,
            price=entry_price,
            confidence=prediction.confidence_score,
        )
        
        # Vérifier EV
        if prediction.expected_value <= 0:
            return None
        
        # Calculer les exits
        target_exit = min(entry_price + 0.15, 0.95)  # +15% profit target
        stop_loss = max(entry_price - 0.10, 0.05)     # -10% stop loss
        
        signal = Signal(
            id=f"sig_{uuid.uuid4().hex[:8]}",
            prediction_id=prediction.id,
            market_id=prediction.market_id,
            action=OrderSide.BUY,
            is_yes=is_yes,
            recommended_size_usdc=recommended_size,
            max_size_usdc=self.trading_config.MAX_POSITION_SIZE_USDC,
            entry_price=entry_price,
            target_exit_price=target_exit,
            stop_loss_price=stop_loss,
            expected_value=prediction.expected_value,
            risk_reward_ratio=abs(target_exit - entry_price) / abs(entry_price - stop_loss),
            confidence_score=prediction.confidence_score,
            expires_at=datetime.now() + timedelta(hours=1),
            strategy="ai_brain",
            notes=f"Edge: {edge:.2%}, Factors: {', '.join(prediction.key_factors[:2])}",
        )
        
        return signal
    
    def _calculate_kelly_size(
        self,
        probability: float,
        price: float,
        confidence: float,
        kelly_fraction: float = 0.25,  # Demi-Kelly pour réduire le risque
    ) -> float:
        """
        Calcule la taille optimale avec Kelly Criterion modifié.
        
        Kelly = (p * b - q) / b
        où p = probabilité de gain, b = odds, q = 1-p
        """
        if price <= 0 or price >= 1:
            return self.trading_config.MIN_POSITION_SIZE_USDC
        
        # Odds (implied by price)
        odds = (1 - price) / price
        
        # Kelly classique
        kelly = (probability * odds - (1 - probability)) / odds
        
        # Ajuster par la confidence
        adjusted_kelly = kelly * confidence
        
        # Appliquer la fraction (quarter/half Kelly)
        final_kelly = max(0, adjusted_kelly * kelly_fraction)
        
        # Calculer la taille en USDC
        max_exposure = self.trading_config.MAX_POSITION_SIZE_USDC
        size = final_kelly * max_exposure
        
        # Borner entre min et max
        size = max(size, self.trading_config.MIN_POSITION_SIZE_USDC)
        size = min(size, max_exposure)
        
        return round(size, 2)
    
    async def analyze_single_market(
        self,
        market: Market,
    ) -> Optional[Signal]:
        """
        Analyse un seul marché et retourne un signal si disponible.
        """
        result = await self.generate_signals([market])
        
        if result.signals:
            return result.signals[0]
        
        return None
