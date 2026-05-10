import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, OrderSide

# Suppress logging
logging.basicConfig(level=logging.ERROR)

async def benchmark_trade_manager():
    # Setup mocks
    clob_client = MagicMock()
    # Simulate 100ms latency per call
    async def slow_get_midpoint(*args, **kwargs):
        await asyncio.sleep(0.1)
        return 0.55

    clob_client.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)
    clob_client.close = AsyncMock()

    state_manager = MagicMock()

    # Create 10 dummy positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # Never trigger
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False

    print(f"Benchmarking with {len(positions)} positions and 100ms simulated latency...")

    start_time = time.perf_counter()
    result = await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    print(f"Checked: {result['checked']}, Closed: {result['closed']}")

    if duration > 1.0:
        print("RESULT: Sequential execution detected (Slow)")
    else:
        print("RESULT: Parallel execution detected (Fast)")

if __name__ == "__main__":
    asyncio.run(benchmark_trade_manager())
