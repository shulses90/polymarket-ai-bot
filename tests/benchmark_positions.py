import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def mock_get_midpoint(token_id):
    await asyncio.sleep(0.1)  # Simulate network latency
    return 0.5

async def benchmark_position_updates(num_positions=10):
    # Setup mocks
    clob_client = MagicMock()
    clob_client.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

    # Mock app config for dry_run = False
    app_config = MagicMock()
    app_config.DRY_RUN = False

    state_manager = StateManager()

    # Add dummy positions
    for i in range(num_positions):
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
        await state_manager.add_position(pos)

    with MagicMock() as mock_get_app_config:
        import config.config
        config.config.get_app_config = MagicMock(return_value=app_config)

        trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
        trade_manager.dry_run = False # Ensure it's false

        start_time = time.time()
        await trade_manager.check_and_update_positions()
        end_time = time.time()

        duration = end_time - start_time
        print(f"Updated {num_positions} positions in {duration:.4f} seconds")
        return duration

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates(10))
