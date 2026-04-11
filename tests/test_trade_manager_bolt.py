
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, Signal, OrderSide

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup
    clob = AsyncMock()
    # Mock midpoint results with some delay to simulate network
    async def mocked_get_midpoint(token_id):
        # We don't actually sleep here to keep tests fast,
        # but the logic should call this in parallel
        return 0.60 if token_id == "tok_1" else 0.40

    clob.get_midpoint.side_effect = mocked_get_midpoint

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="mkt_1", market_question="Q1",
        is_yes=True, token_id="tok_1", size=100.0,
        avg_entry_price=0.50, cost_basis=50.0, current_price=0.50,
        status=PositionStatus.OPEN
    )
    pos2 = Position(
        id="pos_2", market_id="mkt_2", market_question="Q2",
        is_yes=False, token_id="tok_2", size=100.0,
        avg_entry_price=0.50, cost_basis=50.0, current_price=0.50,
        status=PositionStatus.OPEN
    )

    state.open_positions = [pos1, pos2]
    state.get_trailing_floor.return_value = -100.0  # No trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    # We want to verify that gather was used.
    # One way is to check that the number of calls to get_midpoint matches
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos1.current_price == 0.60
    assert pos2.current_price == 0.40
    assert clob.get_midpoint.call_count == 2

    # Verify PnL calculation
    # pos1: (0.60 - 0.50) * 100 = 10.0
    assert pos1.unrealized_pnl == pytest.approx(10.0)
    # pos2: (0.40 - 0.50) * 100 = -10.0
    assert pos2.unrealized_pnl == pytest.approx(-10.0)

@pytest.mark.asyncio
async def test_check_and_update_positions_exception_handling():
    # Setup
    clob = AsyncMock()

    async def mocked_get_midpoint(token_id):
        if token_id == "tok_fail":
            raise Exception("API Error")
        return 0.60

    clob.get_midpoint.side_effect = mocked_get_midpoint

    state = MagicMock()
    pos_ok = Position(
        id="pos_ok", market_id="mkt_1", market_question="Q1",
        is_yes=True, token_id="tok_ok", size=100.0,
        avg_entry_price=0.50, cost_basis=50.0, current_price=0.50,
        status=PositionStatus.OPEN
    )
    pos_fail = Position(
        id="pos_fail", market_id="mkt_2", market_question="Q2",
        is_yes=True, token_id="tok_fail", size=100.0,
        avg_entry_price=0.50, cost_basis=50.0, current_price=0.50,
        status=PositionStatus.OPEN
    )

    state.open_positions = [pos_ok, pos_fail]
    state.get_trailing_floor.return_value = -100.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    # Execute
    result = await tm.check_and_update_positions()

    # Verify
    assert result["checked"] == 2
    assert pos_ok.current_price == 0.60
    assert pos_fail.current_price == 0.50  # Should NOT have changed due to exception
    assert clob.get_midpoint.call_count == 2
