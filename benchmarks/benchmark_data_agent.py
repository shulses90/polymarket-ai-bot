
import asyncio
import time
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_collection():
    agent = DataAgent()

    # Mock context
    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k by 2025?",
        market_category="crypto",
        resolution_date=datetime(2025, 1, 1),
        current_yes_price=0.5,
        current_no_price=0.5
    )

    # Simulated latency per source
    LATENCY = 0.1 # 100ms

    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(LATENCY)
        return {"status": "success", "data": "mocked data"}

    # Mock the fetch methods
    agent._fetch_polling_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_crypto_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_sports_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_news_data = AsyncMock(side_effect=mocked_fetch)
    agent._fetch_social_data = AsyncMock(side_effect=mocked_fetch)

    print("Benchmarking sequential data collection...")
    start_time = time.time()

    # We call _collect_from_sources directly to measure its internal timing
    await agent._collect_from_sources(
        context=context,
        search_queries=["query1"],
        news_keywords=["news1"],
        social_keywords=["social1"]
    )

    end_time = time.time()
    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    # Expected sequential time for 'crypto':
    # 1. _fetch_crypto_data (100ms)
    # 2. _fetch_news_data (100ms)
    # 3. _fetch_social_data (100ms)
    # Total: ~300ms

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
