
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob_client = MagicMock()

    # Mock midpoint to track calls and return values
    # Return a mix of success and failures
    async def mock_get_midpoint(token_id):
        if token_id == "fail_token":
            raise Exception("API Error")
        return 0.75

    clob_client.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state_manager = MagicMock()

    # Mock positions
    pos1 = Position(
        id="pos1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="token1", size=10.0, avg_entry_price=0.5, cost_basis=5.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s", signal_id="si"
    )
    pos2 = Position(
        id="pos2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="fail_token", size=10.0, avg_entry_price=0.5, cost_basis=5.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s", signal_id="si"
    )

    state_manager.open_positions = [pos1, pos2]
    state_manager.get_trailing_floor.return_value = -1.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.75
    assert pos2.current_price == 0.5  # Should NOT have updated because of error

    # Verify calls
    assert clob_client.get_midpoint.call_count == 2
    assert state_manager.update_position.call_count == 2
