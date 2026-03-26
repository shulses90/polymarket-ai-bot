"""
Data Agent - Collecte de données multi-sources
===============================================
Premier agent du pipeline. Collecte les données pertinentes
pour un marché depuis plusieurs sources.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from .base_agent import (
    BaseAgent, AgentType, AgentContext, AgentResult, AgentStatus
)
from config.prompts import DATA_QUERY_PROMPT

logger = logging.getLogger(__name__)


class DataAgent(BaseAgent):
    """
    Agent de collecte de données.
    
    Responsabilités:
    - Générer les requêtes de recherche optimales pour le marché
    - Collecter des données depuis plusieurs sources:
      - News APIs
      - Social media (Twitter, Reddit)
      - Données spécifiques par catégorie (crypto, sports, politics)
    - Structurer les données collectées
    """
    
    def __init__(self, **kwargs):
        super().__init__(agent_type=AgentType.DATA, **kwargs)
        
        # Sources de données (à implémenter)
        self.sources: Dict[str, Any] = {}
    
    def get_system_prompt(self) -> str:
        return """Tu es un agent de collecte de données pour les marchés prédictifs.
Ton rôle est de générer les meilleures requêtes de recherche pour collecter
des informations pertinentes sur un marché donné.

Sois précis et génère des requêtes variées couvrant:
- Les sources officielles
- Les analyses d'experts
- Les données historiques ou statistiques pertinentes
- Les événements récents liés au sujet
"""
    
    def format_user_prompt(self, context: AgentContext) -> str:
        return DATA_QUERY_PROMPT.format(
            market_question=context.market_question,
            category=context.market_category,
        )
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Collecte les données pour le marché.
        
        1. Génère les requêtes de recherche via LLM
        2. Exécute les requêtes sur les sources disponibles
        3. Agrège et structure les données
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Starting data collection for market: {context.market_id}")
            
            # Étape 1: Générer les requêtes optimales via LLM
            query_result = await self.call_llm(context, json_mode=True)
            
            if "error" in query_result:
                return self.error(f"LLM query generation failed: {query_result.get('raw', '')}")
            
            search_queries = query_result.get("search_queries", [])
            news_keywords = query_result.get("news_keywords", [])
            social_keywords = query_result.get("social_keywords", [])
            
            self.logger.info(f"Generated {len(search_queries)} search queries")
            
            # Étape 2: Collecter les données (simulé pour l'instant)
            # TODO: Implémenter les vrais appels aux APIs
            collected_data = await self._collect_from_sources(
                context=context,
                search_queries=search_queries,
                news_keywords=news_keywords,
                social_keywords=social_keywords,
            )
            
            # Étape 3: Mettre à jour le contexte
            context.collected_data = collected_data
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return self.success(
                output=collected_data,
                execution_time_ms=execution_time,
            )
            
        except Exception as e:
            self.logger.error(f"Data collection failed: {e}")
            return self.error(str(e))
    
    async def _collect_from_sources(
        self,
        context: AgentContext,
        search_queries: List[str],
        news_keywords: List[str],
        social_keywords: List[str],
    ) -> Dict[str, Any]:
        """
        Collecte les données depuis toutes les sources configurées en parallèle.
        
        ⚡ BOLT OPTIMIZATION: Use asyncio.gather to fetch data from multiple sources
        concurrently, reducing total collection time from O(N) to O(1) relative to
        the number of sources.
        """
        collected = {
            "search_queries_used": search_queries,
            "news_keywords_used": news_keywords,
            "social_keywords_used": social_keywords,
            "sources": {},
            "collected_at": datetime.now().isoformat(),
        }
        
        # Préparer les tâches de collecte
        tasks = []
        task_names = []
        
        # 1. Collecte par catégorie
        category = context.market_category.lower()
        if category == "politics":
            tasks.append(self._fetch_polling_data(context))
            task_names.append("polling")
        elif category == "crypto":
            tasks.append(self._fetch_crypto_data(context))
            task_names.append("onchain")
        elif category == "sports":
            tasks.append(self._fetch_sports_data(context))
            task_names.append("sports")
        
        # 2. News génériques (toujours collectées)
        tasks.append(self._fetch_news_data(news_keywords, context.market_question))
        task_names.append("news")
        
        # 3. Social (toujours collecté)
        tasks.append(self._fetch_social_data(social_keywords, context.market_question))
        task_names.append("social")

        # Exécuter toutes les tâches en parallèle
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Aggréger les résultats
        for name, result in zip(task_names, results):
            if isinstance(result, Exception):
                self.logger.error(f"Error fetching data from {name}: {result}")
                collected["sources"][name] = {"error": str(result)}
            else:
                collected["sources"][name] = result
        
        return collected
    
    # ==========================================
    # SOURCE FETCHERS (À implémenter)
    # ==========================================
    
    async def _fetch_polling_data(self, context: AgentContext) -> Dict[str, Any]:
        """Fetch polling data for political markets"""
        # TODO: Implémenter FiveThirtyEight, RealClearPolitics, etc.
        return {
            "status": "simulated",
            "data": f"Polling data for: {context.market_question}",
            "note": "Implement real API calls to polling aggregators"
        }
    
    async def _fetch_crypto_data(self, context: AgentContext) -> Dict[str, Any]:
        """Fetch on-chain and market data for crypto markets"""
        # TODO: Implémenter Etherscan, DeFi Llama, etc.
        return {
            "status": "simulated",
            "data": f"Crypto data for: {context.market_question}",
            "note": "Implement real API calls to blockchain explorers"
        }
    
    async def _fetch_sports_data(self, context: AgentContext) -> Dict[str, Any]:
        """Fetch sports data for sports markets"""
        # TODO: Implémenter ESPN, SportsRadar, etc.
        return {
            "status": "simulated",
            "data": f"Sports data for: {context.market_question}",
            "note": "Implement real API calls to sports APIs"
        }
    
    async def _fetch_news_data(
        self,
        keywords: List[str],
        market_question: str
    ) -> Dict[str, Any]:
        """Fetch news articles related to the market"""
        # TODO: Implémenter NewsAPI, GDELT, etc.
        return {
            "status": "simulated",
            "keywords": keywords,
            "articles": [],
            "note": "Implement real API calls to news APIs"
        }
    
    async def _fetch_social_data(
        self,
        keywords: List[str],
        market_question: str
    ) -> Dict[str, Any]:
        """Fetch social media data related to the market"""
        # TODO: Implémenter Twitter/X API, Reddit API
        return {
            "status": "simulated",
            "keywords": keywords,
            "posts": [],
            "sentiment": None,
            "note": "Implement real API calls to social media APIs"
        }
