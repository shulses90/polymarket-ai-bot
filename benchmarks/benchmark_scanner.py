
import time
from datetime import datetime, timedelta
from typing import List
from config.models import Market, MarketCategory
from services.market_scanner.scanner import MarketScanner
from unittest.mock import MagicMock

def generate_mock_markets(count: int) -> List[Market]:
    markets = []
    base_date = datetime.now()
    for i in range(count):
        m = Market(
            id=f"m_{i}",
            question=f"Question {i}?",
            description=f"Description {i}",
            category=MarketCategory.POLITICS if i % 2 == 0 else MarketCategory.CRYPTO,
            end_date=base_date + timedelta(days=i % 10 + 1),
            token_yes_id=f"y_{i}",
            token_no_id=f"n_{i}",
            yes_price=0.5,
            no_price=0.5,
            volume_24h=1000.0 * (i % 50),
            liquidity=5000.0 * (i % 30),
            is_active=True
        )
        markets.append(m)
    return markets

def benchmark():
    scanner = MarketScanner(gamma_client=MagicMock())
    # Mock trading config
    scanner.trading_config.ACTIVE_CATEGORIES = ["politics", "crypto"]

    markets = generate_mock_markets(1000)

    print(f"Benchmarking with {len(markets)} markets...")

    # Measure _apply_filters
    start = time.perf_counter()
    for _ in range(100):
        _ = scanner._apply_filters(markets, categories=None, min_volume_24h=500, min_liquidity=1000)
    end = time.perf_counter()
    print(f"_apply_filters (100 iterations): {(end - start):.4f}s")

    # Measure _score_markets
    start = time.perf_counter()
    for _ in range(100):
        _ = scanner._score_markets(markets)
    end = time.perf_counter()
    print(f"_score_markets (100 iterations): {(end - start):.4f}s")

if __name__ == "__main__":
    benchmark()
