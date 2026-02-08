"""
Research Agent - Deep Research avec LLM
========================================
Analyse les données collectées et produit une synthèse de recherche.
"""

from typing import Dict, Any
from datetime import datetime
import logging

from .base_agent import (
    BaseAgent, AgentType, AgentContext, AgentResult
)
from config.prompts import RESEARCH_SYSTEM_PROMPT, RESEARCH_TASK_PROMPT

logger = logging.getLogger(__name__)


class ResearchAgent(BaseAgent):
    """
    Agent de recherche approfondie.
    
    Responsabilités:
    - Analyser les données collectées par le DataAgent
    - Synthétiser les informations clés
    - Identifier les faits vs opinions
    - Détecter les biais potentiels
    - Produire un résumé structuré pour l'AnalysisAgent
    """
    
    def __init__(self, **kwargs):
        super().__init__(agent_type=AgentType.RESEARCH, **kwargs)
    
    def get_system_prompt(self) -> str:
        return RESEARCH_SYSTEM_PROMPT
    
    def format_user_prompt(self, context: AgentContext) -> str:
        # Formater les données collectées en texte lisible
        collected_data_text = self._format_collected_data(context.collected_data)
        
        return RESEARCH_TASK_PROMPT.format(
            market_question=context.market_question,
            resolution_date=context.resolution_date.strftime("%Y-%m-%d %H:%M"),
            category=context.market_category,
            collected_data=collected_data_text,
        )
    
    def _format_collected_data(self, data: Dict[str, Any]) -> str:
        """Formate les données collectées en texte pour le LLM"""
        if not data:
            return "Aucune donnée collectée."
        
        sections = []
        
        # Requêtes utilisées
        queries = data.get("search_queries_used", [])
        if queries:
            sections.append(f"**Requêtes utilisées:** {', '.join(queries)}")
        
        # Sources
        sources = data.get("sources", {})
        for source_name, source_data in sources.items():
            if isinstance(source_data, dict):
                status = source_data.get("status", "unknown")
                content = source_data.get("data", str(source_data))
                sections.append(f"\n**Source [{source_name}] (status: {status}):**\n{content}")
            else:
                sections.append(f"\n**Source [{source_name}]:**\n{source_data}")
        
        return "\n".join(sections) if sections else "Données limitées disponibles."
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Effectue la recherche approfondie.
        
        1. Vérifie que des données ont été collectées
        2. Analyse via LLM
        3. Structure le résumé de recherche
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Starting research for market: {context.market_id}")
            
            # Vérifier qu'on a des données
            if not context.collected_data:
                return self.error("No collected data available for research")
            
            # Appel LLM pour analyser les données
            result = await self.call_llm(context, json_mode=False)
            
            research_text = result.get("text", "")
            
            if not research_text:
                return self.error("LLM returned empty research")
            
            # Mettre à jour le contexte
            context.research_summary = research_text
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self.logger.info(f"Research complete: {len(research_text)} chars")
            
            return self.success(
                output={
                    "summary": research_text,
                    "char_count": len(research_text),
                },
                execution_time_ms=execution_time,
            )
            
        except Exception as e:
            self.logger.error(f"Research failed: {e}")
            return self.error(str(e))
