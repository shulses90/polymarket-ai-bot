
import asyncio
import time
import sys
import os

# Add the current directory to sys.path to import modules
sys.path.append(os.getcwd())

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

class MockCLOB:
    async def get_midpoint(self, token_id):
        # Simulate network latency
        await asyncio.sleep(0.1)
        return 0.5

class MockState:
    def __init__(self):
        self.open_positions = []
    async def update_position(self, position):
        pass
    def get_trailing_floor(self, pos_id):
        return -100.0
    async def update_trailing_stop(self, pos_id, profit):
        pass

async def benchmark():
    clob = MockCLOB()
    state = MockState()
    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False # Force mock calls

    # Create 10 mock positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state.open_positions = positions

    print(f"Benchmarking check_and_update_positions with {len(positions)} positions...")
    start = time.perf_counter()
    await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(benchmark())
