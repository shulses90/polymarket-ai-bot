import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

async def benchmark():
    # Setup mock clob and state
    clob = MagicMock()
    # Simulate 200ms latency
    async def slow_midpoint(*args, **kwargs):
        await asyncio.sleep(0.2)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    state = MagicMock()
    # Mock open_positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.4,
            cost_basis=40,
            current_price=0.4,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.save = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force price fetching

    print(f"Benchmarking with {len(positions)} positions and 200ms latency...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.2f}s")

if __name__ == "__main__":
    asyncio.run(benchmark())
