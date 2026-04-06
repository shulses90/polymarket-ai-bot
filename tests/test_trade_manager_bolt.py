
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup
    clob = MagicMock()
    # Mock midpoint to return different values to verify they are correctly assigned
    async def mocked_get_midpoint(token_id):
        prices = {"token_0": 0.45, "token_1": 0.55}
        return prices.get(token_id, 0.5)

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()
    # 2 open positions
    positions = [
        Position(
            id=f"pos_0",
            market_id=f"market_0",
            market_question=f"Question 0",
            is_yes=True,
            token_id=f"token_0",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN
        ),
        Position(
            id=f"pos_1",
            market_id=f"market_1",
            market_question=f"Question 1",
            is_yes=True,
            token_id=f"token_1",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN
        )
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # No trailing stop trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert positions[0].current_price == 0.45
    assert positions[1].current_price == 0.55

    # Verify parallel calls
    assert clob.get_midpoint.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_exception_handling():
    # Setup
    clob = MagicMock()
    async def mocked_get_midpoint(token_id):
        if token_id == "token_fail":
            raise Exception("API Error")
        return 0.5

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()
    positions = [
        Position(
            id="pos_fail",
            market_id="market_fail",
            market_question="Q",
            is_yes=True,
            token_id="token_fail",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_ok",
            market_id="market_ok",
            market_question="Q",
            is_yes=True,
            token_id="token_ok",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN
        )
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert positions[0].current_price == 0.4 # Remained unchanged due to exception
    assert positions[1].current_price == 0.5 # Updated successfully
