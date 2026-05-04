import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = AsyncMock()
    state_manager = MagicMock()

    # Latency for price fetching
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.6 # Price increased from 0.5

    clob_client.get_midpoint.side_effect = mocked_get_midpoint
    clob_client.sell_position = AsyncMock()

    # Create 3 positions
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
            status=PositionStatus.OPEN,
            opened_at=datetime.now(),
            strategy="test"
        ) for i in range(3)
    ]

    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_trailing_floor.return_value = -100.0 # No stop

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    # Check execution time - should be closer to 0.1s than 0.3s
    import time
    start = time.perf_counter()
    result = await tm.check_and_update_positions()
    end = time.perf_counter()

    assert result["checked"] == 3
    assert result["closed"] == 0
    assert (end - start) < 0.2 # Definitely parallel if < 0.2s for 3 positions with 0.1s latency

    # Verify price update
    for p in positions:
        assert p.current_price == 0.6
        assert p.unrealized_pnl == pytest.approx((0.6 - 0.5) * 100.0)

@pytest.mark.asyncio
async def test_trailing_stop_trigger():
    clob_client = AsyncMock()
    state_manager = MagicMock()

    # Price dropped
    clob_client.get_midpoint.return_value = 0.4
    clob_client.sell_position = AsyncMock()

    position = Position(
        id="pos_stop",
        market_id="market_1",
        market_question="Q",
        is_yes=True,
        token_id="token_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        opened_at=datetime.now(),
        strategy="test"
    )

    state_manager.open_positions = [position]
    state_manager.get_position.return_value = position
    state_manager.update_position = AsyncMock()
    state_manager.close_position = AsyncMock()

    # Set trailing floor higher than current profit
    # current_profit = (0.4 - 0.5) * 100 = -10
    state_manager.get_trailing_floor.return_value = 0.0 # Floor at 0 profit

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["closed"] == 1
    # Check that close_position was called with correct ID
    state_manager.close_position.assert_called_once()
    args, kwargs = state_manager.close_position.call_args
    assert kwargs['position_id'] == "pos_stop"
    assert kwargs['exit_price'] == 0.4

if __name__ == "__main__":
    import sys
    pytest.main([__file__])
