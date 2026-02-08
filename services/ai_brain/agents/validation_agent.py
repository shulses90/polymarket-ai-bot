"""
Validation Agent - Vérification des analyses
=============================================
Dernier agent du pipeline. Vérifie et valide les analyses.
"""

from typing import Dict, Any
from datetime import datetime
import logging

from .base_agent import (
    BaseAgent, AgentType, AgentContext, AgentResult
)
from config.prompts import VALIDATION_SYSTEM_PROMPT, VALIDATION_TASK_PROMPT

logger = logging.getLogger(__name__)


class ValidationAgent(BaseAgent):
    """
    Agent de validation.
    
    Responsabilités:
    - Vérifier la cohérence de l'analyse
    - Détecter les erreurs ou hallucinations
    - Identifier les raisonnements fallacieux
    - Ajuster la confiance si nécessaire
    - Approuver, ajuster ou rejeter l'analyse
    """
    
    def __init__(self, **kwargs):
        super().__init__(agent_type=AgentType.VALIDATION, **kwargs)
    
    def get_system_prompt(self) -> str:
        return VALIDATION_SYSTEM_PROMPT
    
    def format_user_prompt(self, context: AgentContext) -> str:
        # Résumer les sources utilisées
        sources_used = []
        if context.collected_data:
            sources = context.collected_data.get("sources", {})
            sources_used = list(sources.keys())
        
        return VALIDATION_TASK_PROMPT.format(
            market_question=context.market_question,
            analysis_json=str(context.analysis_result),
            sources=", ".join(sources_used) if sources_used else "Non spécifiées",
        )
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Valide l'analyse.
        
        1. Vérifie que l'analyse est disponible
        2. Validation via LLM
        3. Ajuste les scores si nécessaire
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Starting validation for market: {context.market_id}")
            
            # Vérifier qu'on a l'analyse
            if not context.analysis_result:
                return self.error("No analysis result available for validation")
            
            # Appel LLM en mode JSON
            validation = await self.call_llm(context, json_mode=True)
            
            if "error" in validation:
                return self.error(f"LLM validation failed: {validation.get('raw', '')}")
            
            # Appliquer les ajustements
            validation = self._apply_adjustments(validation, context)
            
            # Mettre à jour le contexte
            context.validation_result = validation
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self.logger.info(
                f"Validation complete: is_valid={validation.get('is_valid')}, "
                f"recommendation={validation.get('recommendation')}"
            )
            
            return self.success(
                output=validation,
                execution_time_ms=execution_time,
            )
            
        except Exception as e:
            self.logger.error(f"Validation failed: {e}")
            return self.error(str(e))
    
    def _apply_adjustments(
        self,
        validation: Dict[str, Any],
        context: AgentContext
    ) -> Dict[str, Any]:
        """
        Applique les ajustements de validation à l'analyse.
        """
        # Récupérer le facteur d'ajustement de confiance
        adjustment = validation.get("confidence_adjustment", 1.0)
        try:
            adjustment = float(adjustment)
            adjustment = max(0.0, min(1.0, adjustment))  # Clamp entre 0 et 1
        except (ValueError, TypeError):
            adjustment = 1.0
        
        validation["confidence_adjustment"] = adjustment
        
        # Calculer la confiance ajustée
        original_confidence = context.analysis_result.get("confidence_score", 0.5)
        adjusted_confidence = original_confidence * adjustment
        
        validation["original_confidence"] = original_confidence
        validation["adjusted_confidence"] = adjusted_confidence
        
        # Déterminer si on doit procéder
        recommendation = str(validation.get("recommendation", "APPROVE")).upper()
        is_valid = validation.get("is_valid", True)
        
        # Override la validité basée sur la recommandation
        if recommendation == "REJECT":
            is_valid = False
        
        validation["is_valid"] = is_valid
        validation["recommendation"] = recommendation
        validation["should_proceed"] = is_valid and recommendation != "REJECT"
        
        return validation
