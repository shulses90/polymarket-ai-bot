import asyncio
import time
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext


async def benchmark_data_agent():
    agent = DataAgent()

    # Mock the fetchers to simulate network latency
    async def mock_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)  # 100ms latency
        return {"status": "ok", "data": "simulated"}

    agent._fetch_polling_data = mock_fetch
    agent._fetch_crypto_data = mock_fetch
    agent._fetch_sports_data = mock_fetch
    agent._fetch_news_data = mock_fetch
    agent._fetch_social_data = mock_fetch

    context = AgentContext(
        market_id="test",
        market_question="Will Bitcoin reach 100k?",
        market_category="crypto",
        resolution_date=None,
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    print("Benchmarking DataAgent._collect_from_sources...")
    start_time = time.time()
    await agent._collect_from_sources(
        context=context,
        search_queries=["q1"],
        news_keywords=["k1"],
        social_keywords=["s1"]
    )
    end_time = time.time()

    duration = end_time - start_time
    print(f"Execution duration: {duration:.4f} seconds")
    # Expected sequential: 0.1 * 3 = 0.3s
    # Expected parallel: max(0.1, 0.1, 0.1) = 0.1s

    return duration


if __name__ == "__main__":
    asyncio.run(benchmark_data_agent())
