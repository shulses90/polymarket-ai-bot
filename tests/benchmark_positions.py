
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_positions():
    # Mock dependencies
    clob = MagicMock()
    # Simulate network latency
    async def mock_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state = MagicMock()

    # Create 10 dummy positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.4,
            cost_basis=40.0,
            current_price=0.4,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # No trailing stop triggered
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)
    tm.dry_run = False

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_positions())
