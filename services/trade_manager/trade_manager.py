"""
Trade Manager - Exécution et gestion des trades
================================================
Exécute les signaux et gère le cycle de vie des positions.
"""

import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime
from dataclasses import dataclass
import logging
import uuid

from services.polymarket.clob_client import CLOBAPIClient
from services.state_manager import StateManager
from config.config import get_trading_config, get_app_config
from config.models import Signal, Order, Position, OrderSide, OrderType, PositionStatus

logger = logging.getLogger(__name__)


@dataclass
class TradeResult:
    """Résultat d'une exécution de trade"""
    success: bool
    order: Optional[Order] = None
    position: Optional[Position] = None
    error_message: str = ""
    execution_time_ms: float = 0.0


class TradeManager:
    """
    Gestionnaire des trades.
    
    Responsabilités:
    - Exécuter les signaux (ouvrir des positions)
    - Gérer les positions ouvertes (trailing stops, exits)
    - Clôturer les positions
    - Respecter les limites de risque
    """
    
    def __init__(
        self,
        clob_client: Optional[CLOBAPIClient] = None,
        state_manager: Optional[StateManager] = None,
    ):
        self.clob = clob_client or CLOBAPIClient()
        self.state = state_manager or StateManager()
        self.trading_config = get_trading_config()
        self.app_config = get_app_config()
        
        self.logger = logging.getLogger("trade_manager")
        self.dry_run = self.app_config.DRY_RUN
    
    async def execute_signal(self, signal: Signal) -> TradeResult:
        """
        Exécute un signal de trading.
        
        Args:
            signal: Le signal à exécuter
        
        Returns:
            TradeResult avec l'ordre et la position créée
        """
        start_time = datetime.now()
        
        self.logger.info(f"Executing signal: {signal.id}")
        
        # Vérifier si le signal est encore valide
        if datetime.now() > signal.expires_at:
            return TradeResult(
                success=False,
                error_message="Signal expired"
            )
        
        # Vérifier les limites de risque
        can_trade, reason = self.state.can_open_position(
            size_usdc=signal.recommended_size_usdc,
            category="default",  # TODO: récupérer la catégorie du marché
        )
        
        if not can_trade:
            return TradeResult(
                success=False,
                error_message=f"Risk check failed: {reason}"
            )
        
        try:
            # Créer l'ordre
            order = await self._place_order(signal)
            
            if order is None:
                return TradeResult(
                    success=False,
                    error_message="Order placement failed"
                )
            
            # Créer la position
            position = self._create_position_from_order(order, signal)
            
            # Enregistrer dans le state
            await self.state.add_position(position)
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self.logger.info(
                f"Signal executed: order={order.id}, position={position.id}, "
                f"size={position.cost_basis:.2f} USDC"
            )
            
            return TradeResult(
                success=True,
                order=order,
                position=position,
                execution_time_ms=execution_time,
            )
            
        except Exception as e:
            self.logger.error(f"Signal execution failed: {e}")
            return TradeResult(
                success=False,
                error_message=str(e)
            )
    
    async def _place_order(self, signal: Signal) -> Optional[Order]:
        """Place l'ordre sur Polymarket"""
        
        if self.dry_run:
            # Mode simulation - créer un ordre fictif
            return Order(
                id=f"dry_order_{uuid.uuid4().hex[:8]}",
                market_id=signal.market_id,
                side=signal.action,
                order_type=OrderType.LIMIT,
                token_id=f"token_{'yes' if signal.is_yes else 'no'}",
                is_yes=signal.is_yes,
                price=signal.entry_price,
                size=signal.recommended_size_usdc,
                status="FILLED",
                filled_size=signal.recommended_size_usdc,
                filled_at=datetime.now(),
                strategy=signal.strategy,
                signal_id=signal.id,
            )
        
        # Mode réel - appeler l'API
        try:
            # Déterminer le token_id (nécessite les infos du marché)
            # TODO: Récupérer le vrai token_id depuis le market
            token_id = "real_token_id"  # Placeholder
            
            result = await self.clob.place_order(
                token_id=token_id,
                side=signal.action,
                size=signal.recommended_size_usdc,
                price=signal.entry_price,
                order_type=OrderType.LIMIT,
            )
            
            return Order(
                id=result.get("order_id", str(uuid.uuid4())),
                market_id=signal.market_id,
                side=signal.action,
                order_type=OrderType.LIMIT,
                token_id=token_id,
                is_yes=signal.is_yes,
                price=signal.entry_price,
                size=signal.recommended_size_usdc,
                status=result.get("status", "PENDING"),
                strategy=signal.strategy,
                signal_id=signal.id,
            )
            
        except Exception as e:
            self.logger.error(f"Order placement error: {e}")
            return None
    
    def _create_position_from_order(
        self,
        order: Order,
        signal: Signal,
    ) -> Position:
        """Crée une position à partir d'un ordre exécuté"""
        return Position(
            id=f"pos_{uuid.uuid4().hex[:8]}",
            market_id=order.market_id,
            market_question="",  # TODO: récupérer depuis le marché
            is_yes=order.is_yes,
            token_id=order.token_id,
            size=order.filled_size / order.price,  # Nombre de tokens
            avg_entry_price=order.price,
            cost_basis=order.filled_size,
            current_price=order.price,
            status=PositionStatus.OPEN,
            strategy=signal.strategy,
            signal_id=signal.id,
        )
    
    async def close_position(
        self,
        position_id: str,
        reason: str = "manual",
    ) -> TradeResult:
        """
        Ferme une position.
        
        Args:
            position_id: ID de la position à fermer
            reason: Raison de la clôture
        
        Returns:
            TradeResult
        """
        position = self.state.get_position(position_id)
        
        if position is None:
            return TradeResult(
                success=False,
                error_message=f"Position {position_id} not found"
            )
        
        self.logger.info(f"Closing position {position_id}: {reason}")
        
        try:
            if not self.dry_run:
                # Vendre les tokens
                await self.clob.sell_position(
                    token_id=position.token_id,
                    size=position.size,
                    min_price=0.01,  # Accepter n'importe quel prix
                )
            
            # Calculer le P&L
            # En mode dry run, simuler le prix actuel
            exit_price = position.current_price
            realized_pnl = (exit_price - position.avg_entry_price) * position.size
            
            # Mettre à jour le state
            await self.state.close_position(
                position_id=position_id,
                exit_price=exit_price,
                realized_pnl=realized_pnl,
            )
            
            self.logger.info(
                f"Position closed: {position_id}, PnL: {realized_pnl:.2f} USDC"
            )
            
            return TradeResult(
                success=True,
                position=position,
            )
            
        except Exception as e:
            self.logger.error(f"Close position failed: {e}")
            return TradeResult(
                success=False,
                error_message=str(e)
            )
    
    async def check_and_update_positions(self) -> Dict[str, Any]:
        """
        Vérifie et met à jour toutes les positions ouvertes.
        
        Optimisation Bolt ⚡: Parallélisation de la récupération des prix midpoint
        pour réduire le temps de cycle total. Utilise un Semaphore pour limiter
        la concurrence et respecter les rate limits de l'API.

        - Met à jour les prix actuels (en parallèle)
        - Vérifie les trailing stops (séquentiel pour la cohérence de l'état)
        - Déclenche les exits si nécessaire
        """
        positions = self.state.open_positions
        
        if not positions:
            return {"checked": 0, "closed": 0}

        # 1. Récupération des prix en parallèle (IO-bound)
        # On utilise un semaphore pour ne pas spammer l'API Polymarket
        semaphore = asyncio.Semaphore(5)
        
        async def fetch_price(pos: Position):
            if self.dry_run:
                return pos.token_id, pos.current_price

            async with semaphore:
                try:
                    price = await self.clob.get_midpoint(pos.token_id)
                    return pos.token_id, price if price is not None else pos.current_price
                except Exception as e:
                    self.logger.warning(f"Failed to fetch price for {pos.token_id}: {e}")
                    return pos.token_id, pos.current_price

        # Exécuter les fetchs en parallèle
        price_results = await asyncio.gather(*(fetch_price(p) for p in positions))
        prices_map = dict(price_results)

        # 2. Mise à jour séquentielle des positions (State-bound)
        closed_count = 0
        for position in positions:
            # Mettre à jour le prix avec la valeur récupérée
            position.current_price = prices_map.get(position.token_id, position.current_price)
            
            # Mettre à jour P&L non réalisé
            position.unrealized_pnl = (
                position.current_price - position.avg_entry_price
            ) * position.size
            
            # Mettre à jour le state
            await self.state.update_position(position)
            
            # Vérifier trailing stop
            current_profit = position.unrealized_pnl
            floor = self.state.get_trailing_floor(position.id)
            
            if current_profit < floor:
                # Trailing stop déclenché
                self.logger.info(
                    f"Trailing stop triggered for {position.id}: "
                    f"profit={current_profit:.2f}, floor={floor:.2f}"
                )
                await self.close_position(position.id, reason="trailing_stop")
                closed_count += 1
            else:
                # Mettre à jour le trailing floor
                await self.state.update_trailing_stop(position.id, current_profit)
        
        return {
            "checked": len(positions),
            "closed": closed_count,
        }
    
    async def execute_multiple_signals(
        self,
        signals: List[Signal],
        max_concurrent: int = 2,
    ) -> List[TradeResult]:
        """
        Exécute plusieurs signaux.
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def execute_with_semaphore(signal: Signal) -> TradeResult:
            async with semaphore:
                return await self.execute_signal(signal)
        
        tasks = [execute_with_semaphore(s) for s in signals]
        return await asyncio.gather(*tasks)
