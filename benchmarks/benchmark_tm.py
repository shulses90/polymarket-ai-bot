
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Mock setup
class MockCLOB:
    def __init__(self, latency=0.1):
        self.latency = latency
    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.55

class MockState:
    def __init__(self, positions):
        self.open_positions = positions
    async def update_position(self, pos):
        pass
    def get_trailing_floor(self, pos_id):
        return -100.0  # Never trigger
    async def update_trailing_stop(self, pos_id, profit):
        pass

async def run_benchmark():
    num_positions = 10
    latency = 0.1

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id="s1"
        ) for i in range(num_positions)
    ]

    clob = MockCLOB(latency=latency)
    state = MockState(positions)

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force real-ish calls

    print(f"Benchmarking check_and_update_positions with {num_positions} positions and {latency}s latency...")

    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    duration = end - start
    print(f"Duration: {duration:.4f}s")

    expected_sequential = num_positions * latency
    print(f"Expected sequential: ~{expected_sequential:.1f}s")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
