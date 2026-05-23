
import asyncio
import time
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    agent = DataAgent()

    # Context
    context = AgentContext(
        market_id="test_m",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    # Mock fetchers with 100ms latency
    async def mock_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "mocked"}

    agent._fetch_crypto_data = mock_fetch
    agent._fetch_news_data = mock_fetch
    agent._fetch_social_data = mock_fetch

    print("Benchmarking DataAgent._collect_from_sources with 100ms latency per source...")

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

    if duration >= 0.3:
        print("Confirmed: Sequential execution (>= 300ms)")
    else:
        print(f"Execution took {duration*1000:.2f}ms")

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
