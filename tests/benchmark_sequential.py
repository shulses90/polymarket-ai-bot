import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark():
    # Mock dependencies
    clob = MagicMock()
    # Simulate a 200ms API delay per call
    async def mocked_get_midpoint(*args, **kwargs):
        await asyncio.sleep(0.2)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()
    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = 0.0
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Total time: {duration:.2f} seconds")

    if duration >= 2.0:
        print("Confirmed: Execution is sequential.")
    else:
        print("Execution seems parallelized.")

if __name__ == "__main__":
    asyncio.run(benchmark())
