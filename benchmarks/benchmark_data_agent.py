"""
Benchmark for DataAgent._collect_from_sources
"""
import asyncio
import time
import sys
from pathlib import Path

# Add root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.ai_brain.agents.data_agent import DataAgent
from services.ai_brain.agents.base_agent import AgentContext
from datetime import datetime, timedelta

class SlowDataAgent(DataAgent):
    async def _fetch_news_data(self, keywords, market_question):
        await asyncio.sleep(0.1)
        return {"status": "ok"}

    async def _fetch_social_data(self, keywords, market_question):
        await asyncio.sleep(0.1)
        return {"status": "ok"}

    async def _fetch_crypto_data(self, context):
        await asyncio.sleep(0.1)
        return {"status": "ok"}

async def run_benchmark():
    agent = SlowDataAgent()
    context = AgentContext(
        market_id="test",
        market_question="Test?",
        market_category="crypto",
        resolution_date=datetime.now() + timedelta(days=1),
        current_yes_price=0.5,
        current_no_price=0.5,
    )

    print("Benchmarking DataAgent collection...")
    start = time.perf_counter()
    await agent._collect_from_sources(context, [], [], [])
    end = time.perf_counter()

    duration = end - start
    print(f"Total time: {duration:.4f}s")

    if duration >= 0.3: # 3 sources * 0.1s
        print("CONFIRMED: Sequential execution detected (>= 0.3s)")
    else:
        print("Parallel execution detected (< 0.3s)")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
