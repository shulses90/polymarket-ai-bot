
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

class MockState:
    def __init__(self, positions):
        self.open_positions = positions
        self.update_position = AsyncMock()
        self.get_trailing_floor = MagicMock(return_value=-100.0)
        self.update_trailing_stop = AsyncMock()

async def benchmark_check_and_update_positions(num_positions=10, latency=0.1):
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
            strategy="test",
            signal_id="sig_test"
        ) for i in range(num_positions)
    ]

    clob = MockCLOBClient(latency=latency)
    state = MockState(positions)

    # We need to mock get_trading_config and get_app_config because TradeManager calls them
    # But for a simple benchmark, we can just inject mocks into the instance
    manager = TradeManager(clob_client=clob, state_manager=state)
    manager.dry_run = False

    start_time = time.perf_counter()
    await manager.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Checked {num_positions} positions with {latency}s latency.")
    print(f"Total duration: {duration:.4f}s")
    return duration

if __name__ == "__main__":
    print("Running initial benchmark...")
    asyncio.run(benchmark_check_and_update_positions())
