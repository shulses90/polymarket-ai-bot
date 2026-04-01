
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Setup minimal logging
logging.basicConfig(level=logging.INFO)

async def mock_get_midpoint(token_id):
    await asyncio.sleep(0.1)
    return 0.5

async def benchmark_positions():
    # Mock dependencies
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(10)
    ]

    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-100.0) # Ensure no trailing stop trigger
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force it to call get_midpoint

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    print(f"Time taken for 10 positions: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_positions())
