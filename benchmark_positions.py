
import asyncio
import time
import logging
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta
from pathlib import Path

# Setup logging to be quiet
logging.basicConfig(level=logging.ERROR)

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark():
    # Number of positions to benchmark
    NUM_POSITIONS = 10
    LATENCY = 0.1  # 100ms simulated network latency

    # Mock CLOBAPIClient
    mock_clob = AsyncMock()
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(LATENCY)
        return 0.55
    mock_clob.get_midpoint.side_effect = mocked_get_midpoint

    # Mock StateManager
    mock_state = MagicMock()
    positions = []
    for i in range(NUM_POSITIONS):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        )
        positions.append(pos)

    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -10.0 # No stop triggered
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    # Initialize TradeManager with mocks
    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False # Force it to call clob

    print(f"Benchmarking check_and_update_positions with {NUM_POSITIONS} positions...")
    print(f"Simulated network latency: {LATENCY}s per request")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total time: {duration:.4f} seconds")

    # Verification
    expected_min_time = NUM_POSITIONS * LATENCY
    print(f"Expected minimum time (sequential): {expected_min_time:.1f}s")

    if duration >= expected_min_time:
        print("RESULT: Execution appears to be SEQUENTIAL")
    else:
        print("RESULT: Execution appears to be PARALLEL")

if __name__ == "__main__":
    asyncio.run(benchmark())
