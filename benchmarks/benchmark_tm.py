
import asyncio
import time
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add current directory to path to allow imports
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

class MockCLOB:
    def __init__(self, latency=0.1):
        self.latency = latency

    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.5

async def benchmark():
    # Setup
    num_positions = 10
    latency = 0.1
    clob = MockCLOB(latency=latency)
    state = MagicMock()

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]

    state.open_positions = positions
    state.get_trailing_floor.return_value = -10.0 # No trailing stop triggered
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Benchmarking with {num_positions} positions and {latency}s latency per call...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Execution time: {duration:.4f}s")

    expected_sequential = num_positions * latency
    print(f"Expected sequential time: ~{expected_sequential:.1f}s")

if __name__ == "__main__":
    asyncio.run(benchmark())
