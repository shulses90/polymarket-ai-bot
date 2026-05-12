import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark():
    # Setup mock dependencies
    clob = MagicMock()
    # Simulate 100ms latency for get_midpoint
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob.get_midpoint = mocked_get_midpoint

    state = MagicMock()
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
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100 # Never trigger in benchmark
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force it to call clob.get_midpoint

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Execution time: {end - start:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark())
