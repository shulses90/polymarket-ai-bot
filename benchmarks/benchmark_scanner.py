import asyncio
import time
import logging
from typing import List
from datetime import datetime, timedelta
from unittest.mock import MagicMock, AsyncMock

from services.market_scanner.scanner import MarketScanner
from config.models import Market, MarketCategory

# Setup dummy data
def create_mock_market(id_val: int) -> Market:
    return Market(
        id=f"m-{id_val}",
        question=f"Question {id_val}",
        description=f"Description {id_val}",
        category=MarketCategory.POLITICS if id_val % 2 == 0 else MarketCategory.CRYPTO,
        end_date=datetime.now() + timedelta(days=5),
        token_yes_id="yes",
        token_no_id="no",
        yes_price=0.5,
        no_price=0.5,
        volume_24h=5000.0,
        liquidity=10000.0,
        is_active=True
    )

async def run_benchmark():
    # Pre-create markets
    markets = [create_mock_market(i) for i in range(1000)]

    scanner = MarketScanner()
    # Mock trading config
    scanner.trading_config.ACTIVE_CATEGORIES = ["politics", "crypto", "sports"]

    # Measure _score_markets
    start = time.perf_counter()
    for _ in range(100):
        _ = scanner._score_markets(markets)
    end = time.perf_counter()

    avg_time = (end - start) / 100
    print(f"Average time for _score_markets (1000 markets): {avg_time*1000:.4f}ms")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
