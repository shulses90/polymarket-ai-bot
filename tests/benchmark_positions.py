
import asyncio
import time
import sys
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_check_positions(num_positions=10, latency=0.2):
    print(f"Benchmarking check_and_update_positions with {num_positions} positions and {latency}s latency per request...")

    # Setup mocks
    mock_clob = MagicMock()

    async def slow_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.6

    mock_clob.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    # Setup StateManager with positions
    state_manager = StateManager(state_file=Path("data/test_benchmark_state.json"))
    state_manager.state.positions = {}

    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        )
        state_manager.state.positions[pos.id] = pos

    trade_manager = TradeManager(clob_client=mock_clob, state_manager=state_manager)
    trade_manager.dry_run = False # Force use of clob_client

    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    total_time = end_time - start_time
    print(f"Total time: {total_time:.4f} seconds")
    return total_time

if __name__ == "__main__":
    asyncio.run(benchmark_check_positions())
