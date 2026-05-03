import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add root to sys.path
sys.path.append(os.getcwd())

from config.models import Position, PositionStatus
from services.trade_manager.trade_manager import TradeManager

async def slow_midpoint(*args, **kwargs):
    await asyncio.sleep(0.1)
    return 0.5

async def benchmark_trade_manager():
    clob = MagicMock()
    clob.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    state = MagicMock()
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    # 10 open positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"p{i}", market_id="m1", market_question="Q",
            is_yes=True, token_id=f"t{i}", size=100,
            avg_entry_price=0.4, cost_basis=40, current_price=0.4,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    state.open_positions = positions
    state.get_trailing_floor.return_value = -100 # No stop triggered

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Checking {len(positions)} positions in parallel (Bolt optimization)...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()
    print(f"Parallel check time: {end_time - start_time:.4f}s")
    print(f"Expected sequential time was: ~{len(positions) * 0.1:.1f}s")

if __name__ == "__main__":
    asyncio.run(benchmark_trade_manager())
