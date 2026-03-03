import asyncio
import time
import logging
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus
from datetime import datetime

async def run_benchmark(num_positions=10):
    # Setup mocks
    clob_client = MagicMock()
    # Mock midpoint to take some time
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)  # Simulate network latency
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state_manager = MagicMock(spec=StateManager)

    # Create mock positions
    positions = []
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
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = 0.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.save = AsyncMock()

    # Initialize TradeManager
    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Force it to call get_midpoint

    print(f"Benchmarking check_and_update_positions with {num_positions} positions...")
    start_time = time.time()
    await trade_manager.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Execution time: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(run_benchmark(10))
