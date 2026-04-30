
import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Setup path to include the root directory
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_sequential_vs_parallel():
    # Mock dependencies
    mock_clob = AsyncMock()
    mock_state = MagicMock()

    # get_trailing_floor is sync in StateManager
    mock_state.get_trailing_floor.return_value = -10.0

    # update_position, update_trailing_stop, close_position are async
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()
    mock_state.close_position = AsyncMock()

    # Simulate network latency
    LATENCY = 0.1 # 100ms

    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(LATENCY)
        return 0.55

    mock_clob.get_midpoint.side_effect = mocked_get_midpoint

    # Create multiple positions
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

    # open_positions is a property in StateManager
    mock_state.open_positions = positions

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False # Ensure it calls clob.get_midpoint

    print(f"Benchmarking with {len(positions)} positions and {LATENCY*1000}ms simulated latency per request...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total duration: {duration:.4f} seconds")

    expected_sequential = len(positions) * LATENCY
    if duration >= expected_sequential:
        print(f"Confirmed: Execution is sequential (took {duration:.4f}s >= {expected_sequential}s).")
    else:
        print(f"Execution took {duration:.4f}s, which is less than sequential expected {expected_sequential}s. It might already be parallelized or mock is fast.")

if __name__ == "__main__":
    asyncio.run(benchmark_sequential_vs_parallel())
