import asyncio
import time
import os
import sys
from typing import List, Dict, Any, Optional
from unittest.mock import MagicMock, AsyncMock

# Mock modules that might be missing or cause issues
sys.modules['httpx'] = MagicMock()
sys.modules['pydantic'] = MagicMock()
sys.modules['pydantic_settings'] = MagicMock()
sys.modules['aiofiles'] = MagicMock()

# Add root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock config before importing TradeManager
mock_config = MagicMock()
mock_config.get_app_config.return_value = MagicMock(DRY_RUN=False)
mock_config.get_trading_config.return_value = MagicMock()
sys.modules['config.config'] = mock_config

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Mock dependencies
class MockCLOB:
    def __init__(self, latency=0.1):
        self.latency = latency
    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)  # Simulate latency
        return 0.55
    async def sell_position(self, **kwargs): pass
    async def close(self): pass

class MockState:
    def __init__(self, positions):
        self.open_positions = positions
    async def update_position(self, p): pass
    def get_trailing_floor(self, id): return -10.0
    async def update_trailing_stop(self, id, profit): pass
    async def save(self): pass

async def run_benchmark():
    num_positions = 10
    latency = 0.1
    print(f"Benchmarking TradeManager with {num_positions} positions and {latency*1000}ms latency...")

    clob = MockCLOB(latency=latency)
    tm = TradeManager(clob_client=clob)

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question="?",
            is_yes=True,
            token_id=f"t_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]

    state = MockState(positions)
    tm.state = state

    # Run check_and_update_positions
    start = time.perf_counter()
    result = await tm.check_and_update_positions()
    end = time.perf_counter()

    print(f"Time taken: {end - start:.4f}s")
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
