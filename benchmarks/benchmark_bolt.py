
import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from services.market_scanner.scanner import MarketScanner
from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext
from config.models import Market, MarketCategory

async def benchmark_scanner():
    print("\n--- Benchmarking MarketScanner ---")
    gamma_client = MagicMock()
    state_manager = MagicMock()
    state_manager.state.analyzed_markets = {}

    # Create 1000 dummy markets
    markets = [
        Market(
            id=f"m_{i}",
            question=f"Question {i}?",
            description=f"Description {i}",
            category=MarketCategory.POLITICS,
            end_date=datetime.now() + timedelta(days=7),
            token_yes_id=f"ty_{i}",
            token_no_id=f"tn_{i}",
            yes_price=0.5,
            no_price=0.5,
            volume_24h=10000,
            liquidity=20000,
            is_active=True
        ) for i in range(1000)
    ]
    gamma_client.get_parsed_markets = AsyncMock(return_value=markets)

    scanner = MarketScanner(gamma_client, state_manager)

    # Warm up
    await scanner.scan(max_markets=10)

    start_time = time.perf_counter()
    for _ in range(10):
        await scanner.scan(max_markets=10)
    end_time = time.perf_counter()

    avg_duration = (end_time - start_time) / 10 * 1000
    print(f"Average scan duration (1000 markets): {avg_duration:.2f} ms")
    return avg_duration

async def benchmark_data_agent():
    print("\n--- Benchmarking DataAgent ---")
    agent = DataAgent()

    # Mock source fetchers with 100ms latency each
    async def mocked_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return {"status": "mocked"}

    agent._fetch_polling_data = mocked_fetch
    agent._fetch_crypto_data = mocked_fetch
    agent._fetch_sports_data = mocked_fetch
    agent._fetch_news_data = mocked_fetch
    agent._fetch_social_data = mocked_fetch

    context = AgentContext(
        market_id="test_m",
        market_question="Test Question?",
        market_category="politics",
        resolution_date=datetime.now() + timedelta(days=7),
        current_yes_price=0.5,
        current_no_price=0.5,
        request_id="test_req"
    )

    start_time = time.perf_counter()
    await agent._collect_from_sources(
        context=context,
        search_queries=["q1"],
        news_keywords=["k1"],
        social_keywords=["s1"]
    )
    end_time = time.perf_counter()

    duration = (end_time - start_time) * 1000
    print(f"Data collection duration: {duration:.2f} ms")
    return duration

async def main():
    await benchmark_scanner()
    await benchmark_data_agent()

if __name__ == "__main__":
    asyncio.run(main())
