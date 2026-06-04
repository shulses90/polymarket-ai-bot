import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from datetime import datetime
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

@pytest.mark.asyncio
async def test_data_agent_execute_parallel():
    """Verifies that DataAgent.execute uses the parallelized _collect_from_sources."""
    agent = DataAgent()

    # Mock call_llm to return search queries
    agent.call_llm = AsyncMock(return_value={
        "search_queries": ["query1"],
        "news_keywords": ["news1"],
        "social_keywords": ["social1"]
    })

    # Mock fetchers with a small delay
    delay = 0.05
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(delay)
        return {"status": "mocked"}

    agent._fetch_polling_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_crypto_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_sports_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_news_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_social_data = AsyncMock(side_effect=mocked_fetch)

    context = AgentContext(
        market_id="test",
        market_question="test?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    start_time = asyncio.get_event_loop().time()
    result = await agent.execute(context)
    end_time = asyncio.get_event_loop().time()

    assert result.is_success
    duration = end_time - start_time

    # It fetches: 1 category source (crypto) + news + social = 3 sources
    # If sequential: 3 * 0.05 = 0.15s
    # If parallel: 1 * 0.05 = 0.05s
    # We check if it's less than 0.12s to be safe
    assert duration < 0.12, f"Execution too slow: {duration:.4f}s"
    assert agent._fetch_crypto_data.called
    assert agent._fetch_news_data.called
    assert agent._fetch_social_data.called
