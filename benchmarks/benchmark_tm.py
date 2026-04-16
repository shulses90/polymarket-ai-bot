
import asyncio
import time
import unittest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

class MockCLOBClient:
    def __init__(self, latency=0.1):
        self.latency = latency

    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.5

class MockStateManager:
    def __init__(self, positions):
        self.open_positions = positions

    async def update_position(self, position):
        pass

    def get_trailing_floor(self, position_id):
        return -100.0  # Never trigger in benchmark

    async def update_trailing_stop(self, position_id, profit):
        pass

async def run_benchmark():
    num_positions = 10
    latency = 0.1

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
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        ) for i in range(num_positions)
    ]

    mock_clob = MockCLOBClient(latency=latency)
    mock_state = MockStateManager(positions)

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False  # Ensure it calls get_midpoint

    print(f"Benchmarking check_and_update_positions with {num_positions} positions and {latency}s latency...")

    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")

    expected_sequential = num_positions * latency
    print(f"Expected sequential time: ~{expected_sequential:.2f}s")

    if duration < latency * 1.5:
        print("PASS: Likely running in parallel!")
    else:
        print("FAIL: Likely running sequentially.")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
