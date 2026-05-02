import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

async def benchmark_check_and_update_positions():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate network latency of 100ms
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state_manager = MagicMock()

    # Create 10 dummy positions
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
        ) for i in range(10)
    ]
    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor.return_value = -10.0 # No trailing stop triggered
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Ensure we call get_midpoint

    print(f"Benchmarking check_and_update_positions with 10 positions and 100ms latency...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    # Expected duration for sequential: ~1.0 second (10 * 100ms)
    # Expected duration for parallel: ~0.1 second (1 * 100ms + overhead)

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions())
