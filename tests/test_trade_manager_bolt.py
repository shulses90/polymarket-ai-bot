
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mock clob
    mock_clob = MagicMock()
    mock_clob.get_midpoint = AsyncMock(side_effect=[0.6, 0.7])

    # Setup mock positions
    pos1 = Position(
        id="pos1", market_id="m1", market_question="q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, opened_at=datetime.now()
    )
    pos2 = Position(
        id="pos2", market_id="m2", market_question="q2", is_yes=True,
        token_id="t2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, opened_at=datetime.now()
    )

    # Setup mock state
    mock_state = MagicMock()
    mock_state.open_positions = [pos1, pos2]
    mock_state.update_position = AsyncMock()
    mock_state.get_trailing_floor.return_value = -100.0
    mock_state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.7
    assert mock_clob.get_midpoint.call_count == 2

    # Verify they were called with correct token_ids
    calls = [call.args[0] for call in mock_clob.get_midpoint.call_args_list]
    assert "t1" in calls
    assert "t2" in calls

if __name__ == "__main__":
    asyncio.run(test_check_and_update_positions_parallel())
