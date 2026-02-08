"""
Analysis Agent - Estimation probabiliste
=========================================
Analyse la recherche et estime les probabilités pour chaque issue.
"""

from typing import Dict, Any
from datetime import datetime
import logging

from .base_agent import (
    BaseAgent, AgentType, AgentContext, AgentResult
)
from config.prompts import ANALYSIS_SYSTEM_PROMPT, ANALYSIS_TASK_PROMPT

logger = logging.getLogger(__name__)


class AnalysisAgent(BaseAgent):
    """
    Agent d'analyse probabiliste.
    
    Responsabilités:
    - Analyser le résumé de recherche
    - Estimer P(YES) et P(NO) avec raisonnement
    - Évaluer la confidence de l'estimation
    - Identifier les facteurs clés et risques
    - Comparer avec le prix du marché (edge)
    """
    
    def __init__(self, **kwargs):
        super().__init__(agent_type=AgentType.ANALYSIS, **kwargs)
    
    def get_system_prompt(self) -> str:
        return ANALYSIS_SYSTEM_PROMPT
    
    def format_user_prompt(self, context: AgentContext) -> str:
        return ANALYSIS_TASK_PROMPT.format(
            market_question=context.market_question,
            resolution_date=context.resolution_date.strftime("%Y-%m-%d %H:%M"),
            yes_price=int(context.current_yes_price * 100),
            no_price=int(context.current_no_price * 100),
            research_summary=context.research_summary,
        )
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Effectue l'analyse probabiliste.
        
        1. Vérifie que la recherche est disponible
        2. Analyse via LLM (JSON mode)
        3. Calcule l'edge par rapport au marché
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Starting analysis for market: {context.market_id}")
            
            # Vérifier qu'on a la recherche
            if not context.research_summary:
                return self.error("No research summary available for analysis")
            
            # Appel LLM en mode JSON
            analysis = await self.call_llm(context, json_mode=True)
            
            if "error" in analysis:
                return self.error(f"LLM analysis failed: {analysis.get('raw', '')}")
            
            # Valider et enrichir l'analyse
            analysis = self._validate_and_enrich(analysis, context)
            
            # Mettre à jour le contexte
            context.analysis_result = analysis
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self.logger.info(
                f"Analysis complete: P(YES)={analysis.get('probability_yes', 0):.2%}, "
                f"confidence={analysis.get('confidence', 'N/A')}"
            )
            
            return self.success(
                output=analysis,
                execution_time_ms=execution_time,
            )
            
        except Exception as e:
            self.logger.error(f"Analysis failed: {e}")
            return self.error(str(e))
    
    def _validate_and_enrich(
        self,
        analysis: Dict[str, Any],
        context: AgentContext
    ) -> Dict[str, Any]:
        """
        Valide et enrichit l'analyse avec des calculs supplémentaires.
        """
        # Valeurs par défaut
        prob_yes = analysis.get("probability_yes", 0.5)
        prob_no = analysis.get("probability_no", 0.5)
        
        # S'assurer que les probabilités sont valides
        try:
            prob_yes = float(prob_yes)
            prob_no = float(prob_no)
        except (ValueError, TypeError):
            prob_yes = 0.5
            prob_no = 0.5
        
        # Normaliser si nécessaire
        total = prob_yes + prob_no
        if total > 0 and abs(total - 1.0) > 0.01:
            prob_yes = prob_yes / total
            prob_no = prob_no / total
        
        analysis["probability_yes"] = prob_yes
        analysis["probability_no"] = prob_no
        
        # Calculer l'edge par rapport au marché
        market_yes = context.current_yes_price
        market_no = context.current_no_price
        
        edge_yes = prob_yes - market_yes
        edge_no = prob_no - market_no
        
        analysis["market_yes_price"] = market_yes
        analysis["market_no_price"] = market_no
        analysis["edge_yes"] = edge_yes
        analysis["edge_no"] = edge_no
        
        # Edge principal (le plus intéressant)
        if abs(edge_yes) > abs(edge_no):
            analysis["best_edge"] = edge_yes
            analysis["recommended_side"] = "YES"
        else:
            analysis["best_edge"] = edge_no
            analysis["recommended_side"] = "NO"
        
        # Calcul Expected Value simplifié
        # EV = (prob_win * profit) - (prob_lose * loss)
        # Pour un pari YES à prix market_yes:
        # Si on gagne: profit = 1 - market_yes
        # Si on perd: loss = market_yes
        ev_yes = (prob_yes * (1 - market_yes)) - ((1 - prob_yes) * market_yes)
        ev_no = (prob_no * (1 - market_no)) - ((1 - prob_no) * market_no)
        
        analysis["expected_value_yes"] = ev_yes
        analysis["expected_value_no"] = ev_no
        
        # Confidence score numérique (0-1)
        confidence_map = {"LOW": 0.3, "MEDIUM": 0.6, "HIGH": 0.85}
        conf_str = str(analysis.get("confidence", "MEDIUM")).upper()
        analysis["confidence_score"] = analysis.get("confidence_score", confidence_map.get(conf_str, 0.5))
        
        return analysis
