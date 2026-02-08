"""
Tests pour les clients API Polymarket
=====================================
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

# Imports locaux
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.polymarket.gamma_client import GammaAPIClient
from services.polymarket.clob_client import CLOBAPIClient
from config.models import Market, MarketCategory, OrderSide


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def mock_market_response():
    """Données de marché simulées depuis l'API Gamma"""
    return {
        "id": "test_market_123",
        "condition_id": "test_market_123",
        "question": "Will Bitcoin reach $100k by end of 2024?",
        "description": "Bitcoin price prediction market",
        "category": "crypto",
        "endDate": "2024-12-31T23:59:59Z",
        "active": True,
        "tokens": [
            {"outcome": "Yes", "token_id": "token_yes_123", "price": 0.65},
            {"outcome": "No", "token_id": "token_no_123", "price": 0.35},
        ],
        "volume24hr": 50000.0,
        "volume": 1000000.0,
        "liquidity": 100000.0,
    }


@pytest.fixture
def mock_order_book_response():
    """Carnet d'ordres simulé"""
    return {
        "bids": [
            {"price": "0.64", "size": "1000"},
            {"price": "0.63", "size": "2000"},
        ],
        "asks": [
            {"price": "0.66", "size": "1500"},
            {"price": "0.67", "size": "2500"},
        ]
    }


# ==========================================
# GAMMA API CLIENT TESTS
# ==========================================

class TestGammaAPIClient:
    """Tests pour le client Gamma API"""
    
    def test_parse_market_basic(self, mock_market_response):
        """Test parsing d'un marché basique"""
        client = GammaAPIClient()
        market = client.parse_market(mock_market_response)
        
        assert market.id == "test_market_123"
        assert market.question == "Will Bitcoin reach $100k by end of 2024?"
        assert market.category == MarketCategory.CRYPTO
        assert market.yes_price == 0.65
        assert market.no_price == 0.35
        assert market.token_yes_id == "token_yes_123"
        assert market.token_no_id == "token_no_123"
    
    def test_parse_market_unknown_category(self):
        """Test parsing avec catégorie inconnue"""
        client = GammaAPIClient()
        raw = {
            "id": "test",
            "question": "Test?",
            "description": "",
            "category": "unknown_category",
            "tokens": [],
        }
        market = client.parse_market(raw)
        assert market.category == MarketCategory.OTHER
    
    def test_market_spread_property(self, mock_market_response):
        """Test du calcul du spread"""
        client = GammaAPIClient()
        market = client.parse_market(mock_market_response)
        
        # YES + NO = 0.65 + 0.35 = 1.0, donc spread = 0
        assert market.spread == 0.0
    
    @pytest.mark.asyncio
    async def test_get_markets_mock(self, mock_market_response):
        """Test get_markets avec mock HTTP"""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = [mock_market_response]
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response
            
            client = GammaAPIClient()
            # Note: Le vrai test nécessiterait une meilleure structure de mock


# ==========================================
# CLOB API CLIENT TESTS
# ==========================================

class TestCLOBAPIClient:
    """Tests pour le client CLOB API"""
    
    def test_signature_generation(self):
        """Test de la génération de signature HMAC"""
        client = CLOBAPIClient()
        # Avec des clés vides, on teste juste que la fonction ne crash pas
        # Un vrai test nécessiterait des clés valides
        
        # Signature devrait être une string base64
        # Note: Cela échouera sans vraies clés configurées
        pass
    
    def test_auth_headers_format(self):
        """Test du format des headers d'authentification"""
        client = CLOBAPIClient()
        
        # Les headers requis
        required_headers = [
            "POLY-API-KEY",
            "POLY-SIGNATURE", 
            "POLY-TIMESTAMP",
            "POLY-PASSPHRASE",
            "Content-Type"
        ]
        
        # Note: Test complet nécessite des clés valides


# ==========================================
# MODELS TESTS
# ==========================================

class TestModels:
    """Tests pour les modèles de données"""
    
    def test_market_time_to_resolution(self):
        """Test du calcul time_to_resolution"""
        from config.models import Market, MarketCategory
        
        market = Market(
            id="test",
            question="Test?",
            description="",
            category=MarketCategory.CRYPTO,
            end_date=datetime.now(),
            token_yes_id="yes",
            token_no_id="no",
            yes_price=0.5,
            no_price=0.5,
        )
        
        # Marché qui expire maintenant => ~0 heures
        assert market.time_to_resolution <= 0.1
    
    def test_position_pnl_calculation(self):
        """Test du calcul de P&L"""
        from config.models import Position, PositionStatus
        
        position = Position(
            id="pos_1",
            market_id="market_1",
            market_question="Test?",
            is_yes=True,
            token_id="token_yes",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,  # 100 tokens * 0.5 = 50 USDC
            current_price=0.7,
            unrealized_pnl=20.0,  # (0.7 - 0.5) * 100 = 20 USDC
        )
        
        # P&L% = 20 / 50 * 100 = 40%
        assert position.pnl_percent == 40.0
        assert position.current_value == 70.0
    
    def test_prediction_actionable(self):
        """Test de la propriété is_actionable"""
        from config.models import Prediction, PredictionConfidence
        
        # Prédiction actionable
        pred_good = Prediction(
            id="p1",
            market_id="m1",
            market_question="Test?",
            probability_yes=0.75,
            probability_no=0.25,
            confidence=PredictionConfidence.HIGH,
            confidence_score=0.85,
            edge=0.10,  # 10% edge
            expected_value=0.05,
        )
        assert pred_good.is_actionable == True
        
        # Prédiction non actionable (low confidence)
        pred_low = Prediction(
            id="p2",
            market_id="m1",
            market_question="Test?",
            probability_yes=0.75,
            probability_no=0.25,
            confidence=PredictionConfidence.LOW,
            confidence_score=0.3,
            edge=0.10,
            expected_value=0.05,
        )
        assert pred_low.is_actionable == False
        
        # Prédiction non actionable (edge trop faible)
        pred_no_edge = Prediction(
            id="p3",
            market_id="m1",
            market_question="Test?",
            probability_yes=0.51,
            probability_no=0.49,
            confidence=PredictionConfidence.HIGH,
            confidence_score=0.85,
            edge=0.01,  # 1% seulement
            expected_value=0.005,
        )
        assert pred_no_edge.is_actionable == False


# ==========================================
# RUN TESTS
# ==========================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
