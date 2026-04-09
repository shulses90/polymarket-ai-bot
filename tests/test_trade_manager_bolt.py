
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, OrderSide

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob_client = AsyncMock()
    state_manager = MagicMock()

    # Mock positions
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s", signal_id="sig1"
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="t2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s", signal_id="sig2"
    )

    state_manager.open_positions = [pos1, pos2]
    state_manager.get_trailing_floor.return_value = -10.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    # Mock midpoint prices
    clob_client.get_midpoint.side_effect = [0.6, 0.4]

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify prices were updated
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.4

    # Verify PnL calculation
    assert pos1.unrealized_pnl == (0.6 - 0.5) * 100.0 # 10.0
    assert pos2.unrealized_pnl == (0.4 - 0.5) * 100.0 # -10.0

    # Verify state updates were called
    assert state_manager.update_position.await_count == 2
    assert state_manager.update_trailing_stop.await_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_trailing_stop():
    # Setup mocks
    clob_client = AsyncMock()
    state_manager = MagicMock()

    pos = Position(
        id="pos_1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s", signal_id="sig1"
    )

    state_manager.open_positions = [pos]
    state_manager.get_trailing_floor.return_value = 5.0 # Floor is 5.0 USDC profit
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_position.return_value = pos
    state_manager.close_position = AsyncMock()

    # Current profit will be (0.52 - 0.5) * 100 = 2.0 < 5.0 -> trigger!
    clob_client.get_midpoint.return_value = 0.52

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Mock close_position to avoid complex logic
    tm.close_position = AsyncMock(return_value=MagicMock(success=True))

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    tm.close_position.assert_awaited_with("pos_1", reason="trailing_stop")

if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__]))
