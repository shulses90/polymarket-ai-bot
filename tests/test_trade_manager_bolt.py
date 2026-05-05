import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel_logic():
    # Mock CLOBAPIClient
    clob = MagicMock()

    # We'll use this to track how many calls are active at the same time
    active_calls = 0
    max_active_calls = 0

    async def mocked_get_midpoint(token_id):
        nonlocal active_calls, max_active_calls
        active_calls += 1
        max_active_calls = max(max_active_calls, active_calls)
        await asyncio.sleep(0.1)
        active_calls -= 1
        return 0.6 # Price increased from 0.5

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)
    clob.sell_position = AsyncMock()

    # Mock StateManager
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
        ) for i in range(5)
    ]
    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=0.0) # No trailing stop triggered
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 5
    assert result["closed"] == 0
    # If it's parallel, max_active_calls should be > 1 (ideally 5)
    assert max_active_calls > 1

    # Verify that prices were updated
    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == (0.6 - 0.5) * 100.0

@pytest.mark.asyncio
async def test_check_and_update_positions_stop_loss():
    # Test that it still correctly closes positions when stop loss is hit
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(return_value=0.4) # Price dropped
    clob.sell_position = AsyncMock()

    state = MagicMock()
    pos = Position(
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
    state.open_positions = [pos]
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=10.0) # Trigger stop (current profit = -10 < 10)
    state.update_trailing_stop = AsyncMock()
    state.get_position = MagicMock(return_value=pos)
    state.close_position = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    clob.sell_position.assert_called_once()
