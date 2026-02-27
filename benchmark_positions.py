
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_positions(num_positions=10):
    # Mock clients
    clob = MagicMock()
    # Simulate a network delay of 100ms
    async def slow_midpoint(*args, **kwargs):
        await asyncio.sleep(0.1)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    # Mock state manager
    state = StateManager()
    state.save = AsyncMock() # Don't actually save to disk

    # Create positions
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        await state.add_position(pos)

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force "network" calls

    print(f"Benchmarking check_and_update_positions with {num_positions} positions...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_positions(10))
