"""
OpenRouter Client - Gateway LLM unifié
======================================
Client asynchrone pour OpenRouter, permettant d'accéder à tous
les modèles LLM (OpenAI, Anthropic, Google, etc.) via une seule API.
"""

import httpx
import json
from typing import Optional, List, Dict, Any
import logging

from config.config import get_llm_config, LLMConfig

logger = logging.getLogger(__name__)


class OpenRouterClient:
    """
    Client unifié pour tous les LLMs via OpenRouter.
    
    Avantages:
    - Un seul API key pour tous les providers
    - Switch de modèle sans changer le code
    - Nouveaux modèles disponibles immédiatement
    - Fallback automatique si un modèle est down
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_llm_config()
        self.client = httpx.AsyncClient(
            base_url=self.config.OPENROUTER_BASE_URL,
            timeout=120.0,  # LLMs peuvent être lents
            headers={
                "Authorization": f"Bearer {self.config.OPENROUTER_API_KEY}",
                "HTTP-Referer": "https://polymarket-bot.local",
                "X-Title": "Polymarket AI Bot",
                "Content-Type": "application/json",
            }
        )
    
    async def close(self):
        """Ferme le client HTTP"""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    def get_model_for_agent(self, agent_type: str) -> str:
        """
        Retourne le modèle configuré pour un type d'agent.
        
        Args:
            agent_type: Type d'agent (research, analysis, validation, data)
        
        Returns:
            Identifiant du modèle OpenRouter
        """
        return self.config.AGENT_MODELS.get(
            agent_type, 
            self.config.FALLBACK_MODEL
        )
    
    async def complete(
        self,
        messages: List[Dict[str, str]],
        agent_type: str = "research",
        model_override: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> Dict[str, Any]:
        """
        Appel unifié au LLM - le modèle est choisi selon l'agent.
        
        Args:
            messages: Liste des messages [{"role": "system/user/assistant", "content": "..."}]
            agent_type: Type d'agent pour sélection automatique du modèle
            model_override: Force un modèle spécifique
            temperature: Override de température
            max_tokens: Override de max_tokens
            json_mode: Si True, force la réponse en JSON
        
        Returns:
            Réponse complète de l'API
        """
        model = model_override or self.get_model_for_agent(agent_type)
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature or self.config.DEFAULT_TEMPERATURE,
            "max_tokens": max_tokens or self.config.MAX_TOKENS,
        }
        
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        
        try:
            logger.debug(f"Calling {model} for {agent_type} agent")
            
            response = await self.client.post(
                "/chat/completions",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Log usage
            usage = result.get("usage", {})
            logger.info(
                f"LLM call completed: model={model}, "
                f"tokens={usage.get('total_tokens', 'N/A')}"
            )
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error calling LLM: {e.response.text}")
            
            # Retry avec fallback si le modèle principal échoue
            if model != self.config.FALLBACK_MODEL:
                logger.warning(f"Retrying with fallback model: {self.config.FALLBACK_MODEL}")
                payload["model"] = self.config.FALLBACK_MODEL
                response = await self.client.post("/chat/completions", json=payload)
                response.raise_for_status()
                return response.json()
            raise
            
        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            raise
    
    async def get_completion_text(
        self,
        messages: List[Dict[str, str]],
        agent_type: str = "research",
        **kwargs
    ) -> str:
        """
        Shortcut pour récupérer juste le texte de la réponse.
        
        Returns:
            Texte de la réponse du LLM
        """
        result = await self.complete(messages, agent_type, **kwargs)
        
        choices = result.get("choices", [])
        if not choices:
            return ""
        
        return choices[0].get("message", {}).get("content", "")
    
    async def get_json_response(
        self,
        messages: List[Dict[str, str]],
        agent_type: str = "analysis",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Appel LLM avec parsing JSON automatique de la réponse.
        
        Returns:
            Dictionnaire parsé depuis la réponse JSON
        """
        text = await self.get_completion_text(
            messages, 
            agent_type, 
            json_mode=True,
            **kwargs
        )
        
        try:
            # Nettoyer le texte si nécessaire
            text = text.strip()
            
            # Gérer les réponses avec markdown code blocks
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            
            return json.loads(text.strip())
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Raw response: {text}")
            return {"error": "JSON parse failed", "raw": text}
    
    # ==========================================
    # SHORTCUTS PAR AGENT
    # ==========================================
    
    async def research(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> str:
        """Appel spécifique pour le Research Agent"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self.get_completion_text(messages, "research", **kwargs)
    
    async def analyze(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Appel spécifique pour l'Analysis Agent - retourne JSON"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self.get_json_response(messages, "analysis", **kwargs)
    
    async def validate(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Appel spécifique pour le Validation Agent - retourne JSON"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self.get_json_response(messages, "validation", **kwargs)
    
    async def parse_data(
        self,
        user_prompt: str,
        **kwargs
    ) -> str:
        """Appel spécifique pour le Data Agent"""
        messages = [
            {"role": "user", "content": user_prompt},
        ]
        return await self.get_completion_text(messages, "data", **kwargs)


# ==========================================
# SINGLETON INSTANCE
# ==========================================

_client: Optional[OpenRouterClient] = None


def get_openrouter_client() -> OpenRouterClient:
    """Retourne l'instance singleton du client OpenRouter"""
    global _client
    if _client is None:
        _client = OpenRouterClient()
    return _client


async def close_openrouter_client():
    """Ferme proprement le client singleton"""
    global _client
    if _client is not None:
        await _client.close()
        _client = None
