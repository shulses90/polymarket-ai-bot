import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_and_update_positions(num_positions=10, latency=0.1):
    # Mock CLOBAPIClient
    clob = MagicMock()

    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.5

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    # Mock StateManager
    state = MagicMock()
    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q_{i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(num_positions)
    ]
    state.open_positions = positions
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-1.0) # Ensure no trailing stop hit
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    print(f"Running benchmark with {num_positions} positions and {latency}s simulated latency...")
    start = time.time()
    await tm.check_and_update_positions()
    end = time.time()

    elapsed = end - start
    print(f"Time taken: {elapsed:.4f}s")
    return elapsed

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions())
