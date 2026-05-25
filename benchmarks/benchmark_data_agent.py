
import asyncio
import time
from typing import Dict, Any, List
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock

# Mocking the context and base agent to avoid complex imports
class MockContext:
    def __init__(self):
        self.market_id = "test_market"
        self.market_question = "Will Bitcoin hit 100k?"
        self.market_category = "crypto"
        self.collected_data = {}

class MockDataAgent:
    def __init__(self):
        self.logger = MagicMock()

    async def _fetch_polling_data(self, context) -> Dict[str, Any]:
        await asyncio.sleep(0.1)
        return {"data": "polling"}

    async def _fetch_crypto_data(self, context) -> Dict[str, Any]:
        await asyncio.sleep(0.1)
        return {"data": "crypto"}

    async def _fetch_sports_data(self, context) -> Dict[str, Any]:
        await asyncio.sleep(0.1)
        return {"data": "sports"}

    async def _fetch_news_data(self, keywords, question) -> Dict[str, Any]:
        await asyncio.sleep(0.1)
        return {"data": "news"}

    async def _fetch_social_data(self, keywords, question) -> Dict[str, Any]:
        await asyncio.sleep(0.1)
        return {"data": "social"}

    async def _collect_from_sources_sequential(
        self,
        context: MockContext,
        search_queries: List[str],
        news_keywords: List[str],
        social_keywords: List[str],
    ) -> Dict[str, Any]:
        collected = {
            "sources": {},
        }
        category = context.market_category.lower()
        if category == "politics":
            collected["sources"]["polling"] = await self._fetch_polling_data(context)
        elif category == "crypto":
            collected["sources"]["onchain"] = await self._fetch_crypto_data(context)
        elif category == "sports":
            collected["sources"]["sports"] = await self._fetch_sports_data(context)

        collected["sources"]["news"] = await self._fetch_news_data(news_keywords, context.market_question)
        collected["sources"]["social"] = await self._fetch_social_data(social_keywords, context.market_question)
        return collected

    async def _collect_from_sources_parallel(
        self,
        context: MockContext,
        search_queries: List[str],
        news_keywords: List[str],
        social_keywords: List[str],
    ) -> Dict[str, Any]:
        collected = {
            "sources": {},
        }
        category = context.market_category.lower()

        tasks = {}
        if category == "politics":
            tasks["polling"] = self._fetch_polling_data(context)
        elif category == "crypto":
            tasks["onchain"] = self._fetch_crypto_data(context)
        elif category == "sports":
            tasks["sports"] = self._fetch_sports_data(context)

        tasks["news"] = self._fetch_news_data(news_keywords, context.market_question)
        tasks["social"] = self._fetch_social_data(social_keywords, context.market_question)

        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values())

        for key, result in zip(keys, results):
            collected["sources"][key] = result

        return collected

async def main():
    agent = MockDataAgent()
    context = MockContext()

    print("Benchmarking Sequential...")
    start = time.time()
    await agent._collect_from_sources_sequential(context, [], [], [])
    end = time.time()
    print(f"Sequential took: {end - start:.4f}s")

    print("Benchmarking Parallel...")
    start = time.time()
    await agent._collect_from_sources_parallel(context, [], [], [])
    end = time.time()
    print(f"Parallel took: {end - start:.4f}s")

if __name__ == "__main__":
    asyncio.run(main())
