import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup
    clob = MagicMock()
    # Mocking midpoint with a small delay to simulate network
    async def mocked_midpoint(token_id):
        await asyncio.sleep(0.05)
        return 0.6
    clob.get_midpoint = AsyncMock(side_effect=mocked_midpoint)

    state = MagicMock()
    positions = [
        Position(id=f"pos_{i}", market_id=f"m_{i}", market_question=f"Q{i}",
                 is_yes=True, token_id=f"t_{i}", size=100.0, avg_entry_price=0.5,
                 cost_basis=50.0, current_price=0.5)
        for i in range(5)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Run
    import time
    start = time.perf_counter()
    result = await tm.check_and_update_positions()
    end = time.perf_counter()

    # Assertions
    assert result["checked"] == 5
    assert result["closed"] == 0
    # If parallel, it should take ~0.05s, if sequential ~0.25s
    assert (end - start) < 0.15

    # Verify calls
    assert clob.get_midpoint.call_count == 5
    assert state.update_position.call_count == 5

@pytest.mark.asyncio
async def test_trailing_stop_trigger_parallel():
    # Setup
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(return_value=0.4) # Price dropped
    clob.sell_position = AsyncMock()

    state = MagicMock()
    pos = Position(id="pos_1", market_id="m_1", market_question="Q1",
                 is_yes=True, token_id="t_1", size=100.0, avg_entry_price=0.5,
                 cost_basis=50.0, current_price=0.5)
    state.open_positions = [pos]
    state.get_trailing_floor.return_value = 0.0 # Profit < 0 should trigger
    state.update_position = AsyncMock()
    state.close_position = AsyncMock()
    state.get_position.return_value = pos

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Run
    result = await tm.check_and_update_positions()

    # Assertions
    assert result["closed"] == 1
    state.close_position.assert_called_once()
