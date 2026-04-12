
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mock CLOB client
    clob = MagicMock()
    # Simulate different prices for different tokens
    async def mock_get_midpoint(token_id):
        prices = {"tok_0": 0.60, "tok_1": 0.40}
        return prices.get(token_id, 0.50)
    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    # Setup state manager
    state = MagicMock()
    positions = [
        Position(
            id="pos_0",
            market_id="mkt_0",
            market_question="Q0",
            is_yes=True,
            token_id="tok_0",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_1",
            market_id="mkt_1",
            market_question="Q1",
            is_yes=True,
            token_id="tok_1",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        )
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0  # No stop triggered
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert result["closed"] == 0

    # Verify prices were updated
    assert positions[0].current_price == 0.60
    assert positions[1].current_price == 0.40

    # Verify P&L calculations
    assert positions[0].unrealized_pnl == (0.60 - 0.50) * 100.0
    assert positions[1].unrealized_pnl == (0.40 - 0.50) * 100.0

    # Verify gather was called
    assert clob.get_midpoint.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_with_exception():
    # Setup mock CLOB client where one call fails
    clob = MagicMock()
    async def mock_get_midpoint(token_id):
        if token_id == "tok_fail":
            raise Exception("API Error")
        return 0.60
    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    # Setup state manager
    state = MagicMock()
    positions = [
        Position(
            id="pos_ok",
            market_id="mkt_ok",
            market_question="Q_ok",
            is_yes=True,
            token_id="tok_ok",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        ),
        Position(
            id="pos_fail",
            market_id="mkt_fail",
            market_question="Q_fail",
            is_yes=True,
            token_id="tok_fail",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        )
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    await tm.check_and_update_positions()

    # pos_ok should be updated
    assert positions[0].current_price == 0.60
    # pos_fail should keep its old price
    assert positions[1].current_price == 0.50
