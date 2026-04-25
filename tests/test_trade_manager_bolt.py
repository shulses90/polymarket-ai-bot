
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.6)

    state_manager = MagicMock()

    # Create test positions
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="test",
        signal_id="s1", opened_at=datetime.now()
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="t2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="test",
        signal_id="s2", opened_at=datetime.now()
    )

    state_manager.open_positions = [pos1, pos2]
    state_manager.get_trailing_floor.return_value = -1.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify midpoint was called for each
    assert clob_client.get_midpoint.call_count == 2

    # Verify positions were updated
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.6
    assert state_manager.update_position.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_with_closure():
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.4) # Price dropped

    state_manager = MagicMock()

    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="test",
        signal_id="s1", opened_at=datetime.now()
    )

    state_manager.open_positions = [pos1]
    # Set floor such that it triggers closure (current_pnl = (0.4 - 0.5) * 100 = -10)
    state_manager.get_trailing_floor.return_value = -5.0
    state_manager.update_position = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False
    # Mock close_position to avoid complex side effects during test
    tm.close_position = AsyncMock()

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    tm.close_position.assert_called_once_with("pos_1", reason="trailing_stop")
