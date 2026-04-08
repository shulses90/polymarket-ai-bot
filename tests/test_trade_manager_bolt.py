import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, Signal, OrderSide, OrderType, Order
from datetime import datetime, timedelta

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    clob = AsyncMock()
    state = MagicMock()

    # Track calls to get_midpoint
    midpoint_calls = []

    async def mocked_get_midpoint(token_id):
        midpoint_calls.append(token_id)
        await asyncio.sleep(0.1)
        return 0.6

    clob.get_midpoint = mocked_get_midpoint

    # Mock state manager async methods
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.close_position = AsyncMock()

    # Create dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        ) for i in range(3)
    ]

    state.open_positions = positions
    state.get_trailing_floor.return_value = 0.0

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    start = asyncio.get_event_loop().time()
    result = await tm.check_and_update_positions()
    end = asyncio.get_event_loop().time()

    # Verify results
    assert result["checked"] == 3
    assert len(midpoint_calls) == 3
    assert "tok_0" in midpoint_calls
    assert "tok_1" in midpoint_calls
    assert "tok_2" in midpoint_calls

    # Verify positions were updated
    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == (0.6 - 0.5) * 100.0

    # Verify parallel execution: total time should be close to 0.1s, not 0.3s
    execution_time = end - start
    assert execution_time < 0.2  # Should be ~0.1s if parallel

@pytest.mark.asyncio
async def test_check_and_update_positions_handles_exceptions():
    # Setup mocks
    clob = AsyncMock()
    state = MagicMock()

    async def mocked_get_midpoint(token_id):
        if token_id == "tok_fail":
            raise Exception("API Error")
        return 0.6

    clob.get_midpoint = mocked_get_midpoint
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    positions = [
        Position(
            id="pos_ok",
            market_id="mkt_1",
            market_question="Q1",
            is_yes=True,
            token_id="tok_ok",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        ),
        Position(
            id="pos_fail",
            market_id="mkt_2",
            market_question="Q2",
            is_yes=True,
            token_id="tok_fail",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        )
    ]

    state.open_positions = positions
    state.get_trailing_floor.return_value = 0.0

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # Verify pos_ok was updated
    assert positions[0].current_price == 0.6
    # Verify pos_fail was NOT updated (kept its old price)
    assert positions[1].current_price == 0.5
