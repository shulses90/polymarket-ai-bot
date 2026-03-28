
import asyncio
import time
import logging
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock

# Mocking dependencies before importing TradeManager
import sys
from types import ModuleType

# Create dummy modules for missing dependencies if needed
def mock_module(name):
    m = ModuleType(name)
    sys.modules[name] = m
    return m

# Mocking config and models
mock_config = mock_module("config.config")
mock_config.get_trading_config = MagicMock()
mock_config.get_app_config = MagicMock()
mock_config.get_polymarket_config = MagicMock()

mock_models = mock_module("config.models")
mock_models.OrderSide = MagicMock()
mock_models.OrderType = MagicMock()
mock_models.PositionStatus = MagicMock()
mock_models.PositionStatus.OPEN = "OPEN"
mock_models.PositionStatus.CLOSED = "CLOSED"

# Also mock Polymarket clients
mock_clob = mock_module("services.polymarket.clob_client")
mock_clob.CLOBAPIClient = MagicMock()

from services.trade_manager.trade_manager import TradeManager
from config.models import Position

async def benchmark_position_updates(num_positions=10, latency=0.1):
    print(f"Benchmarking {num_positions} positions with {latency}s latency...")

    # Setup mocks
    clob_client = MagicMock()
    # Simulate network latency in get_midpoint
    async def slow_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.5
    clob_client.get_midpoint = AsyncMock(side_effect=slow_get_midpoint)

    state_manager = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"market_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status="OPEN",
            strategy="test",
            signal_id=f"sig_{i}",
            opened_at=datetime.now()
        )
        for i in range(num_positions)
    ]
    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # No trailing stop trigger
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client, state_manager)
    trade_manager.dry_run = False # Force "network" calls

    start_time = time.perf_counter()
    result = await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Total time: {duration:.4f}s")
    print(f"Checked: {result['checked']}, Closed: {result['closed']}")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates())
