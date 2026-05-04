import asyncio
import time
import logging
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Setup minimal logging
logging.basicConfig(level=logging.INFO)

async def benchmark_update_positions(num_positions=10, latency=0.1):
    # Mock dependencies
    clob_client = AsyncMock()
    state_manager = MagicMock()

    # Simulate network latency in get_midpoint
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.5

    clob_client.get_midpoint.side_effect = mocked_get_midpoint

    # Create dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now(),
            strategy="test"
        ) for i in range(num_positions)
    ]

    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_trailing_floor.return_value = -100.0 # Don't trigger stop

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {num_positions} positions...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total time: {duration:.4f} seconds")
    print(f"Average time per position: {duration/num_positions:.4f} seconds")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_update_positions())
