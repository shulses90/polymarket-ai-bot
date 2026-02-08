"""
CLOB API Client - Trading sur Polymarket
=========================================
Client pour l'API CLOB qui permet de placer des ordres et gérer les positions.
"""

import httpx
import hmac
import hashlib
import base64
import time
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging
import json

from config.config import get_polymarket_config
from config.models import Order, OrderSide, OrderType, Position

logger = logging.getLogger(__name__)


class CLOBAPIClient:
    """
    Client pour l'API CLOB de Polymarket (trading).
    
    Permet de:
    - Récupérer les order books
    - Placer des ordres (market, limit)
    - Gérer les positions ouvertes
    - Annuler des ordres
    """
    
    def __init__(self, config=None):
        self.config = config or get_polymarket_config()
        self.base_url = self.config.CLOB_API_URL
        self.api_key = self.config.POLYMARKET_API_KEY
        self.api_secret = self.config.POLYMARKET_API_SECRET
        self.passphrase = self.config.POLYMARKET_PASSPHRASE
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
        )
    
    async def close(self):
        """Ferme le client HTTP"""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    # ==========================================
    # AUTHENTICATION
    # ==========================================
    
    def _generate_signature(
        self,
        timestamp: str,
        method: str,
        path: str,
        body: str = ""
    ) -> str:
        """
        Génère la signature HMAC pour l'authentification.
        
        Args:
            timestamp: Timestamp Unix en secondes
            method: HTTP method (GET, POST, etc.)
            path: Endpoint path
            body: Request body (JSON string)
        
        Returns:
            Signature base64 encodée
        """
        message = f"{timestamp}{method.upper()}{path}{body}"
        signature = hmac.new(
            base64.b64decode(self.api_secret),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        return base64.b64encode(signature).decode('utf-8')
    
    def _get_auth_headers(
        self,
        method: str,
        path: str,
        body: str = ""
    ) -> Dict[str, str]:
        """
        Génère les headers d'authentification.
        """
        timestamp = str(int(time.time()))
        signature = self._generate_signature(timestamp, method, path, body)
        
        return {
            "POLY-API-KEY": self.api_key,
            "POLY-SIGNATURE": signature,
            "POLY-TIMESTAMP": timestamp,
            "POLY-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
    
    # ==========================================
    # ORDER BOOK
    # ==========================================
    
    async def get_order_book(
        self,
        token_id: str,
    ) -> Dict[str, Any]:
        """
        Récupère le carnet d'ordres pour un token.
        
        Args:
            token_id: ID du token (YES ou NO)
        
        Returns:
            Order book avec bids et asks
        """
        path = f"/book"
        params = {"token_id": token_id}
        
        try:
            response = await self.client.get(path, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching order book: {e}")
            raise
    
    async def get_midpoint(self, token_id: str) -> Optional[float]:
        """
        Récupère le prix mid-point pour un token.
        
        Returns:
            Prix mid-point ou None si pas de liquidité
        """
        path = f"/midpoint"
        params = {"token_id": token_id}
        
        try:
            response = await self.client.get(path, params=params)
            response.raise_for_status()
            data = response.json()
            return float(data.get("mid", 0))
        except Exception as e:
            logger.error(f"Error fetching midpoint: {e}")
            return None
    
    async def get_price(self, token_id: str, side: OrderSide) -> Optional[float]:
        """
        Récupère le meilleur prix pour un côté.
        
        Args:
            token_id: ID du token
            side: BUY ou SELL
        
        Returns:
            Prix ou None
        """
        path = f"/price"
        params = {"token_id": token_id, "side": side.value}
        
        try:
            response = await self.client.get(path, params=params)
            response.raise_for_status()
            data = response.json()
            return float(data.get("price", 0))
        except Exception as e:
            logger.error(f"Error fetching price: {e}")
            return None
    
    # ==========================================
    # ORDERS
    # ==========================================
    
    async def place_order(
        self,
        token_id: str,
        side: OrderSide,
        size: float,
        price: Optional[float] = None,
        order_type: OrderType = OrderType.LIMIT,
    ) -> Dict[str, Any]:
        """
        Place un ordre sur le marché.
        
        Args:
            token_id: ID du token à trader
            side: BUY ou SELL
            size: Taille en USDC
            price: Prix limite (requis pour LIMIT orders)
            order_type: Type d'ordre
        
        Returns:
            Réponse API avec l'ID de l'ordre
        """
        path = "/order"
        
        order_data = {
            "tokenID": token_id,
            "side": side.value,
            "size": str(size),
            "type": order_type.value,
        }
        
        if price is not None:
            order_data["price"] = str(price)
        
        body = json.dumps(order_data)
        headers = self._get_auth_headers("POST", path, body)
        
        try:
            response = await self.client.post(
                path,
                content=body,
                headers=headers
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"Order placed: {result}")
            return result
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error placing order: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            raise
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """
        Annule un ordre ouvert.
        
        Args:
            order_id: ID de l'ordre à annuler
        
        Returns:
            Réponse API
        """
        path = f"/order/{order_id}"
        headers = self._get_auth_headers("DELETE", path)
        
        try:
            response = await self.client.delete(path, headers=headers)
            response.raise_for_status()
            logger.info(f"Order {order_id} cancelled")
            return response.json()
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            raise
    
    async def cancel_all_orders(self) -> Dict[str, Any]:
        """Annule tous les ordres ouverts."""
        path = "/orders"
        headers = self._get_auth_headers("DELETE", path)
        
        try:
            response = await self.client.delete(path, headers=headers)
            response.raise_for_status()
            logger.info("All orders cancelled")
            return response.json()
        except Exception as e:
            logger.error(f"Error cancelling all orders: {e}")
            raise
    
    async def get_orders(
        self,
        market_id: Optional[str] = None,
        status: str = "open"  # open, filled, cancelled
    ) -> List[Dict[str, Any]]:
        """
        Récupère les ordres.
        
        Args:
            market_id: Filtrer par marché (optionnel)
            status: Status des ordres
        
        Returns:
            Liste des ordres
        """
        path = "/orders"
        params = {"status": status}
        if market_id:
            params["market"] = market_id
        
        headers = self._get_auth_headers("GET", path)
        
        try:
            response = await self.client.get(path, params=params, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching orders: {e}")
            raise
    
    # ==========================================
    # POSITIONS
    # ==========================================
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """
        Récupère toutes les positions ouvertes.
        
        Returns:
            Liste des positions
        """
        path = "/positions"
        headers = self._get_auth_headers("GET", path)
        
        try:
            response = await self.client.get(path, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            raise
    
    async def get_balance(self) -> Dict[str, Any]:
        """
        Récupère le solde du compte.
        
        Returns:
            Solde USDC et autres tokens
        """
        path = "/balance"
        headers = self._get_auth_headers("GET", path)
        
        try:
            response = await self.client.get(path, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            raise
    
    # ==========================================
    # TRADES
    # ==========================================
    
    async def get_trades(
        self,
        market_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Récupère l'historique des trades.
        
        Args:
            market_id: Filtrer par marché
            limit: Nombre de trades
        
        Returns:
            Liste des trades
        """
        path = "/trades"
        params = {"limit": limit}
        if market_id:
            params["market"] = market_id
        
        headers = self._get_auth_headers("GET", path)
        
        try:
            response = await self.client.get(path, params=params, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching trades: {e}")
            raise
    
    # ==========================================
    # HELPERS
    # ==========================================
    
    async def buy_yes(
        self,
        token_yes_id: str,
        size_usdc: float,
        max_price: float = 0.99
    ) -> Dict[str, Any]:
        """
        Shortcut pour acheter des tokens YES.
        
        Args:
            token_yes_id: ID du token YES
            size_usdc: Montant en USDC
            max_price: Prix maximum acceptable
        
        Returns:
            Réponse de l'ordre
        """
        return await self.place_order(
            token_id=token_yes_id,
            side=OrderSide.BUY,
            size=size_usdc,
            price=max_price,
            order_type=OrderType.LIMIT
        )
    
    async def buy_no(
        self,
        token_no_id: str,
        size_usdc: float,
        max_price: float = 0.99
    ) -> Dict[str, Any]:
        """
        Shortcut pour acheter des tokens NO.
        """
        return await self.place_order(
            token_id=token_no_id,
            side=OrderSide.BUY,
            size=size_usdc,
            price=max_price,
            order_type=OrderType.LIMIT
        )
    
    async def sell_position(
        self,
        token_id: str,
        size: float,
        min_price: float = 0.01
    ) -> Dict[str, Any]:
        """
        Vend une position.
        
        Args:
            token_id: ID du token à vendre
            size: Nombre de tokens
            min_price: Prix minimum acceptable
        
        Returns:
            Réponse de l'ordre
        """
        return await self.place_order(
            token_id=token_id,
            side=OrderSide.SELL,
            size=size,
            price=min_price,
            order_type=OrderType.LIMIT
        )
