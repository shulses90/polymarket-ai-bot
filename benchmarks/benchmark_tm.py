
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_and_update_positions():
    # Mock dependencies
    clob_client = MagicMock()
    # Simulate 100ms latency for each network call
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = mocked_get_midpoint

    state_manager = MagicMock()
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-1.0)

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question="",
            is_yes=True,
            token_id=f"token_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="sig_1"
        ) for i in range(10)
    ]
    state_manager.open_positions = positions

    tm = TradeManager(clob_client, state_manager)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions())
