
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_bolt():
    # Setup mocks
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(side_effect=[0.6, 0.7])

    state_manager = MagicMock()
    positions = [
        Position(
            id="pos_1", market_id="m1", market_question="Q1",
            is_yes=True, token_id="t1", size=100.0,
            avg_entry_price=0.5, cost_basis=50.0, current_price=0.5,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_2", market_id="m2", market_question="Q2",
            is_yes=True, token_id="t2", size=100.0,
            avg_entry_price=0.5, cost_basis=50.0, current_price=0.5,
            status=PositionStatus.OPEN
        )
    ]
    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-10.0)
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.7
    assert positions[0].unrealized_pnl == pytest.approx(10.0) # (0.6 - 0.5) * 100
    assert positions[1].unrealized_pnl == pytest.approx(20.0) # (0.7 - 0.5) * 100

    assert state_manager.update_position.call_count == 2
    assert state_manager.update_trailing_stop.call_count == 2
    assert clob_client.get_midpoint.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_with_exception_bolt():
    # Setup mocks
    clob_client = MagicMock()
    # One succeeds, one fails
    clob_client.get_midpoint = AsyncMock(side_effect=[0.6, Exception("API Error")])

    state_manager = MagicMock()
    positions = [
        Position(
            id="pos_1", market_id="m1", market_question="Q1",
            is_yes=True, token_id="t1", size=100.0,
            avg_entry_price=0.5, cost_basis=50.0, current_price=0.5,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_2", market_id="m2", market_question="Q2",
            is_yes=True, token_id="t2", size=100.0,
            avg_entry_price=0.5, cost_basis=50.0, current_price=0.5,
            status=PositionStatus.OPEN
        )
    ]
    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-10.0)
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.5 # Remained same because of exception

    assert state_manager.update_position.call_count == 2
