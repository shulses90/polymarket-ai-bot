
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_position_updates(num_positions=10, mock_latency=0.1):
    print(f"Benchmarking check_and_update_positions with {num_positions} positions...")

    # Mock CLOB client with latency
    clob = MagicMock()
    async def mocked_get_midpoint(*args, **kwargs):
        await asyncio.sleep(mock_latency)
        return 0.55
    clob.get_midpoint = mocked_get_midpoint

    # State manager
    state = StateManager()

    # Add mock positions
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
            status=PositionStatus.OPEN,
        )
        await state.add_position(pos)

    trade_manager = TradeManager(clob_client=clob, state_manager=state)
    trade_manager.dry_run = False # Force API calls

    start_time = time.time()
    result = await trade_manager.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    print(f"Result: {result}")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates(10, 0.1))
