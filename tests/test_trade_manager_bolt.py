
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, call
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup
    clob = AsyncMock()
    clob.get_midpoint = AsyncMock(return_value=0.6)

    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(3)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 3
    assert result["closed"] == 0
    assert clob.get_midpoint.call_count == 3

    for p in positions:
        assert p.current_price == 0.6
        # PnL = (0.6 - 0.5) * 100 = 10
        assert abs(p.unrealized_pnl - 10.0) < 1e-9

@pytest.mark.asyncio
async def test_check_and_update_positions_trailing_stop():
    # Setup
    clob = AsyncMock()
    clob.get_midpoint = AsyncMock(return_value=0.4) # Price dropped

    state = MagicMock()
    position = Position(
        id="pos_1",
        market_id="m_1",
        market_question="Q_1",
        is_yes=True,
        token_id="t_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN
    )
    state.open_positions = [position]
    state.get_position.return_value = position
    state.get_trailing_floor.return_value = 0.0 # Profit is -10 (0.4-0.5)*100, so triggered
    state.update_position = AsyncMock()
    state.close_position = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["closed"] == 1
    # Check that state.close_position was called with correct PnL and price
    # StateManager.close_position(position_id, exit_price, realized_pnl)
    state.close_position.assert_called_once()
    args, kwargs = state.close_position.call_args
    assert kwargs['position_id'] == "pos_1"
    assert kwargs['exit_price'] == 0.4
    assert abs(kwargs['realized_pnl'] - (-10.0)) < 1e-9
