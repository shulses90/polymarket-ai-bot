
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

async def benchmark_check_and_update_positions(num_positions=10, latency=0.2):
    # Setup mocks
    clob_client = AsyncMock()
    state_manager = MagicMock() # Use MagicMock for non-async methods

    # Simulate API latency
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.55

    clob_client.get_midpoint.side_effect = mocked_get_midpoint

    # Create dummy positions
    positions = [
        Position(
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
        ) for i in range(num_positions)
    ]

    state_manager.open_positions = positions
    state_manager.get_trailing_floor.return_value = -10.0 # Never trigger for benchmark
    state_manager.update_position = AsyncMock()
    state_manager.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob_client, state_manager=state_manager)
    tm.dry_run = False # Ensure it calls the mocked clob_client

    print(f"Benchmarking with {num_positions} positions and {latency}s latency...")
    start_time = time.perf_counter()
    await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"Duration: {duration:.2f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_check_and_update_positions())
