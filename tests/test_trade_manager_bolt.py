import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from config.models import Position, PositionStatus
from services.trade_manager.trade_manager import TradeManager

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob = MagicMock()
    # Mock midpoint to return a new price after a short delay
    clob.get_midpoint = AsyncMock(side_effect=lambda token_id: 0.6)

    state = MagicMock()
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.get_trailing_floor.return_value = -1.0  # No stop loss

    # 3 open positions
    p1 = Position(
        id="p1", market_id="m1", market_question="Q1",
        is_yes=True, token_id="t1", size=100,
        avg_entry_price=0.5, cost_basis=50, current_price=0.5,
        status=PositionStatus.OPEN
    )
    p2 = Position(
        id="p2", market_id="m1", market_question="Q1",
        is_yes=True, token_id="t2", size=100,
        avg_entry_price=0.5, cost_basis=50, current_price=0.5,
        status=PositionStatus.OPEN
    )

    state.open_positions = [p1, p2]

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify prices updated
    assert p1.current_price == 0.6
    assert p2.current_price == 0.6

    # Verify PnL updated (0.6 - 0.5) * 100 = 10
    assert p1.unrealized_pnl == pytest.approx(10.0)
    assert p2.unrealized_pnl == pytest.approx(10.0)

    # Verify state updates called
    assert state.update_position.call_count == 2
    assert state.update_trailing_stop.call_count == 2
    assert clob.get_midpoint.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_stop_loss():
    # Setup mocks
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(return_value=0.3)
    clob.sell_position = AsyncMock()

    state = MagicMock()
    state.update_position = AsyncMock()
    state.close_position = AsyncMock()
    state.get_trailing_floor.return_value = 0.0 # Profit < 0 should trigger if floor is 0

    # Position with loss
    p1 = Position(
        id="p1", market_id="m1", market_question="Q1",
        is_yes=True, token_id="t1", size=100,
        avg_entry_price=0.5, cost_basis=50, current_price=0.5,
        status=PositionStatus.OPEN
    )

    state.open_positions = [p1]
    state.get_position.return_value = p1

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 1
    assert result["closed"] == 1

    # Verify close_position was called
    state.close_position.assert_called_once()
    clob.sell_position.assert_called_once()
