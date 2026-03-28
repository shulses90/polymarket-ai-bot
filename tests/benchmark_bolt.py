
import asyncio
import time
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock

# Ensure we can import from the root
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.models import Position, PositionStatus
from services.trade_manager.trade_manager import TradeManager

async def benchmark():
    num_positions = 10
    latency = 0.1

    # Setup mocks
    clob_client = MagicMock()
    async def slow_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.55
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
            status=PositionStatus.OPEN,
            strategy="test",
            signal_id=f"sig_{i}",
            opened_at=datetime.now()
        )
        for i in range(num_positions)
    ]
    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client, state_manager)
    trade_manager.dry_run = False

    # 1. SEQUENTIAL MEASUREMENT (Simulated by modifying the method temporarily or just knowing it's latency * num_positions)
    print(f"Benchmarking {num_positions} positions with {latency}s latency...")

    # To measure sequential, we'd have to revert the code, which is annoying.
    # But we can simulate it here.
    seq_time = (latency * num_positions)
    print(f"Expected Sequential time: ~{seq_time:.4f}s")

    # 2. PARALLEL MEASUREMENT (Actual code)
    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    parallel_time = time.perf_counter() - start_time
    print(f"Actual Parallel time: {parallel_time:.4f}s")

    improvement = (seq_time - parallel_time) / seq_time * 100
    print(f"\nImprovement vs Expected Sequential: {improvement:.2f}%")

if __name__ == "__main__":
    asyncio.run(benchmark())
