
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_collection():
    agent = DataAgent()

    # Mock data fetchers to simulate 100ms latency
    async def mock_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "mocked"}

    agent._fetch_polling_data = mock_fetch
    agent._fetch_crypto_data = mock_fetch
    agent._fetch_sports_data = mock_fetch
    agent._fetch_news_data = mock_fetch
    agent._fetch_social_data = mock_fetch

    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k?",
        market_category="crypto",
        resolution_date=None,
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    print(f"Benchmarking _collect_from_sources for category: {context.market_category}...")
    start_time = time.time()
    await agent._collect_from_sources(
        context=context,
        search_queries=["query1"],
        news_keywords=["news"],
        social_keywords=["social"]
    )
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
