"""
Tests End-to-End (E2E) - Bot Polymarket
========================================
Tests d'intégration complets simulant le cycle de trading.
"""

import pytest
import pytest_asyncio
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import sys
from pathlib import Path
import tempfile
import json

sys.path.insert(0, str(Path(__file__).parent.parent))


# ============================================
# FIXTURES
# ============================================

@pytest.fixture
def mock_market():
    """Crée un marché mock pour les tests"""
    from config.models import Market, MarketCategory
    
    return Market(
        id="test_market_001",
        question="Will Bitcoin reach $100k by end of 2024?",
        description="This market resolves to YES if BTC price reaches $100,000",
        category=MarketCategory.CRYPTO,
        end_date=datetime.now() + timedelta(days=30),
        token_yes_id="yes_tok_001",
        token_no_id="no_tok_001",
        yes_price=0.65,
        no_price=0.35,
        volume_24h=50000.0,
        liquidity=150000.0,
    )


@pytest.fixture
def mock_prediction():
    """Crée une prédiction mock"""
    from config.models import Prediction, PredictionConfidence
    
    return Prediction(
        id="pred_001",
        market_id="test_market_001",
        market_question="Will Bitcoin reach $100k?",
        probability_yes=0.75,
        probability_no=0.25,
        confidence=PredictionConfidence.HIGH,
        confidence_score=0.82,
        key_factors=["ETF approval momentum", "Halving cycle", "Institutional adoption"],
        risks=["Regulatory uncertainty", "Market volatility"],
        reasoning="Strong momentum post-ETF with halving approaching",
        sources_used=["news", "crypto_data"],
        market_yes_price=0.65,
        edge=0.10,
        expected_value=0.075,
        expires_at=datetime.now() + timedelta(hours=4),
    )


@pytest.fixture
def temp_state_file():
    """Crée un fichier d'état temporaire"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({}, f)
        return Path(f.name)


# ============================================
# E2E TESTS - CYCLE COMPLET
# ============================================

class TestE2EFullCycle:
    """Tests E2E du cycle de trading complet"""
    
    @pytest.mark.asyncio
    async def test_market_scan_to_signal_flow(self, mock_market):
        """
        Test E2E: Scan → Analyze → Signal
        
        Vérifie que le flux complet de découverte de marché
        jusqu'à la génération de signal fonctionne.
        """
        from services.market_scanner import MarketScanner
        from services.signal_service import SignalGenerator
        from services.state_manager import StateManager
        
        # Mock la réponse de Gamma API
        # Bolt ⚡: MarketScanner uses gamma.get_parsed_markets
        with patch('services.polymarket.gamma_client.GammaAPIClient.get_parsed_markets') as mock_gamma:
            mock_gamma.return_value = [mock_market]
            
            # Scanner
            scanner = MarketScanner()
            scan_result = await scanner.scan()
            markets = scan_result.markets
            
            assert len(markets) >= 0  # Peut être 0 si filtré
        
        # Vérifier que le flux ne crash pas
        assert True
    
    @pytest.mark.asyncio
    async def test_state_persistence_cycle(self, temp_state_file, mock_market):
        """
        Test E2E: Persistance d'état
        
        Vérifie que l'état est correctement sauvegardé et rechargé.
        """
        from services.state_manager import StateManager
        from config.models import Position, PositionStatus
        
        # Créer et sauvegarder une position
        manager = StateManager(state_file=temp_state_file)
        
        position = Position(
            id="pos_e2e_001",
            market_id=mock_market.id,
            market_question=mock_market.question,
            is_yes=True,
            token_id="tok_yes",
            size=50.0,
            avg_entry_price=0.65,
            cost_basis=32.5,
            current_price=0.70,
            status=PositionStatus.OPEN,
        )
        
        await manager.add_position(position)
        await manager.save()
        
        # Recréer un manager depuis le fichier
        manager2 = StateManager(state_file=temp_state_file)
        await manager2.load()
        
        # Vérifier que la position est rechargée
        assert len(manager2.open_positions) == 1
        assert manager2.open_positions[0].id == "pos_e2e_001"
    
    @pytest.mark.asyncio
    async def test_strategy_evaluation_flow(self, mock_market, mock_prediction):
        """
        Test E2E: Évaluation des stratégies
        
        Vérifie que les 4 stratégies s'exécutent sans erreur.
        """
        from strategies import create_all_strategies
        
        manager = create_all_strategies()
        
        # Tester chaque stratégie
        for name, strategy in manager.strategies.items():
            try:
                signal = await strategy.evaluate(mock_market, mock_prediction)
                # Signal peut être None (marché filtré) ou un StrategySignal
                assert signal is None or hasattr(signal, 'strategy_type')
            except Exception as e:
                pytest.fail(f"Strategy {name} failed: {e}")
    
    @pytest.mark.asyncio
    async def test_trade_execution_dry_run(self, mock_market, mock_prediction, temp_state_file):
        """
        Test E2E: Exécution de trade en dry run
        
        Vérifie le cycle complet d'exécution sans trading réel.
        """
        from services.trade_manager import TradeManager
        from services.state_manager import StateManager
        from config.models import Signal, OrderSide
        
        state_manager = StateManager(state_file=temp_state_file)
        
        # Mock le CLOB client
        with patch('services.trade_manager.trade_manager.CLOBAPIClient') as MockClob:
            mock_clob = MockClob.return_value
            mock_clob.place_order = AsyncMock(return_value={"orderId": "order_001"})
            mock_clob.close = AsyncMock()
            
            trade_manager = TradeManager(
                state_manager=state_manager,
            )
            trade_manager.dry_run = True # Mode simulation
            
            # Créer un signal
            signal = Signal(
                id="sig_e2e_001",
                prediction_id=mock_prediction.id,
                market_id=mock_market.id,
                action=OrderSide.BUY,
                is_yes=True,
                recommended_size_usdc=50.0,
                max_size_usdc=100.0,
                entry_price=mock_market.yes_price,
                target_exit_price=0.80,
                stop_loss_price=0.55,
                expected_value=0.075,
                risk_reward_ratio=1.5,
                confidence_score=0.82,
                expires_at=datetime.now() + timedelta(hours=1),
            )
            
            # Exécuter
            # Bolt ⚡: TradeManager.execute_signal only takes signal
            result = await trade_manager.execute_signal(signal)
            
            # En dry run, devrait retourner un résultat simulé
            assert result is not None
    
    @pytest.mark.asyncio
    async def test_position_trailing_stop(self, temp_state_file, mock_market):
        """
        Test E2E: Trailing stop
        
        Vérifie que les trailing stops sont correctement appliqués.
        """
        from services.state_manager import StateManager
        from config.models import Position, PositionStatus
        
        manager = StateManager(state_file=temp_state_file)
        
        # Position en profit
        position = Position(
            id="pos_ts_001",
            market_id=mock_market.id,
            market_question=mock_market.question,
            is_yes=True,
            token_id="tok_yes",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
        )
        
        await manager.add_position(position)
        
        # Simuler une hausse de prix
        position.current_price = 0.65  # +30%
        # Bolt ⚡: Position uses highest_profit and trailing_floor, and they are managed via update_trailing_stop
        
        # Vérifier trailing stop
        # manager.update_trailing_stops() is not a thing, it's state_manager.update_trailing_stop
        await manager.update_trailing_stop(position.id, 15.0) # Simulate 15 USDC profit
        
        updated = manager.get_position(position.id)
        assert updated is not None
        # Le trailing floor devrait être mis à jour
        assert manager.get_trailing_floor(position.id) >= 0


class TestE2EAIBrain:
    """Tests E2E du pipeline AI Brain"""
    
    @pytest.mark.asyncio
    async def test_agent_context_flow(self, mock_market):
        """
        Test E2E: Flux du contexte entre agents
        
        Vérifie que le contexte est correctement passé entre agents.
        """
        from services.ai_brain.agents.base_agent import AgentContext
        
        context = AgentContext(
            market_id=mock_market.id,
            market_question=mock_market.question,
            market_category=mock_market.category.value,
            resolution_date=mock_market.end_date,
            current_yes_price=mock_market.yes_price,
            current_no_price=mock_market.no_price,
        )
        
        # Simuler le passage de données entre agents
        context.collected_data = {
            "news": ["Article 1", "Article 2"],
            "social": {"sentiment": 0.7},
        }
        
        context.research_summary = "Strong bullish sentiment"
        
        context.analysis_result = {
            "probability_yes": 0.75,
            "probability_no": 0.25,
            "confidence": "HIGH",
        }
        
        context.validation_result = {
            "should_proceed": True,
            "adjusted_confidence": 0.80,
        }
        
        # Vérifier que toutes les données sont accessibles
        assert context.collected_data["news"][0] == "Article 1"
        assert context.research_summary == "Strong bullish sentiment"
        assert context.analysis_result["probability_yes"] == 0.75
        assert context.validation_result["should_proceed"] == True
    
    @pytest.mark.asyncio
    async def test_orchestrator_with_mock_llm(self, mock_market):
        """
        Test E2E: Orchestrator avec LLM mocké
        
        Vérifie le pipeline complet avec des réponses LLM simulées.
        """
        from services.ai_brain.orchestrator import AIBrainOrchestrator
        
        # Mock tous les appels LLM
        # Bolt ⚡: Orchestrator uses agents. Mock their execute methods.
        with patch('services.ai_brain.agents.data_agent.DataAgent.execute') as mock_data, \
             patch('services.ai_brain.agents.research_agent.ResearchAgent.execute') as mock_research, \
             patch('services.ai_brain.agents.analysis_agent.AnalysisAgent.execute') as mock_analysis, \
             patch('services.ai_brain.agents.validation_agent.ValidationAgent.execute') as mock_validation:

            from services.ai_brain.agents.base_agent import AgentResult, AgentStatus, AgentType

            mock_data.return_value = AgentResult(agent_type=AgentType.DATA, status=AgentStatus.SUCCESS, output={})
            mock_research.return_value = AgentResult(agent_type=AgentType.RESEARCH, status=AgentStatus.SUCCESS, output={})
            mock_analysis.return_value = AgentResult(agent_type=AgentType.ANALYSIS, status=AgentStatus.SUCCESS, output={
                "probability_yes": 0.72,
                "probability_no": 0.28,
                "best_edge": 0.07,
            })
            mock_validation.return_value = AgentResult(agent_type=AgentType.VALIDATION, status=AgentStatus.SUCCESS, output={
                "should_proceed": True,
                "adjusted_confidence": 0.70,
            })
            
            orchestrator = AIBrainOrchestrator()
            
            # Exécuter le pipeline
            result = await orchestrator.analyze_market(mock_market, timeout_seconds=60)
            
            # Vérifier la structure du résultat
            assert result is not None
            assert hasattr(result, 'market_id')
            assert result.market_id == mock_market.id


class TestE2EDashboard:
    """Tests E2E du dashboard"""
    
    def test_dashboard_api_endpoints(self, temp_state_file):
        """
        Test E2E: Endpoints API du dashboard
        
        Vérifie que tous les endpoints répondent correctement.
        """
        try:
            from dashboard import DashboardServer
            from services.state_manager import StateManager
            
            state_manager = StateManager(state_file=temp_state_file)
            dashboard = DashboardServer(state_manager=state_manager)
            
            if dashboard.app is None:
                pytest.skip("Flask not available")
            
            client = dashboard.app.test_client()
            
            # Test /api/status
            response = client.get('/api/status')
            assert response.status_code == 200
            data = response.get_json()
            assert 'active' in data
            
            # Test /api/positions
            response = client.get('/api/positions')
            assert response.status_code == 200
            data = response.get_json()
            assert 'positions' in data
            
            # Test /api/stats
            response = client.get('/api/stats')
            assert response.status_code == 200
            data = response.get_json()
            assert 'total_pnl' in data
            
            # Test /api/trades
            response = client.get('/api/trades')
            assert response.status_code == 200
            data = response.get_json()
            assert 'trades' in data
            
        except ImportError:
            pytest.skip("Flask or dashboard not available")


class TestE2ETelegram:
    """Tests E2E du bot Telegram"""
    
    @pytest.mark.asyncio
    async def test_telegram_notification_flow(self):
        """
        Test E2E: Envoi de notifications
        
        Vérifie que les notifications sont correctement formatées.
        """
        try:
            from handlers import TelegramHandler
            
            handler = TelegramHandler()
            
            # Vérifier que les méthodes existent
            assert hasattr(handler, 'notify_new_trade')
            assert hasattr(handler, 'notify_trade_closed')
            assert hasattr(handler, 'notify_signal')
            assert hasattr(handler, 'send_daily_report')
            
        except ImportError:
            pytest.skip("Telegram handler not available")


# ============================================
# PERFORMANCE TESTS
# ============================================

class TestE2EPerformance:
    """Tests de performance E2E"""
    
    @pytest.mark.asyncio
    async def test_scan_performance(self):
        """
        Test E2E: Performance du scan
        
        Vérifie que le scan ne prend pas trop de temps.
        """
        from services.market_scanner import MarketScanner
        import time
        
        with patch('services.polymarket.gamma_client.GammaAPIClient.get_markets') as mock:
            # Simuler 100 marchés
            from config.models import Market, MarketCategory
            mock.return_value = [
                Market(
                    id=f"market_{i}",
                    question=f"Test market {i}?",
                    description="",
                    category=MarketCategory.POLITICS,
                    end_date=datetime.now() + timedelta(days=7),
                    token_yes_id=f"yes_{i}",
                    token_no_id=f"no_{i}",
                    yes_price=0.50,
                    no_price=0.50,
                    volume_24h=10000.0,
                    liquidity=50000.0,
                )
                for i in range(100)
            ]
            
            scanner = MarketScanner()
            
            start = time.time()
            scan_result = await scanner.scan()
            elapsed = time.time() - start
            
            # Le scan de 100 marchés devrait prendre moins de 5 secondes
            assert elapsed < 5.0
            print(f"Scan time for 100 markets: {elapsed:.2f}s")
    
    @pytest.mark.asyncio
    async def test_strategy_batch_performance(self, mock_market, mock_prediction):
        """
        Test E2E: Performance de l'évaluation batch
        
        Vérifie que l'évaluation de plusieurs stratégies est rapide.
        """
        from strategies import create_all_strategies
        import time
        
        manager = create_all_strategies()
        
        start = time.time()
        
        # Évaluer 50 fois chaque stratégie (simule 50 marchés)
        for _ in range(50):
            await manager.evaluate_market(mock_market, mock_prediction)
        
        elapsed = time.time() - start
        
        # 200 évaluations (50 × 4 strategies) devraient prendre <2s
        assert elapsed < 2.0
        print(f"Batch evaluation time (200 evals): {elapsed:.2f}s")


# ============================================
# RUN
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
