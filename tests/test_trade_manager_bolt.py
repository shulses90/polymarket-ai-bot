import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, Signal, OrderSide

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock CLOBAPIClient
    mock_clob = AsyncMock()
    # Return different prices for different tokens to verify mapping
    prices = {"token_0": 0.6, "token_1": 0.7}
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.01)
        return prices.get(token_id, 0.5)
    mock_clob.get_midpoint = mocked_get_midpoint

    # Mock StateManager
    mock_state = MagicMock()
    pos0 = Position(
            id="pos_0",
            market_id="market_0",
            market_question="Q0",
            is_yes=True,
            token_id="token_0",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
    pos1 = Position(
            id="pos_1",
            market_id="market_1",
            market_question="Q1",
            is_yes=True,
            token_id="token_1",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )

    mock_state.open_positions = [pos0, pos1]
    mock_state.get_trailing_floor.return_value = -10.0
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert pos0.current_price == 0.6
    assert pos1.current_price == 0.7
    # P&L check: (0.6 - 0.5) * 100 = 10.0
    assert pos0.unrealized_pnl == pytest.approx(10.0)
    # P&L check: (0.7 - 0.5) * 100 = 20.0
    assert pos1.unrealized_pnl == pytest.approx(20.0)

    assert mock_state.update_position.call_count == 2
    assert mock_state.update_trailing_stop.call_count == 2

@pytest.mark.asyncio
async def test_check_and_update_positions_with_exception():
    # Mock CLOBAPIClient
    mock_clob = AsyncMock()
    async def mocked_get_midpoint(token_id):
        if token_id == "token_fail":
            raise Exception("API Error")
        return 0.6
    mock_clob.get_midpoint = mocked_get_midpoint

    # Mock StateManager
    mock_state = MagicMock()
    pos0 = Position(
            id="pos_0",
            market_id="market_0",
            market_question="Q0",
            is_yes=True,
            token_id="token_0",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
    pos_fail = Position(
            id="pos_fail",
            market_id="market_fail",
            market_question="QFail",
            is_yes=True,
            token_id="token_fail",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )

    mock_state.open_positions = [pos0, pos_fail]
    mock_state.get_trailing_floor.return_value = -10.0
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert pos0.current_price == 0.6
    assert pos_fail.current_price == 0.5  # Should not have changed

    assert mock_state.update_position.call_count == 2
