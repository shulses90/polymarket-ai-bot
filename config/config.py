"""
Bot Polymarket - Configuration Centrale
========================================
Toutes les configurations du bot centralisées ici.
Utilise pydantic-settings pour la validation et le chargement depuis .env
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from pathlib import Path


class PolymarketConfig(BaseSettings):
    """Configuration des APIs Polymarket"""
    
    # Polymarket API Authentication
    POLYMARKET_API_KEY: str = Field(default="", description="Clé API Polymarket")
    POLYMARKET_API_SECRET: str = Field(default="", description="Secret API Polymarket")
    POLYMARKET_PASSPHRASE: str = Field(default="", description="Passphrase API Polymarket")
    
    # Wallet Configuration (Polygon)
    WALLET_PRIVATE_KEY: str = Field(default="", description="Clé privée wallet Polygon")
    WALLET_ADDRESS: str = Field(default="", description="Adresse wallet publique")
    
    # API Endpoints
    CLOB_API_URL: str = "https://clob.polymarket.com"
    GAMMA_API_URL: str = "https://gamma-api.polymarket.com"
    
    class Config:
        env_prefix = "POLY_"


class LLMConfig(BaseSettings):
    """Configuration OpenRouter (Gateway LLM unifié)"""
    
    OPENROUTER_API_KEY: str = Field(default="", description="Clé API OpenRouter")
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    
    # Modèles par agent - facilement modifiable pour nouveaux modèles
    AGENT_MODELS: dict = {
        "research": "anthropic/claude-3.5-sonnet",      # Deep reasoning
        "analysis": "google/gemini-2.0-flash-exp",      # Fast + accurate  
        "validation": "openai/gpt-4o-mini",             # Quick checks
        "data": "google/gemini-2.0-flash-exp",          # Fast parsing
    }
    
    # Fallback si modèle indisponible
    FALLBACK_MODEL: str = "openai/gpt-4o-mini"
    
    # Paramètres LLM
    DEFAULT_TEMPERATURE: float = 0.3
    MAX_TOKENS: int = 4096
    
    class Config:
        env_prefix = "LLM_"


class TradingConfig(BaseSettings):
    """Configuration du trading et gestion de risque"""
    
    # Position Sizing
    MAX_POSITION_SIZE_USDC: float = Field(default=100.0, description="Taille max par position")
    MIN_POSITION_SIZE_USDC: float = Field(default=5.0, description="Taille min par position")
    MAX_TOTAL_EXPOSURE_USDC: float = Field(default=500.0, description="Exposition totale max")
    MAX_POSITIONS_PER_CATEGORY: int = 3
    MAX_TOTAL_POSITIONS: int = 10
    
    # Confidence Thresholds
    MIN_CONFIDENCE_THRESHOLD: float = 0.70
    HIGH_CONFIDENCE_THRESHOLD: float = 0.85
    
    # Risk Management (inspiré The Beast)
    DAILY_LOSS_LIMIT_USDC: float = 100.0
    TRAILING_PROFIT_LEVELS: list = [
        (20.0, 0.05),   # +20 USDC → floor at +5%
        (50.0, 0.10),   # +50 USDC → floor at +10%
        (100.0, 0.20),  # +100 USDC → floor at +20%
    ]
    
    # Cooldowns (leçon The Beast)
    COOLDOWN_AFTER_LOSS_SECONDS: int = 900      # 15 min après grosse perte
    LOSS_THRESHOLD_FOR_COOLDOWN: float = 50.0   # Seuil de perte pour cooldown
    
    # Categories actives
    ACTIVE_CATEGORIES: list = ["politics", "crypto", "sports"]
    
    class Config:
        env_prefix = "TRADE_"


class TelegramConfig(BaseSettings):
    """Configuration Telegram Bot"""
    
    BOT_TOKEN: str = Field(default="", description="Token du bot Telegram")
    ADMIN_CHAT_ID: str = Field(default="", description="Chat ID admin pour notifications")
    ENABLE_NOTIFICATIONS: bool = True
    
    class Config:
        env_prefix = "TG_"


class AppConfig(BaseSettings):
    """Configuration globale de l'application"""
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    LOGS_DIR: Path = BASE_DIR / "logs"
    STATE_FILE: Path = DATA_DIR / "polymarket_state.json"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    
    # Scanning
    SCAN_INTERVAL_SECONDS: int = 60
    MARKET_REFRESH_INTERVAL_SECONDS: int = 300
    
    # Mode
    DRY_RUN: bool = True  # True = pas de vrais trades, juste simulation
    DEBUG: bool = False
    
    class Config:
        env_prefix = "APP_"


# Instances globales (lazy loading)
_polymarket_config: Optional[PolymarketConfig] = None
_llm_config: Optional[LLMConfig] = None
_trading_config: Optional[TradingConfig] = None
_telegram_config: Optional[TelegramConfig] = None
_app_config: Optional[AppConfig] = None


def get_polymarket_config() -> PolymarketConfig:
    global _polymarket_config
    if _polymarket_config is None:
        _polymarket_config = PolymarketConfig()
    return _polymarket_config


def get_llm_config() -> LLMConfig:
    global _llm_config
    if _llm_config is None:
        _llm_config = LLMConfig()
    return _llm_config


def get_trading_config() -> TradingConfig:
    global _trading_config
    if _trading_config is None:
        _trading_config = TradingConfig()
    return _trading_config


def get_telegram_config() -> TelegramConfig:
    global _telegram_config
    if _telegram_config is None:
        _telegram_config = TelegramConfig()
    return _telegram_config


def get_app_config() -> AppConfig:
    global _app_config
    if _app_config is None:
        _app_config = AppConfig()
    return _app_config
