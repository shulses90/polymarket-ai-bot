import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_and_update_positions_optimized():
    # Setup
    clob_client = MagicMock()
    # Simulate 100ms latency for each price fetch
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state_manager = MagicMock()
    # Create 10 dummy positions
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
    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-100.0)
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force API call simulation

    # Run
    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    print(f"Optimized time for 10 positions: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions_optimized())
