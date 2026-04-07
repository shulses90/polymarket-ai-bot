
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_trade_manager():
    print("⚡ Starting TradeManager Benchmark")

    # Setup mocks
    mock_clob = MagicMock()
    # Simulate 200ms latency for each midpoint fetch
    async def slow_get_midpoint(token_id):
        await asyncio.sleep(0.2)
        return 0.65

    mock_clob.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    mock_state = MagicMock()

    # Create 10 dummy positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -100.0 # Don't trigger stop
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False # Ensure it calls get_midpoint

    # Measure sequential execution (current state)
    print(f"Checking {len(positions)} positions...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total time: {duration:.2f}s")
    print(f"Average time per position: {duration/len(positions):.2f}s")

    if duration > 2.0:
        print("❌ Performance bottleneck confirmed: Sequential I/O detected.")
    else:
        print("✅ Performance seems okay, but can still be optimized.")

if __name__ == "__main__":
    asyncio.run(benchmark_trade_manager())
