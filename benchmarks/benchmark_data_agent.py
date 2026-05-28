
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    agent = DataAgent()

    # Mock LLM call to return queries immediately
    agent.call_llm = AsyncMock(return_value={
        "search_queries": ["query1", "query2"],
        "news_keywords": ["news1"],
        "social_keywords": ["social1"]
    })

    # Mock fetchers to simulate latency
    async def mock_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"data": "simulated"}

    agent._fetch_polling_data = mock_fetch
    agent._fetch_crypto_data = mock_fetch
    agent._fetch_sports_data = mock_fetch
    agent._fetch_news_data = mock_fetch
    agent._fetch_social_data = mock_fetch

    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=None,
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    print("Benchmarking DataAgent._collect_from_sources...")
    start_time = time.time()
    # We call _collect_from_sources directly to isolate it
    await agent._collect_from_sources(
        context,
        ["q1"], ["n1"], ["s1"]
    )
    end_time = time.time()

    print(f"Duration: {end_time - start_time:.4f} seconds")
    return end_time - start_time

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
