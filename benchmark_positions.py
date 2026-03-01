
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus
from datetime import datetime

# Setup logging to be quiet
logging.basicConfig(level=logging.ERROR)

async def benchmark():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate a network delay of 100ms per call
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55

    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state_manager = StateManager()
    # Mock save to avoid disk I/O noise
    state_manager.save = AsyncMock(return_value=True)

    trade_manager = TradeManager(clob_client, state_manager)
    trade_manager.dry_run = False

    # Add 10 positions
    for i in range(10):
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
        await state_manager.add_position(pos)

    print(f"Benchmarking check_and_update_positions with 10 positions...")
    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    print(f"Execution time: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark())
