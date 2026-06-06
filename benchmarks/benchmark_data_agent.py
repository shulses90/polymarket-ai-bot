
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    agent = DataAgent()

    # Mock LLM call to return some queries
    agent.call_llm = AsyncMock(return_value={
        "search_queries": ["query1", "query2"],
        "news_keywords": ["news1"],
        "social_keywords": ["social1"]
    })

    # Mock source fetchers to simulate latency
    async def slow_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "ok", "data": "some data"}

    agent._fetch_polling_data = slow_fetch
    agent._fetch_crypto_data = slow_fetch
    agent._fetch_sports_data = slow_fetch
    agent._fetch_news_data = slow_fetch
    agent._fetch_social_data = slow_fetch

    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=None,
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    print("Benchmarking DataAgent.execute (sequential)...")
    start_time = time.time()
    await agent.execute(context)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    # Expected: ~0.3s (crypto + news + social, each 0.1s)
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
