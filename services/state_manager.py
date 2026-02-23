"""
State Manager - Persistance de l'état du bot
=============================================
Gère l'état global: positions, ordres, P&L, cooldowns.
Inspiré de The Beast avec persistance JSON.
"""

import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
import logging
import aiofiles

from config.config import get_app_config, get_trading_config
from config.models import Position, Order, PositionStatus, Market

logger = logging.getLogger(__name__)


@dataclass
class TradingState:
    """État global du trading"""
    
    # Positions ouvertes
    positions: Dict[str, Position] = field(default_factory=dict)
    
    # Positions fermées (historique)
    closed_positions: List[Position] = field(default_factory=list)

    # Ordres en cours
    pending_orders: Dict[str, Order] = field(default_factory=dict)
    
    # P&L
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    daily_pnl: float = 0.0
    daily_start_balance: float = 0.0
    
    # Cooldowns (inspiré The Beast)
    last_loss_time: Optional[datetime] = None
    cooldown_until: Optional[datetime] = None
    category_cooldowns: Dict[str, datetime] = field(default_factory=dict)
    
    # Statistiques session
    session_start: datetime = field(default_factory=datetime.now)
    trades_count: int = 0
    wins: int = 0
    losses: int = 0
    
    # Marchés analysés (cache)
    analyzed_markets: Dict[str, datetime] = field(default_factory=dict)
    
    # Trailing stops actifs (par position_id)
    trailing_floors: Dict[str, float] = field(default_factory=dict)
    highest_profits: Dict[str, float] = field(default_factory=dict)
    
    @property
    def total_pnl(self) -> float:
        return self.realized_pnl + self.unrealized_pnl
    
    @property
    def win_rate(self) -> float:
        total = self.wins + self.losses
        return (self.wins / total * 100) if total > 0 else 0.0
    
    @property
    def is_in_cooldown(self) -> bool:
        if self.cooldown_until is None:
            return False
        return datetime.now() < self.cooldown_until


class StateManager:
    """
    Gestionnaire d'état persisté.
    
    Fonctionnalités:
    - Sauvegarde/chargement JSON automatique
    - Gestion des positions avec trailing stops
    - Cooldowns après pertes
    - Statistiques de session
    """
    
    def __init__(self, state_file: Optional[Path] = None):
        app_config = get_app_config()
        self.state_file = state_file or app_config.STATE_FILE
        self.trading_config = get_trading_config()
        
        self.state = TradingState()
        self._lock = asyncio.Lock()
        self._dirty = False
        
        # Créer le dossier data si nécessaire
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
    
    # ==========================================
    # PERSISTENCE
    # ==========================================
    
    async def load(self) -> bool:
        """Charge l'état depuis le fichier JSON"""
        if not self.state_file.exists():
            logger.info("No state file found, starting fresh")
            return False
        
        try:
            async with aiofiles.open(self.state_file, 'r') as f:
                data = json.loads(await f.read())
            
            # Reconstruire l'état
            self.state = self._deserialize_state(data)
            logger.info(f"Loaded state: {len(self.state.positions)} positions")
            return True
            
        except Exception as e:
            logger.error(f"Error loading state: {e}")
            return False
    
    async def save(self) -> bool:
        """Sauvegarde l'état dans le fichier JSON"""
        async with self._lock:
            try:
                data = self._serialize_state(self.state)
                
                async with aiofiles.open(self.state_file, 'w') as f:
                    await f.write(json.dumps(data, indent=2, default=str))
                
                self._dirty = False
                logger.debug("State saved successfully")
                return True
                
            except Exception as e:
                logger.error(f"Error saving state: {e}")
                return False
    
    def _serialize_state(self, state: TradingState) -> Dict[str, Any]:
        """Convertit l'état en dict sérialisable"""
        return {
            "positions": {
                k: self._position_to_dict(v) 
                for k, v in state.positions.items()
            },
            "closed_positions": [
                self._position_to_dict(v)
                for v in state.closed_positions
            ],
            "pending_orders": {
                k: self._order_to_dict(v)
                for k, v in state.pending_orders.items()
            },
            "realized_pnl": state.realized_pnl,
            "unrealized_pnl": state.unrealized_pnl,
            "daily_pnl": state.daily_pnl,
            "daily_start_balance": state.daily_start_balance,
            "last_loss_time": state.last_loss_time.isoformat() if state.last_loss_time else None,
            "cooldown_until": state.cooldown_until.isoformat() if state.cooldown_until else None,
            "category_cooldowns": {
                k: v.isoformat() for k, v in state.category_cooldowns.items()
            },
            "session_start": state.session_start.isoformat(),
            "trades_count": state.trades_count,
            "wins": state.wins,
            "losses": state.losses,
            "analyzed_markets": {
                k: v.isoformat() for k, v in state.analyzed_markets.items()
            },
            "trailing_floors": state.trailing_floors,
            "highest_profits": state.highest_profits,
            "saved_at": datetime.now().isoformat(),
        }
    
    def _deserialize_state(self, data: Dict[str, Any]) -> TradingState:
        """Reconstruit l'état depuis un dict"""
        state = TradingState()
        
        # Positions
        positions_data = data.get("positions", {})
        for pos_id, pos_dict in positions_data.items():
            state.positions[pos_id] = Position(
                id=pos_dict["id"],
                market_id=pos_dict["market_id"],
                market_question=pos_dict["market_question"],
                is_yes=pos_dict["is_yes"],
                token_id=pos_dict["token_id"],
                size=pos_dict["size"],
                avg_entry_price=pos_dict["avg_entry_price"],
                cost_basis=pos_dict["cost_basis"],
                current_price=pos_dict["current_price"],
                unrealized_pnl=pos_dict["unrealized_pnl"],
                realized_pnl=pos_dict["realized_pnl"],
                status=PositionStatus(pos_dict["status"]),
                opened_at=datetime.fromisoformat(pos_dict["opened_at"]),
                strategy=pos_dict.get("strategy", ""),
            )

        # Closed Positions
        closed_data = data.get("closed_positions", [])
        for pos_dict in closed_data:
            state.closed_positions.append(Position(
                id=pos_dict["id"],
                market_id=pos_dict["market_id"],
                market_question=pos_dict["market_question"],
                is_yes=pos_dict["is_yes"],
                token_id=pos_dict["token_id"],
                size=pos_dict["size"],
                avg_entry_price=pos_dict["avg_entry_price"],
                cost_basis=pos_dict["cost_basis"],
                current_price=pos_dict["current_price"],
                unrealized_pnl=pos_dict["unrealized_pnl"],
                realized_pnl=pos_dict["realized_pnl"],
                status=PositionStatus(pos_dict["status"]),
                opened_at=datetime.fromisoformat(pos_dict["opened_at"]),
                closed_at=datetime.fromisoformat(pos_dict["closed_at"]) if pos_dict.get("closed_at") else None,
                strategy=pos_dict.get("strategy", ""),
            ))

        # Pending orders
        orders_data = data.get("pending_orders", {})
        for order_id, order_dict in orders_data.items():
            state.pending_orders[order_id] = Order(
                id=order_dict["id"],
                market_id=order_dict["market_id"],
                side=OrderSide(order_dict["side"]),
                order_type=OrderType(order_dict["order_type"]),
                token_id=order_dict["token_id"],
                is_yes=order_dict["is_yes"],
                price=order_dict["price"],
                size=order_dict["size"],
                status=order_dict["status"],
                created_at=datetime.fromisoformat(order_dict["created_at"]),
            )
        
        state.realized_pnl = data.get("realized_pnl", 0.0)
        state.unrealized_pnl = data.get("unrealized_pnl", 0.0)
        state.daily_pnl = data.get("daily_pnl", 0.0)
        
        if data.get("last_loss_time"):
            state.last_loss_time = datetime.fromisoformat(data["last_loss_time"])
        if data.get("cooldown_until"):
            state.cooldown_until = datetime.fromisoformat(data["cooldown_until"])
        
        state.trades_count = data.get("trades_count", 0)
        state.wins = data.get("wins", 0)
        state.losses = data.get("losses", 0)
        
        state.trailing_floors = data.get("trailing_floors", {})
        state.highest_profits = data.get("highest_profits", {})
        
        return state
    
    def _position_to_dict(self, pos: Position) -> Dict[str, Any]:
        """Sérialise une position"""
        return {
            "id": pos.id,
            "market_id": pos.market_id,
            "market_question": pos.market_question,
            "is_yes": pos.is_yes,
            "token_id": pos.token_id,
            "size": pos.size,
            "avg_entry_price": pos.avg_entry_price,
            "cost_basis": pos.cost_basis,
            "current_price": pos.current_price,
            "unrealized_pnl": pos.unrealized_pnl,
            "realized_pnl": pos.realized_pnl,
            "status": pos.status.value,
            "opened_at": pos.opened_at.isoformat(),
            "strategy": pos.strategy,
        }
    
    def _order_to_dict(self, order: Order) -> Dict[str, Any]:
        """Sérialise un ordre"""
        return {
            "id": order.id,
            "market_id": order.market_id,
            "side": order.side.value,
            "order_type": order.order_type.value,
            "token_id": order.token_id,
            "is_yes": order.is_yes,
            "price": order.price,
            "size": order.size,
            "status": order.status,
            "created_at": order.created_at.isoformat(),
        }
    
    # ==========================================
    # POSITIONS
    # ==========================================
    
    async def add_position(self, position: Position) -> None:
        """Ajoute une nouvelle position"""
        async with self._lock:
            self.state.positions[position.id] = position
            self.state.trades_count += 1
            self._dirty = True
        
        await self.save()
        logger.info(f"Position added: {position.id}")
    
    async def update_position(self, position: Position) -> None:
        """Met à jour une position existante"""
        async with self._lock:
            self.state.positions[position.id] = position
            self._dirty = True
    
    async def close_position(
        self,
        position_id: str,
        exit_price: float,
        realized_pnl: float
    ) -> Optional[Position]:
        """Ferme une position et enregistre le P&L"""
        async with self._lock:
            if position_id not in self.state.positions:
                return None
            
            position = self.state.positions[position_id]
            position.status = PositionStatus.CLOSED
            position.realized_pnl = realized_pnl
            position.closed_at = datetime.now()
            position.current_price = exit_price
            
            # Mettre à jour les stats
            self.state.realized_pnl += realized_pnl
            self.state.daily_pnl += realized_pnl
            
            if realized_pnl >= 0:
                self.state.wins += 1
            else:
                self.state.losses += 1
                
                # Vérifier si on doit activer un cooldown
                if abs(realized_pnl) >= self.trading_config.LOSS_THRESHOLD_FOR_COOLDOWN:
                    self._activate_cooldown()
            
            # Ajouter à l'historique
            self.state.closed_positions.append(position)
            if len(self.state.closed_positions) > 100:
                self.state.closed_positions.pop(0)

            # Supprimer des positions actives
            del self.state.positions[position_id]
            
            # Nettoyer les trailing
            self.state.trailing_floors.pop(position_id, None)
            self.state.highest_profits.pop(position_id, None)
            
            self._dirty = True
        
        await self.save()
        logger.info(f"Position closed: {position_id}, PnL: {realized_pnl:.2f}")
        return position
    
    def get_position(self, position_id: str) -> Optional[Position]:
        """Récupère une position par ID"""
        return self.state.positions.get(position_id)
    
    def get_positions_by_market(self, market_id: str) -> List[Position]:
        """Récupère les positions pour un marché"""
        return [
            p for p in self.state.positions.values()
            if p.market_id == market_id
        ]
    
    @property
    def open_positions(self) -> List[Position]:
        """Liste des positions ouvertes"""
        return list(self.state.positions.values())
    
    @property
    def closed_positions(self) -> List[Position]:
        """Liste des positions fermées"""
        return self.state.closed_positions

    @property
    def total_exposure(self) -> float:
        """Exposition totale actuelle"""
        return sum(p.cost_basis for p in self.state.positions.values())
    
    # ==========================================
    # COOLDOWNS (inspiré The Beast)
    # ==========================================
    
    def _activate_cooldown(self) -> None:
        """Active le cooldown après une grosse perte"""
        cooldown_seconds = self.trading_config.COOLDOWN_AFTER_LOSS_SECONDS
        self.state.last_loss_time = datetime.now()
        self.state.cooldown_until = datetime.now() + timedelta(seconds=cooldown_seconds)
        logger.warning(f"Cooldown activated until {self.state.cooldown_until}")
    
    def is_cooldown_active(self) -> bool:
        """Vérifie si le cooldown global est actif"""
        return self.state.is_in_cooldown
    
    def is_category_in_cooldown(self, category: str) -> bool:
        """Vérifie si une catégorie est en cooldown"""
        if category not in self.state.category_cooldowns:
            return False
        return datetime.now() < self.state.category_cooldowns[category]
    
    # ==========================================
    # TRAILING STOPS (inspiré The Beast)
    # ==========================================
    
    async def update_trailing_stop(
        self,
        position_id: str,
        current_profit: float
    ) -> Optional[float]:
        """
        Met à jour le trailing stop pour une position.
        
        Returns:
            Le nouveau floor si mis à jour, None sinon
        """
        async with self._lock:
            highest = self.state.highest_profits.get(position_id, 0)
            
            if current_profit > highest:
                self.state.highest_profits[position_id] = current_profit
                highest = current_profit
                
                # Vérifier les niveaux de trailing
                for threshold, floor_pct in self.trading_config.TRAILING_PROFIT_LEVELS:
                    if highest >= threshold:
                        new_floor = highest * floor_pct
                        current_floor = self.state.trailing_floors.get(position_id, 0)
                        
                        if new_floor > current_floor:
                            self.state.trailing_floors[position_id] = new_floor
                            self._dirty = True
                            return new_floor
        
        return None
    
    def get_trailing_floor(self, position_id: str) -> float:
        """Récupère le floor actuel pour une position"""
        return self.state.trailing_floors.get(position_id, 0.0)
    
    # ==========================================
    # RISK CHECKS
    # ==========================================
    
    def can_open_position(
        self,
        size_usdc: float,
        category: str
    ) -> tuple[bool, str]:
        """
        Vérifie si on peut ouvrir une nouvelle position.
        
        Returns:
            (can_open, reason)
        """
        # Vérifier cooldown global
        if self.is_cooldown_active():
            return False, f"Global cooldown until {self.state.cooldown_until}"
        
        # Vérifier cooldown catégorie
        if self.is_category_in_cooldown(category):
            return False, f"Category {category} in cooldown"
        
        # Vérifier limite daily loss
        if self.state.daily_pnl <= -self.trading_config.DAILY_LOSS_LIMIT_USDC:
            return False, f"Daily loss limit reached: {self.state.daily_pnl:.2f}"
        
        # Vérifier exposition max
        new_exposure = self.total_exposure + size_usdc
        if new_exposure > self.trading_config.MAX_TOTAL_EXPOSURE_USDC:
            return False, f"Max exposure would be exceeded: {new_exposure:.2f}"
        
        # Vérifier nombre de positions
        if len(self.state.positions) >= self.trading_config.MAX_TOTAL_POSITIONS:
            return False, f"Max positions reached: {len(self.state.positions)}"
        
        # Vérifier taille position
        if size_usdc > self.trading_config.MAX_POSITION_SIZE_USDC:
            return False, f"Position too large: {size_usdc:.2f}"
        
        if size_usdc < self.trading_config.MIN_POSITION_SIZE_USDC:
            return False, f"Position too small: {size_usdc:.2f}"
        
        return True, "OK"
    
    # ==========================================
    # STATS
    # ==========================================
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques de session"""
        return {
            "session_start": self.state.session_start.isoformat(),
            "trades_count": self.state.trades_count,
            "wins": self.state.wins,
            "losses": self.state.losses,
            "win_rate": f"{self.state.win_rate:.1f}%",
            "realized_pnl": self.state.realized_pnl,
            "unrealized_pnl": self.state.unrealized_pnl,
            "total_pnl": self.state.total_pnl,
            "daily_pnl": self.state.daily_pnl,
            "open_positions": len(self.state.positions),
            "total_exposure": self.total_exposure,
            "in_cooldown": self.is_cooldown_active(),
        }
