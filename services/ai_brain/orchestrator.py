"""
AI Brain Orchestrator - Pipeline de prédiction
===============================================
Orchestre les 4 agents dans un pipeline séquentiel.
"""

import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import logging
import uuid

from .agents.base_agent import AgentContext, AgentResult, AgentStatus
from .agents.data_agent import DataAgent
from .agents.research_agent import ResearchAgent
from .agents.analysis_agent import AnalysisAgent
from .agents.validation_agent import ValidationAgent

from config.models import Market, Prediction, PredictionConfidence

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Résultat du pipeline complet"""
    request_id: str
    market_id: str
    
    # Résultats de chaque étape
    data_result: Optional[AgentResult] = None
    research_result: Optional[AgentResult] = None
    analysis_result: Optional[AgentResult] = None
    validation_result: Optional[AgentResult] = None
    
    # Prédiction finale
    prediction: Optional[Prediction] = None
    
    # Métriques
    total_execution_time_ms: float = 0.0
    total_tokens_used: int = 0
    
    # Status
    success: bool = False
    error_message: str = ""
    failed_at_stage: str = ""
    
    # Timestamps
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class AIBrainOrchestrator:
    """
    Orchestrateur du pipeline AI.
    
    Pipeline:
    1. DataAgent → Collecte des données
    2. ResearchAgent → Synthèse et analyse
    3. AnalysisAgent → Estimation probabiliste
    4. ValidationAgent → Vérification finale
    
    Retourne une Prediction prête à être utilisée pour le trading.
    """
    
    def __init__(self):
        # Initialiser les agents
        self.data_agent = DataAgent()
        self.research_agent = ResearchAgent()
        self.analysis_agent = AnalysisAgent()
        self.validation_agent = ValidationAgent()
        
        self.logger = logging.getLogger("orchestrator")
    
    async def analyze_market(
        self,
        market: Market,
        timeout_seconds: int = 180,
    ) -> PipelineResult:
        """
        Exécute le pipeline complet pour un marché.
        
        Args:
            market: Le marché à analyser
            timeout_seconds: Timeout global pour le pipeline
        
        Returns:
            PipelineResult avec la prédiction ou les erreurs
        """
        request_id = str(uuid.uuid4())[:8]
        start_time = datetime.now()
        
        result = PipelineResult(
            request_id=request_id,
            market_id=market.id,
            started_at=start_time,
        )
        
        self.logger.info(f"[{request_id}] Starting analysis for: {market.question[:50]}...")
        
        try:
            # Créer le contexte partagé
            context = AgentContext(
                market_id=market.id,
                market_question=market.question,
                market_category=market.category.value,
                resolution_date=market.end_date,
                current_yes_price=market.yes_price,
                current_no_price=market.no_price,
                request_id=request_id,
            )
            
            # Exécuter avec timeout global
            await asyncio.wait_for(
                self._run_pipeline(context, result),
                timeout=timeout_seconds
            )
            
            # Générer la prédiction finale si succès
            if result.validation_result and result.validation_result.is_success:
                result.prediction = self._build_prediction(context, market, request_id)
                result.success = True
            
        except asyncio.TimeoutError:
            result.error_message = f"Pipeline timeout after {timeout_seconds}s"
            result.failed_at_stage = "timeout"
            self.logger.error(f"[{request_id}] {result.error_message}")
            
        except Exception as e:
            result.error_message = str(e)
            self.logger.error(f"[{request_id}] Pipeline failed: {e}")
        
        # Finaliser
        result.completed_at = datetime.now()
        result.total_execution_time_ms = (
            result.completed_at - start_time
        ).total_seconds() * 1000
        
        self.logger.info(
            f"[{request_id}] Pipeline complete: success={result.success}, "
            f"time={result.total_execution_time_ms:.0f}ms"
        )
        
        return result
    
    async def _run_pipeline(
        self,
        context: AgentContext,
        result: PipelineResult
    ) -> None:
        """
        Exécute les 4 étapes du pipeline séquentiellement.
        """
        # Étape 1: Data Collection
        self.logger.info(f"[{context.request_id}] Stage 1/4: Data Collection")
        result.data_result = await self.data_agent.execute(context)
        
        if not result.data_result.is_success:
            result.failed_at_stage = "data"
            result.error_message = result.data_result.error_message
            return
        
        # Étape 2: Research
        self.logger.info(f"[{context.request_id}] Stage 2/4: Research")
        result.research_result = await self.research_agent.execute(context)
        
        if not result.research_result.is_success:
            result.failed_at_stage = "research"
            result.error_message = result.research_result.error_message
            return
        
        # Étape 3: Analysis
        self.logger.info(f"[{context.request_id}] Stage 3/4: Analysis")
        result.analysis_result = await self.analysis_agent.execute(context)
        
        if not result.analysis_result.is_success:
            result.failed_at_stage = "analysis"
            result.error_message = result.analysis_result.error_message
            return
        
        # Étape 4: Validation
        self.logger.info(f"[{context.request_id}] Stage 4/4: Validation")
        result.validation_result = await self.validation_agent.execute(context)
        
        if not result.validation_result.is_success:
            result.failed_at_stage = "validation"
            result.error_message = result.validation_result.error_message
            return
        
        # Vérifier si la validation recommande de procéder
        validation_output = result.validation_result.output or {}
        if not validation_output.get("should_proceed", True):
            result.failed_at_stage = "validation_rejected"
            result.error_message = f"Validation rejected: {validation_output.get('issues_found', [])}"
    
    def _build_prediction(
        self,
        context: AgentContext,
        market: Market,
        request_id: str
    ) -> Prediction:
        """
        Construit l'objet Prediction final à partir du contexte.
        """
        analysis = context.analysis_result
        validation = context.validation_result
        
        # Récupérer les probabilités
        prob_yes = analysis.get("probability_yes", 0.5)
        prob_no = analysis.get("probability_no", 0.5)
        
        # Confidence ajustée par validation
        adjusted_confidence = validation.get("adjusted_confidence", 0.5)
        
        # Déterminer le niveau de confidence
        if adjusted_confidence >= 0.75:
            confidence_level = PredictionConfidence.HIGH
        elif adjusted_confidence >= 0.5:
            confidence_level = PredictionConfidence.MEDIUM
        else:
            confidence_level = PredictionConfidence.LOW
        
        # Key factors et risks
        key_factors = analysis.get("key_factors", [])
        risks = analysis.get("risks", [])
        reasoning = analysis.get("reasoning", "")
        
        # Edge et EV
        edge = analysis.get("best_edge", 0)
        ev_yes = analysis.get("expected_value_yes", 0)
        ev_no = analysis.get("expected_value_no", 0)
        expected_value = max(ev_yes, ev_no)
        
        # Sources utilisées
        sources = list(context.collected_data.get("sources", {}).keys())
        
        return Prediction(
            id=f"pred_{request_id}",
            market_id=market.id,
            market_question=market.question,
            probability_yes=prob_yes,
            probability_no=prob_no,
            confidence=confidence_level,
            confidence_score=adjusted_confidence,
            key_factors=key_factors if isinstance(key_factors, list) else [],
            risks=risks if isinstance(risks, list) else [],
            reasoning=reasoning,
            sources_used=sources,
            market_yes_price=market.yes_price,
            edge=edge,
            expected_value=expected_value,
            expires_at=datetime.now() + timedelta(hours=4),
            model_used="multi-agent-pipeline",
        )
    
    async def analyze_multiple(
        self,
        markets: List[Market],
        max_concurrent: int = 3,
    ) -> List[PipelineResult]:
        """
        Analyse plusieurs marchés en parallèle.
        
        Args:
            markets: Liste des marchés à analyser
            max_concurrent: Nombre max d'analyses parallèles
        
        Returns:
            Liste des résultats
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def analyze_with_semaphore(market: Market) -> PipelineResult:
            async with semaphore:
                return await self.analyze_market(market)
        
        tasks = [analyze_with_semaphore(m) for m in markets]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Convertir les exceptions en PipelineResult d'erreur
        final_results = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                final_results.append(PipelineResult(
                    request_id=f"error_{i}",
                    market_id=markets[i].id,
                    success=False,
                    error_message=str(r),
                ))
            else:
                final_results.append(r)
        
        return final_results
