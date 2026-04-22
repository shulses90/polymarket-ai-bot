import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Configure logging to be quiet during benchmark
logging.basicConfig(level=logging.ERROR)

async def benchmark_check_and_update_positions(num_positions=10, latency=0.1):
    print(f"Benchmarking check_and_update_positions with {num_positions} positions and {latency}s latency...")

    # Mock CLOBAPIClient
    mock_clob = AsyncMock()
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.55
    mock_clob.get_midpoint = mocked_get_midpoint

    # Mock StateManager
    mock_state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]
    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -10.0  # Ensure no positions are closed
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    # Mock Configs
    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False  # Ensure it calls get_midpoint

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    print(f"Elapsed time: {elapsed:.4f}s")
    return elapsed

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions())
