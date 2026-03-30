
import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob = MagicMock()

    # Track calls to get_midpoint
    called_tokens = []
    async def mocked_get_midpoint(token_id):
        called_tokens.append(token_id)
        await asyncio.sleep(0.01)
        return 0.6

    clob.get_midpoint = mocked_get_midpoint

    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(3)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 3
    assert len(called_tokens) == 3
    assert "token_0" in called_tokens
    assert "token_1" in called_tokens
    assert "token_2" in called_tokens

    # Verify prices were updated
    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == (0.6 - 0.5) * 100.0

@pytest.mark.asyncio
async def test_check_and_update_positions_handles_exceptions():
    clob = MagicMock()

    async def mocked_get_midpoint(token_id):
        if token_id == "token_fail":
            raise Exception("API Error")
        return 0.6

    clob.get_midpoint = mocked_get_midpoint

    state = MagicMock()
    positions = [
        Position(
            id="pos_ok",
            market_id="m1",
            market_question="Q1",
            is_yes=True,
            token_id="token_ok",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_fail",
            market_id="m2",
            market_question="Q2",
            is_yes=True,
            token_id="token_fail",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.5 # Should not have changed
