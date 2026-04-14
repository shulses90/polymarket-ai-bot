import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup
    clob = MagicMock()
    # Mock midpoint to return different values for different tokens
    async def mock_get_midpoint(token_id):
        return {"t1": 0.6, "t2": 0.4}.get(token_id, 0.5)

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.get_trailing_floor.return_value = -100.0

    pos1 = Position(
        id="p1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s1", signal_id="sig1"
    )
    pos2 = Position(
        id="p2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="t2", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s2", signal_id="sig2"
    )

    state.open_positions = [pos1, pos2]

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.6
    assert pos2.current_price == 0.4

    # Verify parallel calls
    assert clob.get_midpoint.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_with_errors():
    # Setup
    clob = MagicMock()
    async def mock_get_midpoint(token_id):
        if token_id == "error":
            raise Exception("API Error")
        return 0.7

    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.get_trailing_floor.return_value = -100.0

    pos1 = Position(
        id="p1", market_id="m1", market_question="Q1", is_yes=True,
        token_id="normal", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s1", signal_id="sig1"
    )
    pos2 = Position(
        id="p2", market_id="m2", market_question="Q2", is_yes=True,
        token_id="error", size=100.0, avg_entry_price=0.5, cost_basis=50.0,
        current_price=0.5, status=PositionStatus.OPEN, strategy="s2", signal_id="sig2"
    )

    state.open_positions = [pos1, pos2]

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.7
    assert pos2.current_price == 0.5 # Should NOT have changed due to error
