import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    state_manager = MagicMock(spec=StateManager)
    clob_client = MagicMock()

    # Simulate 2 open positions
    pos1 = Position(
        id="pos_1",
        market_id="m_1",
        market_question="Q_1",
        is_yes=True,
        token_id="token_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2",
        market_id="m_2",
        market_question="Q_2",
        is_yes=True,
        token_id="token_2",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN
    )

    state_manager.open_positions = [pos1, pos2]
    state_manager.get_trailing_floor.return_value = -10.0 # No stop loss
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    # Mock midpoint
    clob_client.get_midpoint = AsyncMock(side_effect=[0.6, 0.4])

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify prices updated
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.4

    # Verify state updates called
    assert state_manager.update_position.call_count == 2
    assert state_manager.update_trailing_stop.call_count == 2

@pytest.mark.asyncio
async def test_stop_loss_trigger_parallel():
    # Setup mocks
    state_manager = MagicMock(spec=StateManager)
    clob_client = MagicMock()

    pos = Position(
        id="pos_1",
        market_id="m_1",
        market_question="Q_1",
        is_yes=True,
        token_id="token_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN
    )

    state_manager.open_positions = [pos]
    state_manager.get_position.return_value = pos

    # Trigger stop loss: current profit -5.0 < floor -1.0
    state_manager.get_trailing_floor.return_value = -1.0
    pos.avg_entry_price = 0.5

    # New price 0.45 -> profit (0.45-0.5)*100 = -5.0
    clob_client.get_midpoint = AsyncMock(return_value=0.45)
    clob_client.sell_position = AsyncMock()

    state_manager.update_position = AsyncMock()
    state_manager.close_position = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    assert state_manager.close_position.called
