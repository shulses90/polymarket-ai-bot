
import asyncio
import time
from datetime import datetime, timedelta
from typing import List, Optional
from enum import Enum
from dataclasses import dataclass, field

# Minimal models for benchmarking without external dependencies
class MarketCategory(str, Enum):
    POLITICS = "politics"
    CRYPTO = "crypto"
    SPORTS = "sports"
    OTHER = "other"

@dataclass
class Market:
    id: str
    question: str
    description: str
    category: MarketCategory
    end_date: datetime
    token_yes_id: str
    token_no_id: str
    yes_price: float
    no_price: float
    volume_24h: float = 0.0
    total_volume: float = 0.0
    liquidity: float = 0.0
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)

    def get_time_to_resolution(self, now: Optional[datetime] = None) -> float:
        t = now or datetime.now()
        delta = self.end_date - t
        return delta.total_seconds() / 3600

    @property
    def time_to_resolution(self) -> float:
        return self.get_time_to_resolution()

def create_mock_markets(count: int) -> List[Market]:
    markets = []
    now = datetime.now()
    for i in range(count):
        markets.append(Market(
            id=f"m_{i}",
            question=f"Question {i}",
            description=f"Description {i}",
            category=MarketCategory.POLITICS if i % 2 == 0 else MarketCategory.CRYPTO,
            end_date=now + timedelta(days=7),
            token_yes_id=f"yes_{i}",
            token_no_id=f"no_{i}",
            yes_price=0.5,
            no_price=0.5,
            volume_24h=10000.0,
            total_volume=50000.0,
            liquidity=20000.0,
            is_active=True
        ))
    return markets

# Optimized Scanner Logic
class MarketScanner:
    def __init__(self):
        self.trading_config = MagicMock()
        self.trading_config.ACTIVE_CATEGORIES = ["politics", "crypto"]

    def _apply_filters(
        self,
        markets: List[Market],
        categories: Optional[List[MarketCategory]],
        min_volume_24h: float,
        min_liquidity: float,
        now: Optional[datetime] = None,
    ) -> List[Market]:
        filtered = []
        now = now or datetime.now()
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
            if m.get_time_to_resolution(now) < 1.0:
                continue
            if m.yes_price < 0.02 or m.yes_price > 0.98:
                continue
            filtered.append(m)
        return filtered

    def _score_markets(self, markets: List[Market], now: Optional[datetime] = None) -> List[Market]:
        now = now or datetime.now()
        active_cats = {MarketCategory(c) for c in self.trading_config.ACTIVE_CATEGORIES}
        def score(m: Market) -> float:
            s = 0.0
            s += min(m.volume_24h / 10000, 5.0)
            s += min(m.liquidity / 20000, 3.0)
            uncertainty = 1 - abs(m.yes_price - 0.5) * 2
            s += uncertainty * 3.0
            hours = m.get_time_to_resolution(now)
            if 24 <= hours <= 168:
                s += 2.0
            elif 6 <= hours < 24:
                s += 1.0
            if m.category in active_cats:
                s += 1.5
            return s
        return sorted(markets, key=score, reverse=True)

class MagicMock:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

async def benchmark_scanner():
    count = 1000
    markets = create_mock_markets(count)
    scanner = MarketScanner()
    now = datetime.now()

    print(f"Benchmarking OPTIMIZED scanner with {count} markets...")

    # Measure _apply_filters
    start = time.time()
    for _ in range(100):
        scanner._apply_filters(
            markets=markets,
            categories=None,
            min_volume_24h=1000.0,
            min_liquidity=5000.0,
            now=now
        )
    end = time.time()
    print(f"Average _apply_filters time: {(end - start) / 100 * 1000:.4f} ms")

    # Measure _score_markets
    start = time.time()
    for _ in range(100):
        scanner._score_markets(markets, now=now)
    end = time.time()
    print(f"Average _score_markets time: {(end - start) / 100 * 1000:.4f} ms")

if __name__ == "__main__":
    asyncio.run(benchmark_scanner())
