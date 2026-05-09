import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from services.polymarket.clob_client import CLOBAPIClient
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob_client = MagicMock(spec=CLOBAPIClient)

    # Mock get_midpoint
    async def mocked_get_midpoint(token_id):
        prices = {
            "token_0": 0.6,
            "token_1": 0.4,
            "token_2": 0.3, # This should trigger stop loss if floor is 0.35
        }
        return prices.get(token_id, 0.5)

    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)
    clob_client.sell_position = AsyncMock()

    state_manager = MagicMock(spec=StateManager)
    state_manager.save = AsyncMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.close_position = AsyncMock()

    # Setup positions
    pos0 = Position(
        id="pos_0", market_id="m0", market_question="Q0", is_yes=True,
        token_id="token_0", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN
    )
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

    state_manager.open_positions = [pos0, pos1, pos2]
    state_manager.get_position.side_effect = lambda pid: {
        "pos_0": pos0, "pos_1": pos1, "pos_2": pos2
    }.get(pid)

    def mocked_get_trailing_floor(pid):
        if pid == "pos_2":
            return -5.0 # unrealized_pnl will be (0.3 - 0.5) * 100 = -20
        return -100.0

    state_manager.get_trailing_floor.side_effect = mocked_get_trailing_floor

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Run the method
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 3
    assert result["closed"] == 1 # pos_2 should be closed

    # pos_0: price 0.6, pnl 10.0
    assert pos0.current_price == 0.6
    assert pos0.unrealized_pnl == pytest.approx(10.0)

    # pos_1: price 0.4, pnl -10.0
    assert pos1.current_price == 0.4
    assert pos1.unrealized_pnl == pytest.approx(-10.0)

    # pos_2: price 0.3, pnl -20.0 (triggered floor -5.0)
    assert pos2.current_price == 0.3
    assert pos2.unrealized_pnl == pytest.approx(-20.0)

    # Verify state updates
    assert state_manager.update_position.call_count == 3
    state_manager.update_trailing_stop.assert_any_call("pos_0", pytest.approx(10.0))
    state_manager.update_trailing_stop.assert_any_call("pos_1", pytest.approx(-10.0))

    # pos_2 should NOT have update_trailing_stop called as it closed
    # Actually, in my implementation it checks floor before updating trailing stop.
    # If it closes, it returns True and doesn't call update_trailing_stop.

    # Verify close_position call
    # tm.close_position calls state.close_position
    assert state_manager.close_position.call_count == 1

if __name__ == "__main__":
    asyncio.run(test_check_and_update_positions_parallel())
