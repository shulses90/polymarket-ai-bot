"""
Gamma API Client - Discovery des marchés Polymarket
====================================================
Client pour l'API Gamma qui permet de découvrir et filtrer les marchés.
"""

import httpx
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from config.config import get_polymarket_config
from config.models import Market, MarketCategory, OrderBook

logger = logging.getLogger(__name__)


class GammaAPIClient:
    """
    Client pour l'API Gamma de Polymarket (discovery).
    
    Permet de:
    - Lister tous les marchés actifs
    - Filtrer par catégorie, volume, date
    - Récupérer les détails d'un marché
    """
    
    def __init__(self, config=None):
        self.config = config or get_polymarket_config()
        self.base_url = self.config.GAMMA_API_URL
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
            headers={
                "Accept": "application/json",
                "User-Agent": "PolymarketBot/1.0"
            }
        )
    
    async def close(self):
        """Ferme le client HTTP"""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    # ==========================================
    # MARKETS
    # ==========================================
    
    async def get_markets(
        self,
        limit: int = 100,
        offset: int = 0,
        active: bool = True,
        closed: bool = False,
        order: str = "volume24hr",  # volume24hr, endDate, createdAt
        ascending: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Récupère la liste des marchés.
        
        Args:
            limit: Nombre de marchés à récupérer (max 100)
            offset: Offset pour pagination
            active: Inclure les marchés actifs
            closed: Inclure les marchés fermés
            order: Champ de tri
            ascending: Ordre croissant ou décroissant
        
        Returns:
            Liste des marchés bruts depuis l'API
        """
        params = {
            "limit": min(limit, 100),
            "offset": offset,
            "active": str(active).lower(),
            "closed": str(closed).lower(),
            "order": order,
            "ascending": str(ascending).lower(),
        }
        
        try:
            response = await self.client.get("/markets", params=params)
            response.raise_for_status()
            data = response.json()
            logger.info(f"Fetched {len(data)} markets from Gamma API")
            return data
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching markets: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching markets: {e}")
            raise
    
    async def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        """
        Récupère les détails d'un marché spécifique.
        
        Args:
            market_id: ID du marché (condition_id)
        
        Returns:
            Détails du marché ou None si non trouvé
        """
        try:
            response = await self.client.get(f"/markets/{market_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.warning(f"Market {market_id} not found")
                return None
            logger.error(f"HTTP error fetching market {market_id}: {e}")
            raise
    
    async def search_markets(
        self,
        query: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Recherche de marchés par texte.
        
        Args:
            query: Texte de recherche
            limit: Nombre max de résultats
        
        Returns:
            Liste des marchés correspondants
        """
        params = {
            "query": query,
            "limit": limit,
        }
        
        try:
            response = await self.client.get("/markets/search", params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error searching markets: {e}")
            raise
    
    # ==========================================
    # EVENTS
    # ==========================================
    
    async def get_events(
        self,
        limit: int = 100,
        offset: int = 0,
        active: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Récupère les événements (groupes de marchés liés).
        
        Returns:
            Liste des événements
        """
        params = {
            "limit": min(limit, 100),
            "offset": offset,
            "active": str(active).lower(),
        }
        
        try:
            response = await self.client.get("/events", params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching events: {e}")
            raise
    
    async def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Récupère un événement spécifique."""
        try:
            response = await self.client.get(f"/events/{event_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
    
    # ==========================================
    # HELPERS
    # ==========================================
    
    def parse_market(self, raw_market: Dict[str, Any]) -> Market:
        """
        Convertit les données brutes API en objet Market.
        
        Args:
            raw_market: Données JSON de l'API
        
        Returns:
            Objet Market typé
        """
        # Déterminer la catégorie
        category_str = raw_market.get("category", "").lower()
        try:
            category = MarketCategory(category_str)
        except ValueError:
            category = MarketCategory.OTHER
        
        # Parser les tokens
        tokens = raw_market.get("tokens", [])
        token_yes = next((t for t in tokens if t.get("outcome") == "Yes"), {})
        token_no = next((t for t in tokens if t.get("outcome") == "No"), {})
        
        # Parser end_date
        end_date_str = raw_market.get("endDate") or raw_market.get("end_date_iso")
        if end_date_str:
            try:
                end_date = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
            except:
                end_date = datetime.now()
        else:
            end_date = datetime.now()
        
        return Market(
            id=raw_market.get("id") or raw_market.get("condition_id", ""),
            question=raw_market.get("question", ""),
            description=raw_market.get("description", ""),
            category=category,
            end_date=end_date,
            token_yes_id=token_yes.get("token_id", ""),
            token_no_id=token_no.get("token_id", ""),
            yes_price=float(token_yes.get("price", 0.5)),
            no_price=float(token_no.get("price", 0.5)),
            volume_24h=float(raw_market.get("volume24hr", 0)),
            total_volume=float(raw_market.get("volume", 0)),
            liquidity=float(raw_market.get("liquidity", 0)),
            is_active=raw_market.get("active", True),
        )
    
    async def get_parsed_markets(
        self,
        limit: int = 100,
        category: Optional[MarketCategory] = None,
        min_volume_24h: float = 0,
        min_liquidity: float = 0,
    ) -> List[Market]:
        """
        Récupère les marchés avec parsing et filtrage.
        
        Args:
            limit: Nombre max de marchés
            category: Filtrer par catégorie
            min_volume_24h: Volume minimum sur 24h
            min_liquidity: Liquidité minimum
        
        Returns:
            Liste d'objets Market filtrés
        """
        raw_markets = await self.get_markets(limit=limit, active=True)
        
        markets = []
        for raw in raw_markets:
            try:
                market = self.parse_market(raw)
                
                # Filtres
                if category and market.category != category:
                    continue
                if market.volume_24h < min_volume_24h:
                    continue
                if market.liquidity < min_liquidity:
                    continue
                
                markets.append(market)
            except Exception as e:
                logger.warning(f"Error parsing market: {e}")
                continue
        
        logger.info(f"Parsed {len(markets)} markets after filtering")
        return markets
