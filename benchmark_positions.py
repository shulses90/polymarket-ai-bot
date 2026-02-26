
import asyncio
import time
import logging
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from services.state_manager import StateManager

async def mock_midpoint(token_id):
    await asyncio.sleep(0.1)
    return 0.5

async def benchmark_positions():
    # Setup mock clients
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(side_effect=mock_midpoint)

    state_manager = StateManager()

    # Add 10 mock positions
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q {i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        # Bypassing the lock for setup if needed, but add_position should be fine
        await state_manager.add_position(pos)

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Force it to call get_midpoint

    print(f"Benchmarking check_and_update_positions with {len(state_manager.open_positions)} positions...")
    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    print(f"Total time: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(benchmark_positions())
