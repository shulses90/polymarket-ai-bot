
import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add current directory to path
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_positions():
    # Mock dependencies
    clob = MagicMock()
    # Simulate network latency of 200ms per call
    async def slow_get_midpoint(*args, **kwargs):
        await asyncio.sleep(0.2)
        return 0.55
    clob.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    state = MagicMock()
    state.open_positions = [
        Position(id=f"pos_{i}", market_id=f"m_{i}", market_question=f"Q{i}",
                 is_yes=True, token_id=f"t_{i}", size=100, avg_entry_price=0.5,
                 cost_basis=50, current_price=0.5, status=PositionStatus.OPEN)
        for i in range(10)
    ]
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=0.0)
    state.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob, state_manager=state)
    trade_manager.dry_run = False # Force it to "call" the API

    print(f"Benchmarking check_and_update_positions with 10 positions and 200ms latency per call...")
    start_time = time.time()
    await trade_manager.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.2f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_check_positions())
