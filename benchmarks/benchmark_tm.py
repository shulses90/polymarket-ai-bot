import asyncio
import time
import os
import sys
from unittest.mock import MagicMock, AsyncMock

# Add root to path
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def async_sleep_wrapper(token_id):
    await asyncio.sleep(0.1)
    return 0.5

async def benchmark_tm():
    print("Benchmarking TradeManager.check_and_update_positions...")

    # Setup
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=async_sleep_wrapper)

    state = MagicMock()
    positions = [
        Position(id=f"pos_{i}", market_id=f"m_{i}", market_question=f"Q{i}",
                 is_yes=True, token_id=f"t_{i}", size=100.0, avg_entry_price=0.5,
                 cost_basis=50.0, current_price=0.5)
        for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # Don't trigger

    # Mocking update_position and update_trailing_stop as AsyncMocks
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    # Warmup
    await tm.check_and_update_positions()

    # Run
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    duration = end - start
    print(f"Time for 10 positions (sequential): {duration:.4f}s")
    print(f"Expected time for 10 positions (parallel): ~0.1-0.2s")

if __name__ == "__main__":
    asyncio.run(benchmark_tm())
