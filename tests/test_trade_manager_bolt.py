import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel_logic():
    """
    Verify that check_and_update_positions correctly uses parallel results.
    """
    # Setup
    clob_client = MagicMock()
    # Mock midpoint to return specific values for specific tokens
    async def mocked_get_midpoint(token_id):
        if token_id == "token_1":
            return 0.6
        if token_id == "token_2":
            return 0.4
        if token_id == "token_error":
            raise Exception("API Error")
        return 0.5

    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state_manager = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="token_1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="token_2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
    pos3 = Position(
        id="pos_3", market_id="m3", market_question="Q3", is_yes=True,
        token_id="token_error", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )

    state_manager.open_positions = [pos1, pos2, pos3]
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-100.0)
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Run
    result = await tm.check_and_update_positions()

    # Assertions
    assert result["checked"] == 3
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.4
    assert pos3.current_price == 0.5 # Should NOT have updated due to error

    # Verify update_position was called for all
    assert state_manager.update_position.call_count == 3

    print("\nVerification test passed!")

if __name__ == "__main__":
    asyncio.run(test_check_and_update_positions_parallel_logic())
