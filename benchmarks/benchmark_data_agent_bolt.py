import asyncio
import time
from typing import List, Dict, Any
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock

# Mocking parts of the system to run benchmark without full dependencies
import sys
from types import ModuleType

# Create dummy modules for missing dependencies if needed
def mock_module(name):
    m = ModuleType(name)
    sys.modules[name] = m
    return m

# Assuming we can import the agent
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    print("--- DataAgent Benchmark ---")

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

    # Measure current sequential performance
    print(f"Measuring sequential performance (simulated {delay}s delay per source)...")
    start_time = time.perf_counter()
    result = await agent._collect_from_sources(context, [], [], [])
    end_time = time.perf_counter()

    sequential_time = end_time - start_time
    print(f"Sequential time: {sequential_time:.4f}s")

    # Now we'll implement the parallel version in the agent and re-measure
    # But first, let's just show what it WOULD be with gather

    async def parallel_collect_mock(context, search_queries, news_keywords, social_keywords):
        tasks = []
        category = context.market_category.lower()

        # We need to keep track of which result goes where
        # A more robust way than just index if they are conditional

        fetch_tasks = {}

        if category == "politics":
            fetch_tasks["polling"] = agent._fetch_polling_data(context)
        elif category == "crypto":
            fetch_tasks["onchain"] = agent._fetch_crypto_data(context)
        elif category == "sports":
            fetch_tasks["sports"] = agent._fetch_sports_data(context)

        fetch_tasks["news"] = agent._fetch_news_data(news_keywords, context.market_question)
        fetch_tasks["social"] = agent._fetch_social_data(social_keywords, context.market_question)

        keys = list(fetch_tasks.keys())
        results = await asyncio.gather(*fetch_tasks.values())

        sources = dict(zip(keys, results))

        return {
            "search_queries_used": search_queries,
            "news_keywords_used": news_keywords,
            "social_keywords_used": social_keywords,
            "sources": sources,
            "collected_at": datetime.now().isoformat(),
        }

    print(f"Measuring parallel performance (simulated {delay}s delay)...")
    start_time = time.perf_counter()
    result_parallel = await parallel_collect_mock(context, [], [], [])
    end_time = time.perf_counter()

    parallel_time = end_time - start_time
    print(f"Parallel time: {parallel_time:.4f}s")

    improvement = (sequential_time - parallel_time) / sequential_time * 100
    print(f"Improvement: {improvement:.2f}%")

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
