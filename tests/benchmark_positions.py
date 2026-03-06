
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def run_benchmark(num_positions=10, parallel=False):
    # Mock setup
    state_manager = MagicMock(spec=StateManager)
    clob_client = MagicMock()
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55
    clob_client.get_midpoint = mocked_get_midpoint

    # Create positions
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}?",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=0.0)
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False  # Force real price fetching

    start_time = time.time()
    await trade_manager.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Benchmark: {num_positions} positions updated in {duration:.4f}s")
    return duration

if __name__ == "__main__":
    print("Starting benchmark...")
    asyncio.run(run_benchmark(10))
