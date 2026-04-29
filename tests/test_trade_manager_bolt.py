
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = MagicMock()
    # Mock get_midpoint to be an async function
    clob_client.get_midpoint = AsyncMock(return_value=0.6)

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_trailing_floor.return_value = 0.0

    # Create mock positions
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
    state_manager.open_positions = positions

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 5
    assert result["closed"] == 0
    # Verify get_midpoint was called for each position
    assert clob_client.get_midpoint.call_count == 5
    # Verify update_position was called for each position
    assert state_manager.update_position.call_count == 5

@pytest.mark.asyncio
async def test_check_and_update_positions_stop_loss():
    # Mock dependencies
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.4)
    clob_client.sell_position = AsyncMock()

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.close_position = AsyncMock()
    state_manager.get_trailing_floor.return_value = 10.0 # High floor to trigger stop loss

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
    state_manager.open_positions = [position]
    state_manager.get_position.return_value = position

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    assert clob_client.sell_position.called
    assert state_manager.close_position.called
