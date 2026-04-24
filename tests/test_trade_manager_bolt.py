
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = AsyncMock()
    state = MagicMock()

    # Mock midpoint prices
    clob.get_midpoint.side_effect = [0.6, 0.7]

    # Mock positions
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="t2", size=100, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )

    state.open_positions = [pos1, pos2]
    state.update_position = AsyncMock()
    state.get_trailing_floor.return_value = -100.0
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.7
    assert pos1.unrealized_pnl == (0.6 - 0.5) * 100
    assert pos2.unrealized_pnl == (0.7 - 0.5) * 100

    # Verify parallel calls
    assert clob.get_midpoint.call_count == 2
    clob.get_midpoint.assert_any_call("t1")
    clob.get_midpoint.assert_any_call("t2")

    assert state.update_position.call_count == 2
