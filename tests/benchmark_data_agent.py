import asyncio
import time
from datetime import datetime

# Setup paths
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_collection(latency=0.1):
    print(f"--- Benchmarking DataAgent._collect_from_sources ---")
    print(f"Simulated API latency: {latency}s per source")

    agent = DataAgent()

    # Mock all fetchers with latency
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(latency)
        return {"status": "mocked"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    context = AgentContext(
        market_id="test_mkt",
        market_question="Is this a test?",
        market_category="politics", # Will trigger _fetch_polling_data + news + social = 3 sources
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5
    )

    start_time = time.perf_counter()
    result = await agent._collect_from_sources(
        context=context,
        search_queries=["test"],
        news_keywords=["test"],
        social_keywords=["test"]
    )
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Data collection took {duration:.4f} seconds")
    print(f"Sources fetched: {len(result['sources'])}")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
