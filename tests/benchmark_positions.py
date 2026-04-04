import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
import uuid

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Configure logging to be minimal
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("benchmark")

async def mock_get_midpoint(token_id):
    """Simulate network latency of 100ms per request"""
    await asyncio.sleep(0.1)
    return 0.5

async def run_benchmark(num_positions=10):
    # Setup mocks
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    state_manager = MagicMock()

    # Create dummy positions
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}"
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.update_position = AsyncMock()
    state_manager.get_trailing_floor = MagicMock(return_value=-100.0) # No trailing stop trigger
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Ensure it calls get_midpoint

    logger.info(f"Starting benchmark with {num_positions} positions (simulated 100ms latency each)...")
    start_time = time.perf_counter()

    result = await trade_manager.check_and_update_positions()

    end_time = time.perf_counter()
    duration = end_time - start_time

    logger.info(f"Benchmark completed in {duration:.4f} seconds")
    logger.info(f"Processed {result['checked']} positions")

    return duration

if __name__ == "__main__":
    asyncio.run(run_benchmark())
