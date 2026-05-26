
import asyncio
import time
from typing import List, Dict, Any
from unittest.mock import MagicMock, AsyncMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext
from datetime import datetime

async def benchmark_data_collection():
    agent = DataAgent()

    # Mock the individual fetcher methods to simulate latency
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(0.1) # 100ms latency
        return {"status": "mocked"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    print("Benchmarking DataAgent._collect_from_sources (sequential)...")
    start_time = time.perf_counter()
    await agent._collect_from_sources(context, [], [], [])
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_collection())
