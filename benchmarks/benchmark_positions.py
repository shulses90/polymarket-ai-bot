import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

async def benchmark_positions():
    # Setup mocks
    clob = AsyncMock()
    state = MagicMock()

    # Simulate 200ms latency for each price fetch
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.2)
        return 0.5

    clob.get_midpoint = mocked_get_midpoint

    # Mock state manager async methods
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()
    state.close_position = AsyncMock()

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        ) for i in range(10)
    ]

    state.open_positions = positions
    state.get_trailing_floor.return_value = 0.0

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force use of clob

    print(f"Benchmarking check_and_update_positions with 10 positions and 200ms latency...")

    start = time.time()
    await tm.check_and_update_positions()
    end = time.time()

    print(f"Execution time: {end - start:.2f}s")

if __name__ == "__main__":
    asyncio.run(benchmark_positions())
