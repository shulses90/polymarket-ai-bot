
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_tm():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate 100ms latency for get_midpoint
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.save = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.close_position = AsyncMock()

    # Create 10 dummy positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # Never trigger in benchmark

    # Initialize TradeManager with mock clients
    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force call to get_midpoint

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions and 100ms latency...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total time: {duration:.4f} seconds")
    print(f"Average time per position: {duration/len(positions):.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_tm())
