
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = MagicMock()
    # Mock get_midpoint to return different values with some delay
    async def mock_get_midpoint(token_id):
        await asyncio.sleep(0.05)
        return float(token_id.split('_')[1]) / 100.0

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()

    # Create positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(5)
    ]

    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-1.0)
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # Verify prices were updated correctly
    for i, pos in enumerate(positions):
        assert pos.current_price == i / 100.0

    # Verify it was called for all positions
    assert clob.get_midpoint.call_count == 5
    assert state.update_position.call_count == 5

@pytest.mark.asyncio
async def test_check_and_update_positions_handles_errors():
    clob = MagicMock()

    async def mock_get_midpoint(token_id):
        if token_id == "token_fail":
            raise Exception("API Error")
        return 0.6

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()
    pos_ok = Position(
        id="pos_ok", market_id="m1", market_question="Q1", is_yes=True,
        token_id="token_ok", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="test", signal_id="s1"
    )
    pos_fail = Position(
        id="pos_fail", market_id="m2", market_question="Q2", is_yes=True,
        token_id="token_fail", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="test", signal_id="s1"
    )

    state.open_positions = [pos_ok, pos_fail]
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-1.0)
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # pos_ok should be updated
    assert pos_ok.current_price == 0.6
    # pos_fail should remain unchanged
    assert pos_fail.current_price == 0.5

    assert state.update_position.call_count == 2
