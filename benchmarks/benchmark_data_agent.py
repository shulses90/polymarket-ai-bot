
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_collection():
    agent = DataAgent()

    # Mock context
    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=None,
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    # Mock fetchers with simulated network latency (100ms each)
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "success", "data": "simulated"}

    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    print("Benchmarking DataAgent._collect_from_sources...")
    start_time = time.time()

    # Call the parallelized method
    results = await agent._collect_from_sources(
        context=context,
        search_queries=["q1"],
        news_keywords=["k1"],
        social_keywords=["s1"]
    )

    end_time = time.time()
    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    print(f"Sources collected: {list(results['sources'].keys())}")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
