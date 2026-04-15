
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock

# Mock classes to simulate the environment
class Position:
    def __init__(self, id, token_id):
        self.id = id
        self.token_id = token_id
        self.current_price = 0.5
        self.avg_entry_price = 0.5
        self.size = 100
        self.unrealized_pnl = 0

class TradeManager:
    def __init__(self, clob, state):
        self.clob = clob
        self.state = state
        self.dry_run = False
        self.logger = MagicMock()

    async def close_position(self, pos_id, reason):
        pass

    async def check_and_update_positions_sequential(self):
        positions = self.state.open_positions
        if not positions:
            return {"checked": 0, "closed": 0}

        closed_count = 0
        for position in positions:
            # Simulate network latency
            current_price = await self.clob.get_midpoint(position.token_id)
            if current_price:
                position.current_price = current_price

            position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
            await self.state.update_position(position)

            current_profit = position.unrealized_pnl
            floor = self.state.get_trailing_floor(position.id)

            if current_profit < floor:
                await self.close_position(position.id, reason="trailing_stop")
                closed_count += 1
            else:
                await self.state.update_trailing_stop(position.id, current_profit)

        return {"checked": len(positions), "closed": closed_count}

    async def check_and_update_positions_parallel(self):
        positions = self.state.open_positions
        if not positions:
            return {"checked": 0, "closed": 0}

        # 1. Fetch all prices concurrently
        async def fetch_price(pos):
            try:
                price = await self.clob.get_midpoint(pos.token_id)
                return pos, price
            except Exception:
                return pos, None

        results = await asyncio.gather(*(fetch_price(p) for p in positions), return_exceptions=True)

        closed_count = 0
        for res in results:
            if isinstance(res, Exception) or res is None:
                continue

            position, current_price = res
            if current_price:
                position.current_price = current_price

            position.unrealized_pnl = (position.current_price - position.avg_entry_price) * position.size
            await self.state.update_position(position)

            current_profit = position.unrealized_pnl
            floor = self.state.get_trailing_floor(position.id)

            if current_profit < floor:
                await self.close_position(position.id, reason="trailing_stop")
                closed_count += 1
            else:
                await self.state.update_trailing_stop(position.id, current_profit)

        return {"checked": len(positions), "closed": closed_count}

async def run_benchmark():
    # Setup
    clob = MagicMock()
    async def get_midpoint_mock(token_id):
        await asyncio.sleep(0.1) # 100ms latency
        return 0.55
    clob.get_midpoint = get_midpoint_mock

    state = MagicMock()
    state.open_positions = [Position(f"pos_{i}", f"tok_{i}") for i in range(10)]
    state.update_position = AsyncMock()
    state.get_trailing_floor.return_value = -10.0
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob, state)

    print(f"Benchmarking with {len(state.open_positions)} positions and 100ms latency per request...")

    # Sequential
    start = time.perf_counter()
    await tm.check_and_update_positions_sequential()
    sequential_time = time.perf_counter() - start
    print(f"Sequential: {sequential_time:.4f}s")

    # Parallel
    start = time.perf_counter()
    await tm.check_and_update_positions_parallel()
    parallel_time = time.perf_counter() - start
    print(f"Parallel: {parallel_time:.4f}s")

    improvement = (sequential_time - parallel_time) / sequential_time * 100
    print(f"Improvement: {improvement:.2f}%")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
