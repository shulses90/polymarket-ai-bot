import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_check_positions():
    # Setup mocks
    state_manager = MagicMock(spec=StateManager)
    clob_client = MagicMock()

    # Simulate 10 open positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # Don't trigger stop loss for benchmark

    # Mock get_midpoint with 100ms latency
    async def slow_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55

    clob_client.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Ensure it calls the API

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_check_positions())
