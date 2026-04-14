import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark():
    # Setup
    clob = MagicMock()
    async def delayed_get_midpoint(*args, **kwargs):
        await asyncio.sleep(0.1)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=delayed_get_midpoint)

    state = MagicMock()
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    # Create 10 positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q {i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}"
        )
        positions.append(pos)

    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # Never trigger for benchmark

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force use of clob

    print(f"Benchmarking with {len(positions)} positions and 100ms latency...")

    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Total time: {duration:.4f}s")

    # Verify that all calls were made
    assert clob.get_midpoint.call_count == 10

if __name__ == "__main__":
    asyncio.run(benchmark())
