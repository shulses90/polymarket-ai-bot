import asyncio
import time
import unittest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

# Mocking dependencies before importing TradeManager if needed,
# but let's try importing directly and mocking methods.
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus, MarketCategory

class MockCLOBClient:
    async def get_midpoint(self, token_id):
        await asyncio.sleep(0.1)  # Simulate 100ms latency
        return 0.55

class MockStateManager:
    def __init__(self, positions):
        self.open_positions = positions

    async def update_position(self, position):
        pass

    def get_trailing_floor(self, position_id):
        return -10.0 # Very low floor so it's never triggered in benchmark

    async def update_trailing_stop(self, position_id, profit):
        pass

async def run_benchmark():
    # Setup 10 positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}?",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}"
        )
        positions.append(pos)

    clob = MockCLOBClient()
    state = MockStateManager(positions)

    # We need to mock get_trading_config and get_app_config because TradeManager calls them in __init__
    import services.trade_manager.trade_manager as tm_module
    original_get_trading_config = tm_module.get_trading_config
    original_get_app_config = tm_module.get_app_config

    tm_module.get_trading_config = MagicMock()
    tm_module.get_app_config = MagicMock()
    tm_module.get_app_config.return_value.DRY_RUN = False

    manager = TradeManager(clob_client=clob, state_manager=state)

    print(f"Benchmarking with {len(positions)} positions...")
    start_time = time.time()

    result = await manager.check_and_update_positions()

    end_time = time.time()
    duration = end_time - start_time

    print(f"Checked: {result['checked']}")
    print(f"Time taken: {duration:.2f} seconds")

    # Restore
    tm_module.get_trading_config = original_get_trading_config
    tm_module.get_app_config = original_get_app_config

    return duration

if __name__ == "__main__":
    asyncio.run(run_benchmark())
