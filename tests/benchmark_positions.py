
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_position_updates(num_positions: int):
    # Mock CLOB client
    clob_client = MagicMock()

    async def mocked_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5

    clob_client.get_midpoint = mocked_midpoint

    # Mock StateManager
    state_manager = MagicMock(spec=StateManager)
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
            status=PositionStatus.OPEN,
        ) for i in range(num_positions)
    ]
    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # Never trigger
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Force midpoint calls

    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Time to update {num_positions} positions: {duration:.4f}s")
    return duration

if __name__ == "__main__":
    num_pos = 10
    if len(sys.argv) > 1:
        num_pos = int(sys.argv[1])
    asyncio.run(benchmark_position_updates(num_pos))
