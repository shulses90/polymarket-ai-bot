
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext
from datetime import datetime

async def benchmark_data_collection():
    agent = DataAgent()

    # Mock context
    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5
    )

    # Simulated delay for each fetcher
    delay = 0.1

    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(delay)
        return {"status": "mocked"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    print(f"Benchmarking _collect_from_sources with {delay}s delay per source...")

    start_time = time.time()
    await agent._collect_from_sources(
        context=context,
        search_queries=["q1"],
        news_keywords=["k1"],
        social_keywords=["s1"]
    )
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
