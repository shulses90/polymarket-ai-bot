import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.6)

    state_manager = MagicMock()

    # Create test positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            status=PositionStatus.OPEN
        ) for i in range(5)
    ]
    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor.return_value = -10.0 # No trigger
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 5
    assert result["closed"] == 0
    assert clob_client.get_midpoint.call_count == 5
    assert state_manager.update_position.call_count == 5

    # Verify price was updated
    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == pytest.approx((0.6 - 0.5) * 100)

@pytest.mark.asyncio
async def test_check_and_update_positions_trigger_stop():
    # Mock dependencies
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.4)
    clob_client.sell_position = AsyncMock() # Mock sell_position

    state_manager = MagicMock()

    position = Position(
        id="pos_stop",
        market_id="m_stop",
        market_question="Q_stop",
        is_yes=True,
        token_id="t_stop",
        size=100,
        avg_entry_price=0.5,
        cost_basis=50,
        status=PositionStatus.OPEN
    )
    state_manager.open_positions = [position]
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor.return_value = 0.0 # Profit is (0.4-0.5)*100 = -10, which is < 0
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_position.return_value = position
    state_manager.close_position = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    state_manager.close_position.assert_called_once()
