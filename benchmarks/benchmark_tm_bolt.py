import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, PropertyMock
from datetime import datetime, timedelta
import sys
import os

# Ensure project root is in path
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_position_updates():
    # 1. Setup mocks
    clob = MagicMock()

    # Simulate 100ms network latency per call
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55 # Slightly higher than entry

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()

    # Create 10 dummy positions
    num_positions = 10
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Will X happen? {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}",
            opened_at=datetime.now()
        )
        positions.append(pos)

    # Mock state properties and methods
    # Correctly mock property
    type(state).open_positions = PropertyMock(return_value=positions)
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-10.0) # No stop triggered
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Ensure it calls clob.get_midpoint

    print(f"--- Benchmarking check_and_update_positions with {num_positions} positions ---")
    print(f"Simulated latency per request: 100ms")

    start_time = time.time()
    result = await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Result: {result}")
    print(f"Total time: {duration:.4f} seconds")

    if duration > (num_positions * 0.1):
        print("Status: SEQUENTIAL (Time > num_positions * latency)")
    else:
        print("Status: PARALLEL (Time < num_positions * latency)")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates())
