"""
Tests pour le module AI Brain
==============================
"""

import pytest
from unittest.mock import AsyncMock
from datetime import datetime, timedelta

# Imports locaux
from services.ai_brain.agents.base_agent import (
    AgentType, AgentContext, AgentResult, AgentStatus
)
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.research_agent import ResearchAgent
from services.ai_brain.agents.analysis_agent import AnalysisAgent
from services.ai_brain.agents.validation_agent import ValidationAgent
from services.ai_brain.orchestrator import AIBrainOrchestrator
from config.models import Market, MarketCategory


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def sample_context():
    """Contexte de test standard"""
    return AgentContext(
        market_id="test_market_123",
        market_question="Will Bitcoin reach $100k by end of 2024?",
        market_category="crypto",
        resolution_date=datetime.now() + timedelta(days=30),
        current_yes_price=0.65,
        current_no_price=0.35,
        request_id="test_req",
    )


@pytest.fixture
def sample_market():
    """Market de test"""
    return Market(
        id="test_market_123",
        question="Will Bitcoin reach $100k by end of 2024?",
        description="Bitcoin price prediction",
        category=MarketCategory.CRYPTO,
        end_date=datetime.now() + timedelta(days=30),
        token_yes_id="yes_token_123",
        token_no_id="no_token_123",
        yes_price=0.65,
        no_price=0.35,
        volume_24h=50000.0,
        liquidity=100000.0,
    )


@pytest.fixture
def mock_llm_response():
    """Réponse LLM simulée"""
    return {
        "probability_yes": 0.70,
        "probability_no": 0.30,
        "confidence": "MEDIUM",
        "confidence_score": 0.65,
        "key_factors": ["ETF approval", "Market momentum"],
        "risks": ["Regulatory uncertainty"],
        "reasoning": "Based on current trends...",
    }


# ==========================================
# AGENT CONTEXT TESTS
# ==========================================

class TestAgentContext:
    """Tests pour AgentContext"""

    def test_context_creation(self, sample_context):
        """Test création de contexte"""
        assert sample_context.market_id == "test_market_123"
        assert sample_context.current_yes_price == 0.65
        assert sample_context.collected_data == {}

    def test_context_to_dict(self, sample_context):
        """Test conversion en dict"""
        d = sample_context.to_dict()
        assert "market_id" in d
        assert "market_question" in d
        assert d["current_yes_price"] == 0.65


# ==========================================
# AGENT RESULT TESTS
# ==========================================

class TestAgentResult:
    """Tests pour AgentResult"""

    def test_success_result(self):
        """Test résultat de succès"""
        result = AgentResult(
            agent_type=AgentType.DATA,
            status=AgentStatus.SUCCESS,
            output={"data": "test"},
        )
        assert result.is_success
        assert result.error_message == ""

    def test_error_result(self):
        """Test résultat d'erreur"""
        result = AgentResult(
            agent_type=AgentType.DATA,
            status=AgentStatus.ERROR,
            error_message="Test error",
        )
        assert not result.is_success
        assert result.error_message == "Test error"


# ==========================================
# DATA AGENT TESTS
# ==========================================

class TestDataAgent:
    """Tests pour DataAgent"""

    @pytest.mark.asyncio
    async def test_data_agent_creation(self):
        """Test création de DataAgent"""
        agent = DataAgent()
        assert agent.agent_type == AgentType.DATA

    def test_data_agent_prompts(self, sample_context):
        """Test génération des prompts"""
        agent = DataAgent()
        system_prompt = agent.get_system_prompt()
        user_prompt = agent.format_user_prompt(sample_context)

        assert "collecte" in system_prompt.lower() or \
               "collect" in system_prompt.lower()
        assert sample_context.market_question in user_prompt

    @pytest.mark.asyncio
    async def test_data_agent_execute(self, sample_context):
        """Test l'exécution de l'agent de données (parallèle)"""
        agent = DataAgent()

        # Mock LLM
        agent.call_llm = AsyncMock(return_value={
            "search_queries": ["query1"],
            "news_keywords": ["news1"],
            "social_keywords": ["social1"]
        })

        # Mock fetchers
        agent._fetch_crypto_data = AsyncMock(return_value={"data": "crypto"})
        agent._fetch_news_data = AsyncMock(return_value={"data": "news"})
        agent._fetch_social_data = AsyncMock(return_value={"data": "social"})

        result = await agent.execute(sample_context)

        assert result.is_success
        assert "onchain" in result.output["sources"]
        assert "news" in result.output["sources"]
        assert "social" in result.output["sources"]
        assert result.output["sources"]["onchain"]["data"] == "crypto"


# ==========================================
# RESEARCH AGENT TESTS
# ==========================================

class TestResearchAgent:
    """Tests pour ResearchAgent"""

    @pytest.mark.asyncio
    async def test_research_agent_creation(self):
        """Test création de ResearchAgent"""
        agent = ResearchAgent()
        assert agent.agent_type == AgentType.RESEARCH

    def test_format_collected_data(self, sample_context):
        """Test formatage des données collectées"""
        agent = ResearchAgent()

        sample_context.collected_data = {
            "sources": {
                "news": {"status": "ok", "data": "Some news"},
                "social": {"status": "ok", "data": "Some tweets"},
            }
        }

        formatted = agent._format_collected_data(sample_context.collected_data)
        assert "news" in formatted.lower()
        assert "social" in formatted.lower()


# ==========================================
# ANALYSIS AGENT TESTS
# ==========================================

class TestAnalysisAgent:
    """Tests pour AnalysisAgent"""

    def test_validate_and_enrich(self, sample_context, mock_llm_response):
        """Test enrichissement de l'analyse"""
        agent = AnalysisAgent()

        enriched = agent._validate_and_enrich(
            mock_llm_response.copy(),
            sample_context
        )

        # Vérifier les champs ajoutés
        assert "market_yes_price" in enriched
        assert "edge_yes" in enriched
        assert "expected_value_yes" in enriched
        assert "best_edge" in enriched

    def test_probability_normalization(self, sample_context):
        """Test normalisation des probabilités"""
        agent = AnalysisAgent()

        # Probabilités qui ne somment pas à 1
        bad_analysis = {
            "probability_yes": 0.8,
            "probability_no": 0.5,  # Total = 1.3
        }

        normalized = agent._validate_and_enrich(bad_analysis, sample_context)
        total = normalized["probability_yes"] + normalized["probability_no"]
        assert abs(total - 1.0) < 0.01


# ==========================================
# VALIDATION AGENT TESTS
# ==========================================

class TestValidationAgent:
    """Tests pour ValidationAgent"""

    def test_apply_adjustments(self, sample_context):
        """Test application des ajustements"""
        agent = ValidationAgent()

        sample_context.analysis_result = {
            "confidence_score": 0.8,
        }

        validation = {
            "is_valid": True,
            "confidence_adjustment": 0.9,
            "recommendation": "APPROVE",
        }

        adjusted = agent._apply_adjustments(validation, sample_context)

        assert adjusted["original_confidence"] == 0.8
        assert adjusted["adjusted_confidence"] == pytest.approx(0.72)
        assert adjusted["should_proceed"]

    def test_reject_recommendation(self, sample_context):
        """Test rejet par validation"""
        agent = ValidationAgent()

        sample_context.analysis_result = {"confidence_score": 0.5}

        validation = {
            "is_valid": False,
            "confidence_adjustment": 0.5,
            "recommendation": "REJECT",
        }

        adjusted = agent._apply_adjustments(validation, sample_context)
        assert not adjusted["should_proceed"]


# ==========================================
# ORCHESTRATOR TESTS
# ==========================================

class TestOrchestrator:
    """Tests pour AIBrainOrchestrator"""

    def test_orchestrator_creation(self):
        """Test création de l'orchestrator"""
        orchestrator = AIBrainOrchestrator()

        assert orchestrator.data_agent is not None
        assert orchestrator.research_agent is not None
        assert orchestrator.analysis_agent is not None
        assert orchestrator.validation_agent is not None

    def test_build_prediction(self, sample_context, sample_market):
        """Test construction de la prédiction"""
        orchestrator = AIBrainOrchestrator()

        sample_context.collected_data = {"sources": {"news": {}}}
        sample_context.analysis_result = {
            "probability_yes": 0.7,
            "probability_no": 0.3,
            "confidence_score": 0.75,
            "key_factors": ["Factor 1"],
            "risks": ["Risk 1"],
            "reasoning": "Test reasoning",
            "best_edge": 0.05,
            "expected_value_yes": 0.03,
            "expected_value_no": 0.01,
        }
        sample_context.validation_result = {
            "adjusted_confidence": 0.68,
        }

        prediction = orchestrator._build_prediction(
            sample_context, sample_market, "test123"
        )

        assert prediction.probability_yes == 0.7
        assert prediction.confidence_score == 0.68
        assert len(prediction.key_factors) > 0


# ==========================================
# RUN TESTS
# ==========================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
