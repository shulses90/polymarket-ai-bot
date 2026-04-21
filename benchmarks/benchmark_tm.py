
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark():
    # Mock CLOB client with latency
    clob = MagicMock()
    async def slow_midpoint(*args, **kwargs):
        await asyncio.sleep(0.1) # 100ms latency
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    # Mock State manager
    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id="m1",
            market_question="Q1",
            is_yes=True,
            token_id=f"t{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0 # No closure
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.4f}s")

if __name__ == "__main__":
    asyncio.run(benchmark())
