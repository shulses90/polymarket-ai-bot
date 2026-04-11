
import asyncio
import time
from typing import List, Optional
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

class MockCLOB:
    async def get_midpoint(self, token_id: str):
        await asyncio.sleep(0.1)  # Simulate 100ms latency
        return 0.55

async def benchmark_position_updates(num_positions: int):
    # Setup
    clob = MockCLOB()
    state = MagicMock()

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]

    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0 # Never trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {num_positions} positions...")

    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    duration = end - start
    print(f"Total time: {duration:.4f} seconds")
    print(f"Average time per position: {duration/num_positions:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates(10))
