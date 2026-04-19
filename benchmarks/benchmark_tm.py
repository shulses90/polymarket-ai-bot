
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

class MockCLOB:
    async def get_midpoint(self, token_id):
        await asyncio.sleep(0.1)  # Simulate 100ms latency
        return 0.5

async def benchmark():
    # Setup mock state with 10 positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]

    state_manager = MagicMock()
    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -100.0 # Never trigger for benchmark
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    clob_client = MockCLOB()
    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force "real" path to use clob

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark())
