import asyncio
import time
from typing import List, Dict, Any, Optional
from unittest.mock import MagicMock, AsyncMock

# Mocking parts of the system for standalone benchmark
class MockPosition:
    def __init__(self, id, token_id):
        self.id = id
        self.token_id = token_id
        self.current_price = 0.5
        self.avg_entry_price = 0.4
        self.size = 100
        self.unrealized_pnl = 0.0

class MockState:
    def __init__(self, positions):
        self.open_positions = positions
    async def update_position(self, p): pass
    def get_trailing_floor(self, id): return -10.0
    async def update_trailing_stop(self, id, profit): pass

class MockCLOB:
    async def get_midpoint(self, token_id):
        await asyncio.sleep(0.1)  # Simulate 100ms latency
        return 0.55

async def sequential_update(positions, clob, state):
    for position in positions:
        current_price = await clob.get_midpoint(position.token_id)
        if current_price:
            position.current_price = current_price
        position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
        await state.update_position(position)
        floor = state.get_trailing_floor(position.id)
        await state.update_trailing_stop(position.id, position.unrealized_pnl)

async def parallel_update(positions, clob, state):
    async def update_one(position):
        current_price = await clob.get_midpoint(position.token_id)
        if current_price:
            position.current_price = current_price
        position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
        await state.update_position(position)
        floor = state.get_trailing_floor(position.id)
        await state.update_trailing_stop(position.id, position.unrealized_pnl)

    await asyncio.gather(*(update_one(p) for p in positions))

async def run_benchmark():
    num_positions = 10
    positions = [MockPosition(f"pos_{i}", f"token_{i}") for i in range(num_positions)]
    clob = MockCLOB()
    state = MockState(positions)

    print(f"Benchmarking with {num_positions} positions and 100ms latency...")

    # Sequential
    start = time.perf_counter()
    await sequential_update(positions, clob, state)
    seq_time = time.perf_counter() - start
    print(f"Sequential update: {seq_time:.4f}s")

    # Parallel
    positions = [MockPosition(f"pos_{i}", f"token_{i}") for i in range(num_positions)]
    start = time.perf_counter()
    await parallel_update(positions, clob, state)
    par_time = time.perf_counter() - start
    print(f"Parallel update: {par_time:.4f}s")

    print(f"Speedup: {seq_time / par_time:.2f}x")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
