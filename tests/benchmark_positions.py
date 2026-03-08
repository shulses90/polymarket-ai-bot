import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Path setup
sys.path.insert(0, str(Path(__file__).parent.parent))

# We need to make sure we can import the models and services
from config.models import Position, PositionStatus
from services.trade_manager.trade_manager import TradeManager

async def benchmark():
    # Setup
    clob = MagicMock()
    # Mock midpoint to take 100ms
    async def slow_midpoint(token_id):
        await asyncio.sleep(0.1)
        return 0.55
    clob.get_midpoint = AsyncMock(side_effect=slow_midpoint)

    state = MagicMock()
    # Create 10 mock positions
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question="Test?",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        ) for i in range(10)
    ]
    state.open_positions = positions
    state.get_trailing_floor.return_value = -100.0 # Don't trigger
    state.update_position = AsyncMock()
    state.update_trailing_stop = AsyncMock()

    trade_manager = TradeManager(clob_client=clob, state_manager=state)
    trade_manager.dry_run = False

    print("Starting benchmark with 10 positions (100ms latency each)...")
    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Time taken for 10 positions: {duration:.4f}s")

    if duration >= 1.0:
        print("CONFIRMED: Sequential execution bottleneck.")
    else:
        print("Execution seems already parallelized or very fast.")

if __name__ == "__main__":
    asyncio.run(benchmark())
