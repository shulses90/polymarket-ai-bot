
import asyncio
import time
from typing import Dict, Any, List
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
import os
import sys

# Add current directory to path to import modules correctly
sys.path.append(os.getcwd())

from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext

async def benchmark_data_agent():
    # Setup context
    context = AgentContext(
        market_id="test_market",
        market_question="Will Bitcoin reach $100k in 2024?",
        market_category="crypto",
        resolution_date=datetime.now(),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="req_bench"
    )

    # Initialize agent
    agent = DataAgent()

    # Mock the fetchers to simulate latency
    LATENCY = 0.1

    async def mock_fetch(*args, **kwargs):
        await asyncio.sleep(LATENCY)
        return {"status": "simulated", "data": "some data"}

    agent._fetch_polling_data = mock_fetch
    agent._fetch_crypto_data = mock_fetch
    agent._fetch_sports_data = mock_fetch
    agent._fetch_news_data = mock_fetch
    agent._fetch_social_data = mock_fetch

    print(f"Benchmarking DataAgent._collect_from_sources with {LATENCY}s simulated latency per source...")

    start_time = time.perf_counter()
    results = await agent._collect_from_sources(
        context=context,
        search_queries=["query1"],
        news_keywords=["news1"],
        social_keywords=["social1"]
    )
    end_time = time.perf_counter()

    total_time = end_time - start_time
    print(f"Total collection time: {total_time:.4f}s")

    # In crypto category, it should fetch: crypto + news + social = 3 sources
    # Sequential time would be ~0.3s
    # Parallel time should be ~0.1s

    expected_sequential = LATENCY * 3
    improvement = (expected_sequential - total_time) / expected_sequential * 100

    print(f"Expected sequential time: ~{expected_sequential:.2f}s")
    print(f"Performance improvement: {improvement:.1f}%")

    assert total_time < expected_sequential, "Parallel execution should be faster than sequential"
    assert "onchain" in results["sources"]
    assert "news" in results["sources"]
    assert "social" in results["sources"]
    print("Verification successful!")

if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
