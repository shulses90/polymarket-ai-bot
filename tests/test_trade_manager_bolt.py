
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock CLOB client
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=[0.6, 0.7, 0.8])

    # Mock State manager
    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id="m1",
            market_question="Q1",
            is_yes=True,
            token_id=f"t{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(3)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 3
    assert result["closed"] == 0

    # Verify current prices updated
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.7
    assert positions[2].current_price == 0.8

    # Verify P&L calculations (current - entry) * size
    assert positions[0].unrealized_pnl == pytest.approx(10.0) # (0.6-0.5)*100
    assert positions[1].unrealized_pnl == pytest.approx(20.0) # (0.7-0.5)*100
    assert positions[2].unrealized_pnl == pytest.approx(30.0) # (0.8-0.5)*100

@pytest.mark.asyncio
async def test_check_and_update_positions_with_exceptions():
    # Mock CLOB client where one call fails
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=[0.6, Exception("API Error"), 0.8])

    # Mock State manager
    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id="m1",
            market_question="Q1",
            is_yes=True,
            token_id=f"t{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(3)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # Verify current prices updated (second one should remain 0.5)
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.5
    assert positions[2].current_price == 0.8
