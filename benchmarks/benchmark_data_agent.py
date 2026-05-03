import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add root to sys.path
sys.path.append(os.getcwd())

from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def slow_fetch(*args, **kwargs):
    await asyncio.sleep(0.1)
    return {"status": "ok"}

async def benchmark_data_agent():
    agent = DataAgent()
    agent._fetch_polling_data = AsyncMock(side_effect=slow_fetch)
    agent._fetch_news_data = AsyncMock(side_effect=slow_fetch)
    agent._fetch_social_data = AsyncMock(side_effect=slow_fetch)

    context = AgentContext(
        market_id="m1", market_question="Q",
        market_category="politics", resolution_date=None,
        current_yes_price=0.5, current_no_price=0.5,
        request_id="test"
    )

    print("Collecting from sources sequentially...")
    start_time = time.perf_counter()
    await agent._collect_from_sources(context, [], [], [])
    end_time = time.perf_counter()
    print(f"Sequential collection time: {end_time - start_time:.4f}s")

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
