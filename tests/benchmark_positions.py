import asyncio
import time
import sys
from pathlib import Path

# Add root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

async def benchmark_positions(num_positions: int, delay: float = 0.1):
    # Setup mock components
    clob = AsyncMock()

    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(delay)
        return 0.5

    clob.get_midpoint.side_effect = mocked_get_midpoint

    state = MagicMock()
    positions = []
    for i in range(num_positions):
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
            signal_id=f"s_{i}",
            opened_at=datetime.now()
        )
        positions.append(pos)

    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # Never trigger trailing stop
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force it to call clob.get_midpoint

    print(f"Benchmarking {num_positions} positions with {delay}s delay per call...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    print(f"Time to check {num_positions} positions: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_positions(10, delay=0.1))
