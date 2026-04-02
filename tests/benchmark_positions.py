
import asyncio
import time
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

# Mocking parts of the system for benchmark
class MockCLOB:
    async def get_midpoint(self, token_id: str):
        await asyncio.sleep(0.1)  # Simulate network latency
        return 0.5

class MockState:
    def __init__(self, positions: List[Any]):
        self.open_positions = positions

    def get_trailing_floor(self, pos_id: str):
        return -10.0 # Never trigger in benchmark

    async def update_position(self, pos):
        pass

    async def update_trailing_stop(self, pos_id, profit):
        pass

class Position:
    def __init__(self, id, token_id):
        self.id = id
        self.token_id = token_id
        self.current_price = 0.45
        self.avg_entry_price = 0.4
        self.size = 100
        self.unrealized_pnl = 0

class TradeManagerBenchmark:
    def __init__(self, clob, state):
        self.clob = clob
        self.state = state
        self.dry_run = False
        import logging
        self.logger = logging.getLogger("benchmark")

    async def check_and_update_positions_sequential(self) -> Dict[str, Any]:
        positions = self.state.open_positions
        if not positions:
            return {"checked": 0, "closed": 0}
        closed_count = 0
        for position in positions:
            if not self.dry_run:
                try:
                    current_price = await self.clob.get_midpoint(position.token_id)
                    if current_price:
                        position.current_price = current_price
                except:
                    pass
            position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
            await self.state.update_position(position)
            current_profit = position.unrealized_pnl
            floor = self.state.get_trailing_floor(position.id)
            if current_profit < floor:
                closed_count += 1
            else:
                await self.state.update_trailing_stop(position.id, current_profit)
        return {"checked": len(positions), "closed": closed_count}

    async def check_and_update_positions_parallel(self) -> Dict[str, Any]:
        positions = self.state.open_positions
        if not positions:
            return {"checked": 0, "closed": 0}

        # Parallel price fetching
        async def fetch_price(pos):
            if not self.dry_run:
                try:
                    price = await self.clob.get_midpoint(pos.token_id)
                    return pos.id, price
                except:
                    return pos.id, None
            return pos.id, None

        tasks = [fetch_price(p) for p in positions]
        prices = await asyncio.gather(*tasks)
        price_map = dict(prices)

        closed_count = 0
        for position in positions:
            current_price = price_map.get(position.id)
            if current_price:
                position.current_price = current_price

            position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
            await self.state.update_position(position)
            current_profit = position.unrealized_pnl
            floor = self.state.get_trailing_floor(position.id)
            if current_profit < floor:
                closed_count += 1
            else:
                await self.state.update_trailing_stop(position.id, current_profit)

        return {"checked": len(positions), "closed": closed_count}

async def run_benchmark():
    num_positions = 10
    positions = [Position(f"pos_{i}", f"token_{i}") for i in range(num_positions)]

    clob = MockCLOB()
    state = MockState(positions)
    benchmark = TradeManagerBenchmark(clob, state)

    print(f"Benchmarking with {num_positions} positions (100ms simulated latency per call)...")

    start_seq = time.perf_counter()
    await benchmark.check_and_update_positions_sequential()
    end_seq = time.perf_counter()
    print(f"Sequential time: {end_seq - start_seq:.4f}s")

    start_par = time.perf_counter()
    await benchmark.check_and_update_positions_parallel()
    end_par = time.perf_counter()
    print(f"Parallel time: {end_par - start_par:.4f}s")

    improvement = (end_seq - start_seq) - (end_par - start_par)
    print(f"Improvement: {improvement:.4f}s ({(improvement/(end_seq - start_seq))*100:.1f}%)")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
