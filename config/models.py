"""
Bot Polymarket - Modèles de Données
===================================
Dataclasses pour représenter les entités du système.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class MarketCategory(str, Enum):
    """Catégories de marchés Polymarket"""
    POLITICS = "politics"
    CRYPTO = "crypto"
    SPORTS = "sports"
    POP_CULTURE = "pop_culture"
    SCIENCE = "science"
    BUSINESS = "business"
    OTHER = "other"


class OrderSide(str, Enum):
    """Côté de l'ordre"""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    """Type d'ordre"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    GTC = "GTC"  # Good Till Cancelled


class PositionStatus(str, Enum):
    """Status d'une position"""
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    PENDING = "PENDING"


class PredictionConfidence(str, Enum):
    """Niveau de confidence de prédiction"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# ============================================
# MARKET MODELS
# ============================================

@dataclass
class Market:
    """Représente un marché Polymarket"""
    id: str
    question: str
    description: str
    category: MarketCategory
    end_date: datetime
    
    # Tokens
    token_yes_id: str
    token_no_id: str
    
    # Prix actuels (0.0 - 1.0)
    yes_price: float
    no_price: float
    
    # Volume et liquidité
    volume_24h: float = 0.0
    total_volume: float = 0.0
    liquidity: float = 0.0
    
    # Métadonnées
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    @property
    def spread(self) -> float:
        """Spread entre YES et NO (devrait être proche de 0)"""
        return abs((self.yes_price + self.no_price) - 1.0)
    
    def get_time_to_resolution(self, now: Optional[datetime] = None) -> float:
        """
        Calcul le temps restant avant résolution en heures.
        Permet de passer un timestamp pré-calculé pour optimiser les performances.
        """
        t = now or datetime.now()
        delta = self.end_date - t
        return delta.total_seconds() / 3600

    @property
    def time_to_resolution(self) -> float:
        """Temps restant avant résolution en heures"""
        return self.get_time_to_resolution()


@dataclass
class OrderBook:
    """Carnet d'ordres pour un marché"""
    market_id: str
    
    # Bids (acheteurs) - liste de (price, size)
    bids: List[tuple] = field(default_factory=list)
    
    # Asks (vendeurs) - liste de (price, size)
    asks: List[tuple] = field(default_factory=list)
    
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def best_bid(self) -> Optional[float]:
        return self.bids[0][0] if self.bids else None
    
    @property
    def best_ask(self) -> Optional[float]:
        return self.asks[0][0] if self.asks else None
    
    @property
    def mid_price(self) -> Optional[float]:
        if self.best_bid and self.best_ask:
            return (self.best_bid + self.best_ask) / 2
        return None


# ============================================
# ORDER & POSITION MODELS
# ============================================

@dataclass
class Order:
    """Représente un ordre sur Polymarket"""
    id: str
    market_id: str
    
    side: OrderSide
    order_type: OrderType
    
    # Token acheté (YES ou NO)
    token_id: str
    is_yes: bool
    
    # Prix et quantité
    price: float  # Prix unitaire (0.0 - 1.0)
    size: float   # Quantité en USDC
    
    # Status
    status: str = "PENDING"  # PENDING, FILLED, PARTIAL, CANCELLED
    filled_size: float = 0.0
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    filled_at: Optional[datetime] = None
    
    # Métadonnées
    strategy: str = ""
    signal_id: str = ""


@dataclass
class Position:
    """Représente une position ouverte"""
    id: str
    market_id: str
    market_question: str
    
    # Position
    is_yes: bool
    token_id: str
    
    # Taille et coût
    size: float  # Nombre de tokens
    avg_entry_price: float
    cost_basis: float  # USDC investi
    
    # P&L
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    
    # Status et dates
    status: PositionStatus = PositionStatus.OPEN
    opened_at: datetime = field(default_factory=datetime.now)
    closed_at: Optional[datetime] = None
    
    # Trailing stop (inspiré The Beast)
    highest_profit: float = 0.0
    trailing_floor: float = 0.0
    
    # Métadonnées
    strategy: str = ""
    signal_id: str = ""
    
    @property
    def current_value(self) -> float:
        """Valeur actuelle de la position"""
        return self.size * self.current_price
    
    @property
    def pnl_percent(self) -> float:
        """P&L en pourcentage"""
        if self.cost_basis == 0:
            return 0.0
        return (self.unrealized_pnl / self.cost_basis) * 100


# ============================================
# PREDICTION MODELS
# ============================================

@dataclass
class Prediction:
    """Prédiction générée par l'AI Brain"""
    id: str
    market_id: str
    market_question: str
    
    # Estimation
    probability_yes: float  # 0.0 - 1.0
    probability_no: float   # 0.0 - 1.0
    
    # Confidence
    confidence: PredictionConfidence
    confidence_score: float  # 0.0 - 1.0
    
    # Analyse
    key_factors: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    reasoning: str = ""
    sources_used: List[str] = field(default_factory=list)
    
    # Comparaison avec le marché
    market_yes_price: float = 0.0
    edge: float = 0.0  # Notre estimation - prix marché
    expected_value: float = 0.0
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    
    # Modèle utilisé
    model_used: str = ""
    
    @property
    def is_actionable(self) -> bool:
        """Vérifie si la prédiction justifie un trade"""
        return (
            self.confidence != PredictionConfidence.LOW 
            and abs(self.edge) > 0.05  # Edge > 5%
            and self.expected_value > 0
        )


@dataclass
class Signal:
    """Signal de trading généré à partir d'une Prediction"""
    id: str
    prediction_id: str
    market_id: str
    
    # Action recommandée
    action: OrderSide  # BUY or SELL
    is_yes: bool  # True = token YES, False = token NO
    
    # Sizing recommandé
    recommended_size_usdc: float
    max_size_usdc: float
    
    # Prix cibles
    entry_price: float
    target_exit_price: float
    stop_loss_price: float
    
    # Métriques
    expected_value: float
    risk_reward_ratio: float
    confidence_score: float
    
    # Status
    status: str = "PENDING"  # PENDING, EXECUTED, EXPIRED, CANCELLED
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=datetime.now)
    executed_at: Optional[datetime] = None
    
    # Métadonnées
    strategy: str = ""
    notes: str = ""
