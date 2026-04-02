
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=[0.5, 0.6])

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="tok1", size=100.0, avg_entry_price=0.4, cost_basis=40.0,
        current_price=0.4, status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="tok2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    state.open_positions = [pos1, pos2]
    state.get_trailing_floor.return_value = -100.0 # No trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    manager = TradeManager(clob_client=clob, state_manager=state)
    manager.dry_run = False

    result = await manager.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify prices were updated
    assert pos1.current_price == 0.5
    assert pos2.current_price == 0.6

    # Verify clob was called for each position
    assert clob.get_midpoint.call_count == 2
    clob.get_midpoint.assert_any_call("tok1")
    clob.get_midpoint.assert_any_call("tok2")

@pytest.mark.asyncio
async def test_check_and_update_positions_exception_handling():
    # Mock dependencies where one call fails
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=[0.5, Exception("API Error")])

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="tok1", size=100.0, avg_entry_price=0.4, cost_basis=40.0,
        current_price=0.4, status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="tok2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    state.open_positions = [pos1, pos2]
    state.get_trailing_floor.return_value = -100.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    manager = TradeManager(clob_client=clob, state_manager=state)
    manager.dry_run = False

    result = await manager.check_and_update_positions()

    assert result["checked"] == 2
    # pos1 should be updated, pos2 should remain with old price
    assert pos1.current_price == 0.5
    assert pos2.current_price == 0.5
