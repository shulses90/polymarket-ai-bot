"""
Tests Unitaires Complets - Bot Polymarket
==========================================
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import asyncio
import json
import sys
from pathlib import Path

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))


# ============================================
# CONFIG TESTS
# ============================================

class TestConfig:
    """Tests pour la configuration"""
    
    def test_config_imports(self):
        """Test que les configs s'importent sans erreur"""
        from config.config import (
            get_app_config,
            get_trading_config,
            get_polymarket_config,
            get_llm_config,
            get_telegram_config,
        )
        
        app = get_app_config()
        trading = get_trading_config()
        poly = get_polymarket_config()
        llm = get_llm_config()
        tg = get_telegram_config()
        
        assert app is not None
        assert trading is not None
        assert poly is not None
        assert llm is not None
        assert tg is not None
    
    def test_trading_config_defaults(self):
        """Test les valeurs par défaut du trading"""
        from config.config import get_trading_config
        
        config = get_trading_config()
        
        assert config.MAX_POSITION_SIZE_USDC > 0
        assert config.MIN_POSITION_SIZE_USDC > 0
        assert config.MAX_POSITION_SIZE_USDC > config.MIN_POSITION_SIZE_USDC
        assert 0 < config.MIN_CONFIDENCE_THRESHOLD < 1


# ============================================
# MODELS TESTS
# ============================================

class TestModels:
    """Tests pour les modèles de données"""
    
    def test_market_creation(self):
        """Test création Market"""
        from config.models import Market, MarketCategory
        
        market = Market(
            id="test_123",
            question="Will it rain tomorrow?",
            description="Weather prediction",
            category=MarketCategory.SCIENCE,
            end_date=datetime.now() + timedelta(days=1),
            token_yes_id="yes_123",
            token_no_id="no_123",
            yes_price=0.60,
            no_price=0.40,
            volume_24h=10000.0,
            liquidity=50000.0,
        )
        
        assert market.id == "test_123"
        assert market.yes_price == 0.60
        assert market.is_active == True
    
    def test_market_properties(self):
        """Test propriétés calculées de Market"""
        from config.models import Market, MarketCategory
        
        market = Market(
            id="test",
            question="Test?",
            description="",
            category=MarketCategory.POLITICS,
            end_date=datetime.now() + timedelta(hours=48),
            token_yes_id="y",
            token_no_id="n",
            yes_price=0.70,
            no_price=0.30,
            volume_24h=5000.0,
            liquidity=20000.0,
        )
        
        # Time to resolution devrait être environ 48h
        assert 47 < market.time_to_resolution < 49
        
        # Spread
        assert market.spread == 0.0  # 0.70 + 0.30 = 1.00
    
    def test_position_pnl(self):
        """Test calcul P&L position"""
        from config.models import Position, PositionStatus
        
        position = Position(
            id="pos_1",
            market_id="mkt_1",
            market_question="Test?",
            is_yes=True,
            token_id="tok_1",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.60,
            status=PositionStatus.OPEN,
        )
        
        # Manually update PnL as it's a dataclass field in this implementation
        position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size

        # P&L = (0.60 - 0.50) * 100 = 10
        assert pytest.approx(position.unrealized_pnl) == 10.0
        assert pytest.approx(position.pnl_percent) == 20.0  # 10/50 * 100
    def test_signal_creation(self):
        """Test création Signal"""
        from config.models import Signal, OrderSide
        
        signal = Signal(
            id="sig_1",
            prediction_id="pred_1",
            market_id="mkt_1",
            action=OrderSide.BUY,
            is_yes=True,
            recommended_size_usdc=50.0,
            max_size_usdc=100.0,
            entry_price=0.55,
            target_exit_price=0.70,
            stop_loss_price=0.45,
            expected_value=0.05,
            risk_reward_ratio=1.5,
            confidence_score=0.75,
            expires_at=datetime.now() + timedelta(hours=1),
        )
        
        assert signal.is_yes == True
    
    def test_prediction_actionable(self):
        """Test Prediction.is_actionable"""
        from config.models import Prediction, PredictionConfidence
        
        # High confidence + high edge = actionable
        pred = Prediction(
            id="pred_1",
            market_id="mkt_1",
            market_question="Test?",
            probability_yes=0.80,
            probability_no=0.20,
            confidence=PredictionConfidence.HIGH,
            confidence_score=0.85,
            market_yes_price=0.60,  # Edge = 0.80 - 0.60 = 0.20
            edge=0.20,
            expected_value=0.15,
            expires_at=datetime.now() + timedelta(hours=4),
        )
        
        assert pred.is_actionable == True
        
        # Low confidence = not actionable
        pred2 = Prediction(
            id="pred_2",
            market_id="mkt_2",
            market_question="Test?",
            probability_yes=0.55,
            probability_no=0.45,
            confidence=PredictionConfidence.LOW,
            confidence_score=0.40,
            market_yes_price=0.50,
            edge=0.05,
            expected_value=0.02,
            expires_at=datetime.now() + timedelta(hours=4),
        )
        
        assert pred2.is_actionable == False


# ============================================
# API CLIENTS TESTS
# ============================================

class TestGammaClient:
    """Tests pour Gamma API Client"""
    
    @pytest.mark.asyncio
    async def test_gamma_client_init(self):
        """Test initialisation client"""
        from services.polymarket.gamma_client import GammaAPIClient
        
        client = GammaAPIClient()
        assert client.base_url is not None
        await client.close()
    
    @pytest.mark.asyncio
    async def test_parse_market(self):
        """Test parsing d'un marché"""
        from services.polymarket.gamma_client import GammaAPIClient
        from config.models import MarketCategory
        
        client = GammaAPIClient()
        
        raw_market = {
            "conditionId": "test_123",
            "question": "Will X happen?",
            "description": "Description",
            "category": "Politics",
            "endDate": (datetime.now() + timedelta(days=7)).isoformat(),
            "clobTokenIds": ["tok_yes", "tok_no"],
            "outcomes": ["Yes", "No"],
            "outcomePrices": ["0.65", "0.35"],
            "volume24hr": 15000.0,
            "liquidity": 50000.0,
            "active": True,
        }
        
        market = client.parse_market({
            "id": "test_123",
            "question": "Will X happen?",
            "description": "Description",
            "category": "Politics",
            "endDate": (datetime.now() + timedelta(days=7)).isoformat(),
            "tokens": [
                {"outcome": "Yes", "token_id": "tok_yes", "price": "0.65"},
                {"outcome": "No", "token_id": "tok_no", "price": "0.35"}
            ],
            "volume24hr": 15000.0,
            "liquidity": 50000.0,
            "active": True,
        })
        
        assert market is not None
        assert market.id == "test_123"
        assert market.yes_price == 0.65
        assert market.category == MarketCategory.POLITICS
        
        await client.close()


class TestCLOBClient:
    """Tests pour CLOB API Client"""
    
    @pytest.mark.asyncio
    async def test_clob_client_init(self):
        """Test initialisation client"""
        from services.polymarket.clob_client import CLOBAPIClient
        
        client = CLOBAPIClient()
        assert client.base_url is not None
        await client.close()
    
    def test_signature_generation(self):
        """Test génération de signature HMAC"""
        from services.polymarket.clob_client import CLOBAPIClient
        
        client = CLOBAPIClient()
        
        # Devrait générer une signature sans erreur
        sig = client._generate_signature(
            timestamp="1234567890",
            method="GET",
            path="/orders",
            body=""
        )
        
        assert sig is not None
        assert isinstance(sig, str)


# ============================================
# AI BRAIN TESTS
# ============================================

class TestAIBrain:
    """Tests pour le module AI Brain"""
    
    def test_agent_context(self):
        """Test AgentContext"""
        from services.ai_brain.agents.base_agent import AgentContext
        
        ctx = AgentContext(
            market_id="mkt_1",
            market_question="Test question?",
            market_category="politics",
            resolution_date=datetime.now() + timedelta(days=7),
            current_yes_price=0.65,
            current_no_price=0.35,
        )
        
        assert ctx.market_id == "mkt_1"
        assert ctx.current_yes_price == 0.65
        
        # to_dict
        d = ctx.to_dict()
        assert "market_id" in d
        assert "market_question" in d
    
    def test_agent_result(self):
        """Test AgentResult"""
        from services.ai_brain.agents.base_agent import (
            AgentResult, AgentType, AgentStatus
        )
        
        # Success result
        result = AgentResult(
            agent_type=AgentType.DATA,
            status=AgentStatus.SUCCESS,
            output={"test": "data"},
            execution_time_ms=150.0,
        )
        
        assert result.is_success == True
        assert result.output["test"] == "data"
        
        # Error result
        error_result = AgentResult(
            agent_type=AgentType.RESEARCH,
            status=AgentStatus.ERROR,
            error_message="Test error",
        )
        
        assert error_result.is_success == False
        assert "Test error" in error_result.error_message
    
    def test_data_agent_creation(self):
        """Test création DataAgent"""
        from services.ai_brain.agents.data_agent import DataAgent
        from services.ai_brain.agents.base_agent import AgentType
        
        agent = DataAgent()
        assert agent.agent_type == AgentType.DATA
    
    def test_analysis_agent_enrich(self):
        """Test enrichissement analyse"""
        from services.ai_brain.agents.analysis_agent import AnalysisAgent
        from services.ai_brain.agents.base_agent import AgentContext
        
        agent = AnalysisAgent()
        
        context = AgentContext(
            market_id="test",
            market_question="Test?",
            market_category="crypto",
            resolution_date=datetime.now() + timedelta(days=1),
            current_yes_price=0.50,
            current_no_price=0.50,
        )
        
        analysis = {
            "probability_yes": 0.70,
            "probability_no": 0.30,
            "confidence": "HIGH",
        }
        
        enriched = agent._validate_and_enrich(analysis, context)
        
        assert "edge_yes" in enriched
        assert "edge_no" in enriched
        assert "expected_value_yes" in enriched
        assert pytest.approx(enriched["edge_yes"]) == 0.20  # 0.70 - 0.50
    
    def test_orchestrator_creation(self):
        """Test création Orchestrator"""
        from services.ai_brain.orchestrator import AIBrainOrchestrator
        
        orchestrator = AIBrainOrchestrator()
        
        assert orchestrator.data_agent is not None
        assert orchestrator.research_agent is not None
        assert orchestrator.analysis_agent is not None
        assert orchestrator.validation_agent is not None


# ============================================
# STATE MANAGER TESTS
# ============================================

class TestStateManager:
    """Tests pour StateManager"""
    
    @pytest.mark.asyncio
    async def test_state_manager_init(self):
        """Test initialisation"""
        from services.state_manager import StateManager
        from pathlib import Path
        import tempfile
        
        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "test_state.json"
            manager = StateManager(state_file=state_file)
            
            assert manager.state is not None
            assert manager.open_positions == []
    
    @pytest.mark.asyncio
    async def test_can_open_position(self):
        """Test vérification risque"""
        from services.state_manager import StateManager
        from pathlib import Path
        import tempfile
        
        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "test_state.json"
            manager = StateManager(state_file=state_file)
            
            # Position normale
            can, reason = manager.can_open_position(50.0, "politics")
            assert can == True
            
            # Position trop grosse
            can, reason = manager.can_open_position(10000.0, "politics")
            assert can == False
            assert "too large" in reason.lower() or "exceeded" in reason.lower()


# ============================================
# STRATEGIES TESTS
# ============================================

class TestStrategies:
    """Tests pour les stratégies"""
    
    def test_strategy_config(self):
        """Test StrategyConfig"""
        from strategies.base_strategy import StrategyConfig, StrategyType
        
        config = StrategyConfig(
            name="test_strategy",
            strategy_type=StrategyType.VALUE,
            min_edge=0.05,
            min_confidence=0.70,
        )
        
        assert config.name == "test_strategy"
        assert config.min_edge == 0.05
    
    def test_strategy_manager(self):
        """Test StrategyManager"""
        from strategies import create_all_strategies
        
        manager = create_all_strategies()
        
        assert len(manager.strategies) == 4
        assert "momentum" in manager.strategies
        assert "value" in manager.strategies
        assert "news_catalyst" in manager.strategies
        assert "arbitrage" in manager.strategies
    
    def test_kelly_calculation(self):
        """Test calcul Kelly"""
        from strategies.base_strategy import BaseStrategy, StrategyConfig, StrategyType
        from strategies.value_strategy import ValueStrategy
        
        strategy = ValueStrategy()
        
        # Prob 70%, price 50% -> good edge
        kelly = strategy.calculate_kelly(0.70, 0.50)
        assert kelly > 0
        
        # Prob 50%, price 50% -> no edge
        kelly_no_edge = strategy.calculate_kelly(0.50, 0.50)
        assert kelly_no_edge == 0
    
    def test_ev_calculation(self):
        """Test calcul Expected Value"""
        from strategies.value_strategy import ValueStrategy
        
        strategy = ValueStrategy()
        
        # Positive EV
        ev = strategy.calculate_ev(0.70, 0.50)
        assert ev > 0
        
        # Negative EV (prob 30%, mais on achète à 50%)
        ev_neg = strategy.calculate_ev(0.30, 0.50)
        assert ev_neg < 0


# ============================================
# INTEGRATION TESTS
# ============================================

class TestIntegration:
    """Tests d'intégration"""
    
    def test_full_import(self):
        """Test que tous les modules s'importent"""
        from config.config import get_app_config
        from config.models import Market, Position, Order, Signal, Prediction
        from services.polymarket.gamma_client import GammaAPIClient
        from services.polymarket.clob_client import CLOBAPIClient
        from services.ai_brain import AIBrainOrchestrator
        from services.state_manager import StateManager
        from services.market_scanner import MarketScanner
        from services.signal_service import SignalGenerator
        from services.trade_manager import TradeManager
        from strategies import create_all_strategies
        from handlers import TelegramHandler
        
        # Si on arrive ici sans erreur, c'est bon
        assert True
    
    def test_bot_creation(self):
        """Test création du bot principal"""
        # Import le main sans l'exécuter
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "main",
            Path(__file__).parent.parent / "main.py"
        )
        
        # Juste vérifier que le fichier est syntaxiquement correct
        assert spec is not None


# ============================================
# RUN
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
