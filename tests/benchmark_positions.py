
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_positions():
    # Setup mocks
    clob = MagicMock()
    # Simulate 100ms network latency
    async def mocked_get_midpoint(*args, **kwargs):
        await asyncio.sleep(0.1)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="sig_test"
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor.return_value = -10.0 # No trailing stop trigger
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_check_positions())
