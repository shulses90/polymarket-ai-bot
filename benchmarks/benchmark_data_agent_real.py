import asyncio
import time
from typing import List, Dict, Any
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock

# Assuming we can import the agent
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    print("--- DataAgent Real Benchmark ---")

    agent = DataAgent()

    # Mock the fetcher methods to simulate I/O delay
    delay = 0.1
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(delay)
        return {"status": "mocked", "data": "some data"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k in 2024?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    # Measure REAL performance of the current implementation
    print(f"Measuring real performance (simulated {delay}s delay per source)...")
    start_time = time.perf_counter()
    result = await agent._collect_from_sources(context, [], [], [])
    end_time = time.perf_counter()

    real_time = end_time - start_time
    print(f"Real time: {real_time:.4f}s")

    if real_time < (delay * 2):
        print("SUCCESS: Data collection is parallelized!")
    else:
        print("FAILURE: Data collection appears to be sequential!")

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
