
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = AsyncMock()
    state = MagicMock()

    # Configure mocks
    clob.get_midpoint.side_effect = [0.6, 0.7, 0.8]

    pos1 = Position(id="p1", market_id="m1", market_question="Q1", is_yes=True, token_id="t1",
                    size=100.0, avg_entry_price=0.5, cost_basis=50.0, current_price=0.5, status=PositionStatus.OPEN)
    pos2 = Position(id="p2", market_id="m2", market_question="Q2", is_yes=True, token_id="t2",
                    size=100.0, avg_entry_price=0.5, cost_basis=50.0, current_price=0.5, status=PositionStatus.OPEN)

    state.open_positions = [pos1, pos2]
    state.get_trailing_floor.return_value = -100.0 # No stop loss
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Run
    result = await tm.check_and_update_positions()

    # Assert
    assert result["checked"] == 2
    assert result["closed"] == 0
    assert clob.get_midpoint.call_count == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.7
    assert state.update_position.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_stop_loss():
    # Mock dependencies
    clob = AsyncMock()
    state = MagicMock()

    # Configure mocks
    clob.get_midpoint.return_value = 0.4 # Price dropped
    clob.sell_position = AsyncMock() # Mock sell_position to avoid errors

    pos = Position(id="p1", market_id="m1", market_question="Q1", is_yes=True, token_id="t1",
                   size=100.0, avg_entry_price=0.5, cost_basis=50.0, current_price=0.5, status=PositionStatus.OPEN)

    state.open_positions = [pos]
    state.get_trailing_floor.return_value = 0.0 # Stop loss at 0 profit
    state.update_position = AsyncMock()
    state.close_position = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Run
    result = await tm.check_and_update_positions()

    # Assert
    assert result["checked"] == 1
    assert result["closed"] == 1
    assert pos.unrealized_pnl == (0.4 - 0.5) * 100.0 # -10.0
    state.close_position.assert_called_once()
