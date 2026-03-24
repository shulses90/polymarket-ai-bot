import asyncio
import time
import logging
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("benchmark")

async def benchmark_position_updates(num_positions=10, latency_ms=100):
    """
    Benchmarks the performance of check_and_update_positions.
    """
    # 1. Setup mocks
    mock_clob = MagicMock()

    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency_ms / 1000)
        return 0.55

    mock_clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    mock_state = MagicMock()

    # Create dummy positions
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}?",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
        )
        positions.append(pos)

    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -10.0 # No trigger
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    # 2. Initialize TradeManager
    # Use a mock app_config to ensure dry_run is False (so it calls clob)
    mock_app_config = MagicMock()
    mock_app_config.DRY_RUN = False

    with MagicMock() as mock_get_app_config:
        import services.trade_manager.trade_manager as tm_module
        original_get_app_config = tm_module.get_app_config
        tm_module.get_app_config = lambda: mock_app_config

        trade_manager = TradeManager(clob_client=mock_clob, state_manager=mock_state)

        # 3. Measure execution time
        logger.info(f"Starting benchmark with {num_positions} positions and {latency_ms}ms simulated latency...")
        start_time = time.perf_counter()

        result = await trade_manager.check_and_update_positions()

        end_time = time.perf_counter()
        duration = end_time - start_time

        logger.info(f"Updated {result['checked']} positions in {duration:.4f} seconds")

        # Verification of correctness
        for pos in positions:
            if pos.current_price != 0.55:
                logger.error(f"Position {pos.id} price not updated! Current: {pos.current_price}")
            if pos.unrealized_pnl != (0.55 - 0.50) * 100.0:
                logger.error(f"Position {pos.id} P&L not updated! P&L: {pos.unrealized_pnl}")

        # Restore original get_app_config
        tm_module.get_app_config = original_get_app_config

    return duration

if __name__ == "__main__":
    duration = asyncio.run(benchmark_position_updates())
    print(f"\nRESULT_DURATION: {duration:.4f}")
