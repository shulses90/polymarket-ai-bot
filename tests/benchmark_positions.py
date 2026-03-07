import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_positions(num_positions=10, latency=0.1):
    print(f"Benchmarking with {num_positions} positions and {latency}s latency...")

    # Mock dependencies
    clob_client = AsyncMock()
    state_manager = MagicMock()

    # Mock async methods of StateManager
    state_manager.update_position = AsyncMock()
    state_manager.save = AsyncMock()
    state_manager.close_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    # Simulate network latency in get_midpoint
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.55

    clob_client.get_midpoint.side_effect = mocked_get_midpoint

    # Create mock positions
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    # Use property mock for open_positions if it's a property, or just set it
    type(state_manager).open_positions = property(lambda x: positions)
    state_manager.get_trailing_floor.return_value = -10.0 # No trailing stop triggered

    # Initialize TradeManager
    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force it to call get_midpoint

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Execution time: {duration:.4f} seconds")

    # Expected sequential time: num_positions * latency
    # Expected parallel time: ceil(num_positions / semaphore_size) * latency

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_positions())
