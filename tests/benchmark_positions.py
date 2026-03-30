
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta
from typing import Dict, Any

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, MarketCategory

async def benchmark_positions():
    # Mock dependencies
    clob = MagicMock()

    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5

    clob.get_midpoint = mocked_get_midpoint

    state = MagicMock()
    # Mock open_positions to return 10 positions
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
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0 # No trailing stop trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Ensure we hit the "API"

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")

    start = time.time()
    result = await tm.check_and_update_positions()
    end = time.time()

    duration = end - start
    print(f"Duration: {duration:.4f} seconds")
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(benchmark_positions())
