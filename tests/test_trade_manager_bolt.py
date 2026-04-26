
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate some latency
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.01)
        return 0.60 if token_id == "token_0" else 0.40
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_trailing_floor.return_value = -100.0 # No stop loss

    # Create dummy positions
    pos0 = Position(
        id="pos_0", market_id="mkt_0", market_question="Q0", is_yes=True,
        token_id="token_0", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN
    )
    pos1 = Position(
        id="pos_1", market_id="mkt_1", market_question="Q1", is_yes=True,
        token_id="token_1", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN
    )

    state_manager.open_positions = [pos0, pos1]

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Mock close_position to avoid complex side effects
    tm.close_position = AsyncMock(return_value=MagicMock(success=True))

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify current prices were updated
    assert pos0.current_price == 0.60
    assert pos1.current_price == 0.40

    # Verify state was updated
    assert state_manager.update_position.call_count == 2
    assert state_manager.update_trailing_stop.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_trailing_stop():
    clob_client = MagicMock()
    async def mocked_get_midpoint(token_id):
        return 0.30
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    # Profit floor = 0.0. If price drops to 0.30, entry was 0.50, loss is -20.0
    state_manager.get_trailing_floor.return_value = 0.0

    pos = Position(
        id="pos_stop", market_id="mkt_stop", market_question="Q", is_yes=True,
        token_id="token_stop", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN
    )
    state_manager.open_positions = [pos]

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Mock close_position
    tm.close_position = AsyncMock(return_value=MagicMock(success=True))

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    tm.close_position.assert_called_once_with("pos_stop", reason="trailing_stop")
