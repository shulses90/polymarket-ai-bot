
import asyncio
import time
from dataclasses import dataclass
from typing import List

@dataclass
class Position:
    id: str
    token_id: str
    avg_entry_price: float
    size: float
    current_price: float = 0.5
    unrealized_pnl: float = 0.0
    status: str = "OPEN"

async def benchmark_position_update():
    # Number of positions to simulate
    NUM_POSITIONS = 10
    LATENCY = 0.1 # 100ms per request

    print(f"Benchmarking position update for {NUM_POSITIONS} positions with {LATENCY}s latency per request...")

    # Mock positions
    positions = [
        Position(f"pos_{i}", f"token_{i}", 0.5, 100) for i in range(NUM_POSITIONS)
    ]

    # Sequential Update Simulation
    start_time = time.time()
    for p in positions:
        # Simulate API call
        await asyncio.sleep(LATENCY)
        p.current_price = 0.55
        p.unrealized_pnl = (p.current_price - p.avg_entry_price) * p.size
    sequential_time = time.time() - start_time
    print(f"Sequential Update Time: {sequential_time:.4f}s")

    # Parallel Update Simulation
    start_time = time.time()
    async def update_one(p):
        await asyncio.sleep(LATENCY)
        p.current_price = 0.55
        p.unrealized_pnl = (p.current_price - p.avg_entry_price) * p.size

    await asyncio.gather(*(update_one(p) for p in positions))
    parallel_time = time.time() - start_time
    print(f"Parallel Update Time: {parallel_time:.4f}s")

    improvement = (sequential_time - parallel_time) / sequential_time * 100
    print(f"Improvement: {improvement:.2f}%")

if __name__ == "__main__":
    asyncio.run(benchmark_position_update())
