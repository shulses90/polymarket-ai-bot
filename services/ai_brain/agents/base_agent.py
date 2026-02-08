"""
Base Agent - Classe abstraite pour tous les agents AI
======================================================
Pattern commun pour Data, Research, Analysis, et Validation agents.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

from services.ai_brain.llm.openrouter_client import get_openrouter_client, OpenRouterClient

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Types d'agents disponibles"""
    DATA = "data"
    RESEARCH = "research"
    ANALYSIS = "analysis"
    VALIDATION = "validation"


class AgentStatus(str, Enum):
    """Status d'exécution d'un agent"""
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"


@dataclass
class AgentContext:
    """
    Contexte partagé entre les agents pour une requête.
    Permet le passage d'informations dans le pipeline.
    """
    market_id: str
    market_question: str
    market_category: str
    resolution_date: datetime
    current_yes_price: float
    current_no_price: float
    
    # Données accumulées par les agents
    collected_data: Dict[str, Any] = field(default_factory=dict)
    research_summary: str = ""
    analysis_result: Dict[str, Any] = field(default_factory=dict)
    validation_result: Dict[str, Any] = field(default_factory=dict)
    
    # Métadonnées
    created_at: datetime = field(default_factory=datetime.now)
    request_id: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convertit le contexte en dictionnaire"""
        return {
            "market_id": self.market_id,
            "market_question": self.market_question,
            "market_category": self.market_category,
            "resolution_date": self.resolution_date.isoformat(),
            "current_yes_price": self.current_yes_price,
            "current_no_price": self.current_no_price,
            "collected_data": self.collected_data,
            "research_summary": self.research_summary,
            "analysis_result": self.analysis_result,
            "validation_result": self.validation_result,
        }


@dataclass
class AgentResult:
    """
    Résultat standardisé d'un agent.
    """
    agent_type: AgentType
    status: AgentStatus
    
    # Données de sortie
    output: Any = None
    
    # Métriques
    execution_time_ms: float = 0.0
    tokens_used: int = 0
    model_used: str = ""
    
    # Erreur si échec
    error_message: str = ""
    
    # Timestamp
    completed_at: datetime = field(default_factory=datetime.now)
    
    @property
    def is_success(self) -> bool:
        return self.status == AgentStatus.SUCCESS


class BaseAgent(ABC):
    """
    Classe de base pour tous les agents AI.
    
    Chaque agent:
    - Reçoit un AgentContext
    - Fait son travail (appel LLM, fetch data, etc.)
    - Met à jour le contexte
    - Retourne un AgentResult
    """
    
    def __init__(
        self,
        agent_type: AgentType,
        llm_client: Optional[OpenRouterClient] = None
    ):
        self.agent_type = agent_type
        self.llm_client = llm_client or get_openrouter_client()
        self.status = AgentStatus.IDLE
        self.logger = logging.getLogger(f"agent.{agent_type.value}")
    
    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Méthode principale d'exécution de l'agent.
        
        Args:
            context: Contexte partagé avec les données du marché
        
        Returns:
            AgentResult avec le status et les données de sortie
        """
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Retourne le system prompt pour cet agent"""
        pass
    
    @abstractmethod
    def format_user_prompt(self, context: AgentContext) -> str:
        """Formate le user prompt avec les données du contexte"""
        pass
    
    async def call_llm(
        self,
        context: AgentContext,
        json_mode: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Appel standardisé au LLM.
        
        Args:
            context: Contexte du marché
            json_mode: Si True, parse la réponse en JSON
            **kwargs: Arguments additionnels pour le LLM
        
        Returns:
            Réponse du LLM (texte ou JSON parsé)
        """
        messages = [
            {"role": "system", "content": self.get_system_prompt()},
            {"role": "user", "content": self.format_user_prompt(context)},
        ]
        
        if json_mode:
            return await self.llm_client.get_json_response(
                messages,
                agent_type=self.agent_type.value,
                **kwargs
            )
        else:
            text = await self.llm_client.get_completion_text(
                messages,
                agent_type=self.agent_type.value,
                **kwargs
            )
            return {"text": text}
    
    def _create_result(
        self,
        status: AgentStatus,
        output: Any = None,
        error: str = "",
        execution_time_ms: float = 0.0,
        tokens_used: int = 0,
        model_used: str = ""
    ) -> AgentResult:
        """Helper pour créer un AgentResult standardisé"""
        return AgentResult(
            agent_type=self.agent_type,
            status=status,
            output=output,
            execution_time_ms=execution_time_ms,
            tokens_used=tokens_used,
            model_used=model_used,
            error_message=error,
        )
    
    def success(self, output: Any, **kwargs) -> AgentResult:
        """Shortcut pour créer un résultat de succès"""
        return self._create_result(AgentStatus.SUCCESS, output=output, **kwargs)
    
    def error(self, message: str, **kwargs) -> AgentResult:
        """Shortcut pour créer un résultat d'erreur"""
        return self._create_result(AgentStatus.ERROR, error=message, **kwargs)
