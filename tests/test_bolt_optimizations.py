
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate 100ms latency for each network call
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    # Set floor to -1.0 so it doesn't trigger stop loss
    state_manager.get_trailing_floor = MagicMock(return_value=-1.0)

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question="",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="sig_1"
        ) for i in range(10)
    ]
    state_manager.open_positions = positions

    tm = TradeManager(clob_client, state_manager)
    tm.dry_run = False

    import time
    start_time = time.time()
    result = await tm.check_and_update_positions()
    end_time = time.time()

    # Duration should be around 0.1s, not 1.0s (sequential would be 10 * 0.1s)
    assert end_time - start_time < 0.5
    assert result["checked"] == 10
    assert result["closed"] == 0

    # Verify update_position was called for all
    assert state_manager.update_position.call_count == 10
    # Verify price was updated
    for p in positions:
        assert p.current_price == 0.55
        assert p.unrealized_pnl == (0.55 - 0.5) * 100.0

@pytest.mark.asyncio
async def test_check_and_update_positions_triggers_stop_loss():
    # Mock dependencies
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(return_value=0.4)
    clob_client.sell_position = AsyncMock()

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.close_position = AsyncMock()
    # Profit = (0.4 - 0.5) * 100 = -10
    # Set floor to -5 to trigger stop loss
    state_manager.get_trailing_floor = MagicMock(return_value=-5.0)

    position = Position(
        id="pos_trigger",
        market_id="m_1",
        market_question="",
        is_yes=True,
        token_id="token_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        strategy="test",
        signal_id="sig_1"
    )
    state_manager.open_positions = [position]
    state_manager.get_position = MagicMock(return_value=position)

    tm = TradeManager(clob_client, state_manager)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 1
    assert result["closed"] == 1
    state_manager.close_position.assert_called_once()
