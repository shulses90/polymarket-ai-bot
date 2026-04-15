
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob = MagicMock()
    # Mock midpoint to take some time and return different prices
    async def get_midpoint_mock(token_id):
        await asyncio.sleep(0.01)
        return 0.6 if token_id == "tok_1" else 0.4
    clob.get_midpoint = get_midpoint_mock

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="tok_1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="tok_2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    state.open_positions = [pos1, pos2]
    state.update_position = AsyncMock()
    state.get_trailing_floor.return_value = -100.0 # No closure
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert result["closed"] == 0
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.4
    assert pos1.unrealized_pnl == pytest.approx(10.0)
    assert pos2.unrealized_pnl == pytest.approx(-10.0)

    assert state.update_position.call_count == 2
    assert state.update_trailing_stop.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_handles_errors():
    # Setup mocks
    clob = MagicMock()
    async def get_midpoint_mock(token_id):
        if token_id == "tok_fail":
            raise Exception("API Error")
        return 0.6
    clob.get_midpoint = get_midpoint_mock

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="tok_1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    pos_fail = Position(
        id="pos_fail", market_id="m2", market_question="Q2", is_yes=True,
        token_id="tok_fail", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    state.open_positions = [pos1, pos_fail]
    state.update_position = AsyncMock()
    state.get_trailing_floor.return_value = -100.0
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify: pos1 should be updated, pos_fail should still be checked but price not updated
    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos_fail.current_price == 0.5 # Remained same

    # Both should still try to update state (with old or new price)
    assert state.update_position.call_count == 2
