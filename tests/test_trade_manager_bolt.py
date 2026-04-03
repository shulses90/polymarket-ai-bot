
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = MagicMock()
    # Mock get_midpoint to return unique values for each token
    async def mock_get_midpoint(token_id):
        return float(token_id.split('_')[1]) / 10.0

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()

    # Create test positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(1, 4) # Prices 0.1, 0.2, 0.3
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -1.0 # Never trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # Verify prices were updated correctly
    assert positions[0].current_price == 0.1
    assert positions[1].current_price == 0.2
    assert positions[2].current_price == 0.3

    # Verify midpoint was called for each position
    assert clob.get_midpoint.call_count == 3

@pytest.mark.asyncio
async def test_check_and_update_positions_with_errors():
    clob = MagicMock()
    async def mock_get_midpoint(token_id):
        if token_id == "t_error":
            raise Exception("API Error")
        return 0.5

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)
    state = MagicMock()

    positions = [
        Position(id="p1", market_id="m1", market_question="Q1", is_yes=True, token_id="t_ok",
                 size=100.0, avg_entry_price=0.4, cost_basis=40.0, current_price=0.4),
        Position(id="p2", market_id="m2", market_question="Q2", is_yes=True, token_id="t_error",
                 size=100.0, avg_entry_price=0.4, cost_basis=40.0, current_price=0.4)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -1.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Should not raise exception
    await tm.check_and_update_positions()

    # p1 should be updated
    assert positions[0].current_price == 0.5
    # p2 should remain unchanged
    assert positions[1].current_price == 0.4
