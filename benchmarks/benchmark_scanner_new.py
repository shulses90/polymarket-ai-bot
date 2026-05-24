import asyncio
import time
from datetime import datetime, timedelta
from typing import List
from services.market_scanner.scanner import MarketScanner
from config.models import Market, MarketCategory
from unittest.mock import MagicMock

def generate_mock_markets(count: int) -> List[Market]:
    markets = []
    for i in range(count):
        markets.append(Market(
            id=f"m_{i}",
            question=f"Question {i}?",
            description=f"Description {i}",
            category=MarketCategory.POLITICS if i % 2 == 0 else MarketCategory.CRYPTO,
            end_date=datetime.now() + timedelta(days=7),
            token_yes_id=f"yes_{i}",
            token_no_id=f"no_{i}",
            yes_price=0.5,
            no_price=0.5,
            volume_24h=5000,
            liquidity=10000,
            is_active=True
        ))
    return markets

async def run_benchmark():
    scanner = MarketScanner()
    # Mock config to avoid loading from env/files
    scanner.trading_config = MagicMock()
    scanner.trading_config.ACTIVE_CATEGORIES = ["politics", "crypto"]

    markets = generate_mock_markets(1000)

    # Measure _apply_filters
    start = time.perf_counter()
    for _ in range(100):
        scanner._apply_filters(markets, None, 1000, 1000)
    end = time.perf_counter()
    print(f"Avg _apply_filters time (1000 markets): {(end - start) / 100 * 1000:.4f}ms")

    # Measure _score_markets
    start = time.perf_counter()
    for _ in range(100):
        scanner._score_markets(markets)
    end = time.perf_counter()
    print(f"Avg _score_markets time (1000 markets): {(end - start) / 100 * 1000:.4f}ms")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
