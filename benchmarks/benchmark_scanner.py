import time
import sys
import os
from datetime import datetime, timedelta

# Mocking parts of the app to run benchmark without full environment if needed
sys.path.append(os.getcwd())

from config.models import Market, MarketCategory
from services.market_scanner.scanner import MarketScanner
from unittest.mock import MagicMock

def benchmark_score_markets():
    scanner = MarketScanner(gamma_client=MagicMock(), state_manager=MagicMock())

    # Create 1000 dummy markets
    markets = []
    for i in range(1000):
        markets.append(Market(
            id=f"m{i}",
            question=f"Question {i}",
            description="Description",
            category=MarketCategory.POLITICS if i % 2 == 0 else MarketCategory.CRYPTO,
            end_date=datetime.now() + timedelta(days=5),
            token_yes_id="yes",
            token_no_id="no",
            yes_price=0.5,
            no_price=0.5,
            volume_24h=10000.0,
            liquidity=20000.0
        ))

    # Warm up
    scanner._score_markets(markets[:10])

    start_time = time.perf_counter()
    for _ in range(100):
        scanner._score_markets(markets)
    end_time = time.perf_counter()

    avg_time = (end_time - start_time) / 100
    print(f"Average time for _score_markets (1000 markets): {avg_time*1000:.4f}ms")

if __name__ == "__main__":
    benchmark_score_markets()
