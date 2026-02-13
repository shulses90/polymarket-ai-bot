import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus
from datetime import datetime

logging.basicConfig(level=logging.INFO)

async def benchmark():
    # Setup
    state_manager = StateManager()
    clob_client = MagicMock()

    # Mock get_midpoint to take 200ms
    async def slow_midpoint(token_id):
        await asyncio.sleep(0.2)
        return 0.5

    clob_client.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Force calling get_midpoint

    # Add 10 positions
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN,
            opened_at=datetime.now(),
            strategy="test"
        )
        await state_manager.add_position(pos)

    print(f"Checking {len(state_manager.open_positions)} positions in parallel...")

    start_time = time.time()
    await trade_manager.check_and_update_positions()
    end_time = time.time()

    print(f"Parallel check took: {end_time - start_time:.2f} seconds")
    print(f"Expected time should be close to 0.20 seconds (instead of 2.0 seconds)")

if __name__ == "__main__":
    asyncio.run(benchmark())
