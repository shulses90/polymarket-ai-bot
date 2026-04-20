
import asyncio
import time
import unittest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
import os
import sys

# Add the current directory to the path so we can import our modules
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_tm():
    print("Starting benchmark for TradeManager.check_and_update_positions...")

    # Setup mocks
    clob_client = MagicMock()
    # Mock get_midpoint with a 100ms delay to simulate network
    async def slow_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    state_manager = MagicMock()

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q {i}",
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
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-10.0) # Always above floor
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Ensure we call the clob client

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    execution_time = end_time - start_time
    print(f"Execution time for 10 positions: {execution_time:.4f} seconds")
    print(f"Average time per position: {execution_time/10:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_tm())
