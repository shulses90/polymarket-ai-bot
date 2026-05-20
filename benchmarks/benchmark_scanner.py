
import time
from datetime import datetime, timedelta
from typing import List
from config.models import Market, MarketCategory
from services.market_scanner.scanner import MarketScanner
from unittest.mock import MagicMock

def generate_mock_markets(count: int) -> List[Market]:
    markets = []
    for i in range(count):
        markets.append(Market(
            id=f"m_{i}",
            question=f"Question {i}?",
            description=f"Description {i}",
            category=MarketCategory.POLITICS if i % 2 == 0 else MarketCategory.CRYPTO,
            end_date=datetime.now() + timedelta(days=i % 10 + 1),
            token_yes_id=f"token_yes_{i}",
            token_no_id=f"token_no_{i}",
            yes_price=0.1 + (i % 80) / 100,
            no_price=0.9 - (i % 80) / 100,
            volume_24h=1000 * (i % 100),
            liquidity=5000 * (i % 100),
            is_active=True
        ))
    return markets

def benchmark_scanner_methods():
    count = 1000
    markets = generate_mock_markets(count)

    # Mock trading config for active categories
    mock_trading_config = MagicMock()
    mock_trading_config.ACTIVE_CATEGORIES = ["politics", "crypto", "sports"]

    scanner = MarketScanner()
    scanner.trading_config = mock_trading_config

    print(f"Benchmarking scanner methods with {count} markets...")

    # Benchmark _apply_filters
    start = time.perf_counter()
    filtered = scanner._apply_filters(
        markets=markets,
        categories=None,
        min_volume_24h=1000.0,
        min_liquidity=5000.0
    )
    end = time.perf_counter()
    apply_filters_time = (end - start) * 1000
    print(f"_apply_filters: {apply_filters_time:.4f} ms")

    # Benchmark _score_markets
    start = time.perf_counter()
    scored = scanner._score_markets(filtered)
    end = time.perf_counter()
    score_markets_time = (end - start) * 1000
    print(f"_score_markets: {score_markets_time:.4f} ms")

    total_time = apply_filters_time + score_markets_time
    print(f"Total time: {total_time:.4f} ms")

    return total_time

if __name__ == "__main__":
    benchmark_scanner_methods()
