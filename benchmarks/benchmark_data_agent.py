
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext
from datetime import datetime

async def benchmark_data_agent():
    agent = DataAgent()

    # Mock the fetcher methods to simulate latency
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "mocked"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    context = AgentContext(
        market_id="test",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test-req"
    )

    print("Benchmarking DataAgent._collect_from_sources...")
    start_time = time.time()
    await agent._collect_from_sources(context, ["query"], ["news"], ["social"])
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
