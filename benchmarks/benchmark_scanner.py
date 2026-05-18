import time
import random
from datetime import datetime, timedelta
from typing import List, Optional
from dataclasses import dataclass

# Mocking enough to run the benchmark
class MarketCategory:
    POLITICS = "politics"
    CRYPTO = "crypto"
    SPORTS = "sports"
    POP_CULTURE = "pop_culture"
    SCIENCE = "science"
    BUSINESS = "business"
    OTHER = "other"

@dataclass
class Market:
    id: str
    category: str
    end_date: datetime
    volume_24h: float
    liquidity: float
    yes_price: float
    is_active: bool = True

    @property
    def time_to_resolution(self) -> float:
        delta = self.end_date - datetime.now()
        return delta.total_seconds() / 3600

class TradingConfig:
    ACTIVE_CATEGORIES = ["politics", "crypto", "sports"]

class MockScanner:
    def __init__(self):
        self.trading_config = TradingConfig()

    def _apply_filters_original(
        self,
        markets: List[Market],
        categories: Optional[List[str]],
        min_volume_24h: float,
        min_liquidity: float,
    ) -> List[Market]:
        filtered = []
        for m in markets:
            if categories and m.category not in categories:
                continue
            if m.volume_24h < min_volume_24h:
                continue
            if m.liquidity < min_liquidity:
                continue
            if not m.is_active:
                continue
            if m.end_date <= datetime.now():
                continue
            if m.time_to_resolution < 1.0:
                continue
            if m.yes_price < 0.02 or m.yes_price > 0.98:
                continue
            filtered.append(m)
        return filtered

    def _score_markets_original(self, markets: List[Market]) -> List[Market]:
        def score(m: Market) -> float:
            s = 0.0
            s += min(m.volume_24h / 10000, 5.0)
            s += min(m.liquidity / 20000, 3.0)
            uncertainty = 1 - abs(m.yes_price - 0.5) * 2
            s += uncertainty * 3.0
            hours = m.time_to_resolution
            if 24 <= hours <= 168:
                s += 2.0
            elif 6 <= hours < 24:
                s += 1.0
            active_cats = [c for c in self.trading_config.ACTIVE_CATEGORIES]
            if m.category in active_cats:
                s += 1.5
            return s
        return sorted(markets, key=score, reverse=True)

    def _apply_filters_optimized(
        self,
        markets: List[Market],
        categories: Optional[List[str]],
        min_volume_24h: float,
        min_liquidity: float,
    ) -> List[Market]:
        filtered = []
        now = datetime.now()
        for m in markets:
            if categories and m.category not in categories:
                continue
            if m.volume_24h < min_volume_24h:
                continue
            if m.liquidity < min_liquidity:
                continue
            if not m.is_active:
                continue
            if m.end_date <= now:
                continue

            # Optimized time_to_resolution
            hours = (m.end_date - now).total_seconds() / 3600
            if hours < 1.0:
                continue

            if m.yes_price < 0.02 or m.yes_price > 0.98:
                continue
            filtered.append(m)
        return filtered

    def _score_markets_optimized(self, markets: List[Market]) -> List[Market]:
        now = datetime.now()
        active_cats = set(self.trading_config.ACTIVE_CATEGORIES)

        def score(m: Market) -> float:
            s = 0.0
            s += min(m.volume_24h / 10000, 5.0)
            s += min(m.liquidity / 20000, 3.0)
            uncertainty = 1 - abs(m.yes_price - 0.5) * 2
            s += uncertainty * 3.0

            # Optimized time_to_resolution
            hours = (m.end_date - now).total_seconds() / 3600

            if 24 <= hours <= 168:
                s += 2.0
            elif 6 <= hours < 24:
                s += 1.0

            if m.category in active_cats:
                s += 1.5
            return s
        return sorted(markets, key=score, reverse=True)

def generate_mock_markets(count: int) -> List[Market]:
    categories = ["politics", "crypto", "sports", "pop_culture", "science", "business", "other"]
    markets = []
    for i in range(count):
        markets.append(Market(
            id=f"m{i}",
            category=random.choice(categories),
            end_date=datetime.now() + timedelta(days=random.uniform(-1, 10)),
            volume_24h=random.uniform(0, 50000),
            liquidity=random.uniform(0, 50000),
            yes_price=random.uniform(0, 1)
        ))
    return markets

def run_benchmark():
    count = 1000
    markets = generate_mock_markets(count)
    scanner = MockScanner()

    # Warmup
    scanner._apply_filters_original(markets, None, 1000, 5000)
    scanner._apply_filters_optimized(markets, None, 1000, 5000)

    print(f"Benchmarking with {count} markets...")

    # Original Filters
    start = time.time()
    for _ in range(100):
        scanner._apply_filters_original(markets, None, 1000, 5000)
    original_filter_time = (time.time() - start) / 100
    print(f"Original _apply_filters: {original_filter_time*1000:.4f}ms")

    # Optimized Filters
    start = time.time()
    for _ in range(100):
        scanner._apply_filters_optimized(markets, None, 1000, 5000)
    optimized_filter_time = (time.time() - start) / 100
    print(f"Optimized _apply_filters: {optimized_filter_time*1000:.4f}ms")

    filtered_markets = scanner._apply_filters_original(markets, None, 1000, 5000)

    # Original Scoring
    start = time.time()
    for _ in range(100):
        scanner._score_markets_original(filtered_markets)
    original_score_time = (time.time() - start) / 100
    print(f"Original _score_markets: {original_score_time*1000:.4f}ms")

    # Optimized Scoring
    start = time.time()
    for _ in range(100):
        scanner._score_markets_optimized(filtered_markets)
    optimized_score_time = (time.time() - start) / 100
    print(f"Optimized _score_markets: {optimized_score_time*1000:.4f}ms")

if __name__ == "__main__":
    run_benchmark()
