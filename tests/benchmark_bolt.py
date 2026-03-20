
import asyncio
import time
import sys
from pathlib import Path
from dataclasses import dataclass

# Add root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.models import Position, PositionStatus
from services.trade_manager.trade_manager import TradeManager

class MockCLOB:
    def __init__(self, latency=0.2):
        self.latency = latency
    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.55
    async def close(self):
        pass

class MockState:
    def __init__(self, positions):
        self.open_positions = positions
        self.trailing_floors = {}
    async def update_position(self, pos):
        await asyncio.sleep(0.001) # Small delay for lock simulation
    def get_trailing_floor(self, id):
        return -100.0
    async def update_trailing_stop(self, id, profit):
        await asyncio.sleep(0.001)

async def run_benchmark():
    num_positions = 10
    latency = 0.2

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]

    clob = MockCLOB(latency=latency)
    state = MockState(positions)
    # Corrected instantiation (positional arguments or correct names)
    trade_manager = TradeManager(clob, state)
    trade_manager.dry_run = False # Force it to call get_midpoint

    print(f"Benchmarking check_and_update_positions with {num_positions} positions and {latency}s latency...")

    start = time.time()
    result = await trade_manager.check_and_update_positions()
    end = time.time()

    elapsed = end - start
    print(f"Result: {result}")
    print(f"Time taken: {elapsed:.2f}s")

    expected_sequential = num_positions * latency
    print(f"Expected sequential time: ~{expected_sequential:.2f}s")

    if elapsed < expected_sequential * 0.7:
        print("⚡ Optimization detected! (Parallel)")
    else:
        print("🐢 Sequential execution detected.")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
