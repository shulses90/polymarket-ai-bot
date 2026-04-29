
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_tm():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate 100ms latency per request
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.save = AsyncMock()

    # Create 10 mock positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = 0.0

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force real API calls (mocked)

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    print(f"Execution time: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_tm())
