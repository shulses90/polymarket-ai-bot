import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from services.polymarket.clob_client import CLOBAPIClient
from config.models import Position, PositionStatus

async def run_benchmark():
    # Setup mocks
    clob_client = MagicMock(spec=CLOBAPIClient)

    # Mock get_midpoint with a 100ms delay
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)
    clob_client.close = AsyncMock()

    state_manager = MagicMock(spec=StateManager)
    state_manager.save = AsyncMock()

    # Setup 10 positions
    positions = []
    for i in range(10):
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
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = 0.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Force it to call get_midpoint

    print(f"Benchmarking check_and_update_positions with 10 positions (100ms latency per call)...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    if duration > 1.0:
        print("Performance: SEQUENTIAL (Expected for current implementation)")
    else:
        print("Performance: PARALLEL (Optimization already present or unexpected result)")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
