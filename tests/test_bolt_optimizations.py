import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from services.market_scanner.scanner import MarketScanner
from config.models import Position, PositionStatus, Market, MarketCategory
from datetime import datetime, timedelta

@pytest.mark.asyncio
async def test_parallel_position_updates():
    # Setup mock dependencies
    clob = MagicMock()
    # Simulate 100ms latency for get_midpoint
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.6 # Price increased from 0.4
    clob.get_midpoint = mocked_get_midpoint

    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN
        ) for i in range(5)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100 # Never trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    start = asyncio.get_event_loop().time()
    result = await tm.check_and_update_positions()
    end = asyncio.get_event_loop().time()

    assert result["checked"] == 5
    assert result["closed"] == 0
    # Should take ~0.1s because of parallel execution, not ~0.5s
    assert end - start < 0.2

    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == pytest.approx((0.6 - 0.4) * 100)

@pytest.mark.asyncio
async def test_scanner_scoring_optimization():
    scanner = MarketScanner()
    # Mock trading_config.ACTIVE_CATEGORIES
    scanner.trading_config = MagicMock()
    scanner.trading_config.ACTIVE_CATEGORIES = ["politics", "crypto"]

    markets = [
        Market(
            id="m1", question="Q1", description="", category=MarketCategory.POLITICS,
            end_date=datetime.now() + timedelta(days=2), token_yes_id="y1", token_no_id="n1",
            yes_price=0.5, no_price=0.5, volume_24h=10000, liquidity=10000
        ),
        Market(
            id="m2", question="Q2", description="", category=MarketCategory.OTHER,
            end_date=datetime.now() + timedelta(days=2), token_yes_id="y2", token_no_id="n2",
            yes_price=0.5, no_price=0.5, volume_24h=10000, liquidity=10000
        )
    ]

    scored = scanner._score_markets(markets)
    assert len(scored) == 2
    # Politics should have higher score due to bonus
    assert scored[0].id == "m1"
