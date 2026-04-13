import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta
from typing import Dict, Any

import sys
import os
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_sequential_vs_parallel():
    # Mock dependencies
    clob = MagicMock()
    # Simulate network latency of 100ms
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.5

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()

    # Create 10 dummy positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}?",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.45,
            cost_basis=45.0,
            current_price=0.45,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}",
            opened_at=datetime.now()
        )
        positions.append(pos)

    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-100.0) # No trailing stop triggered
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force use of clob.get_midpoint

    print(f"Benchmarking with {len(positions)} positions and 100ms simulated latency...")

    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Cycle time: {duration:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark_sequential_vs_parallel())
