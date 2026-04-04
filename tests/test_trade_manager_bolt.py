import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob_client = MagicMock()
    # Track calls to ensure they are made
    clob_client.get_midpoint = AsyncMock(side_effect=[0.6, 0.7])

    state_manager = MagicMock()

    # Create 2 dummy positions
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

    state_manager.open_positions = [pos1, pos2]
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-100.0)
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False

    # Execute
    result = await trade_manager.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.7
    assert clob_client.get_midpoint.call_count == 2

    # Verify update_position was called for each
    assert state_manager.update_position.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_exception_handling():
    # Setup mocks where one call fails
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(side_effect=[0.6, Exception("API Error")])

    state_manager = MagicMock()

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

    state_manager.open_positions = [pos1, pos2]
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-100.0)
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False

    # Execute - should not raise exception because of return_exceptions=True
    result = await trade_manager.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.5 # Remained unchanged
