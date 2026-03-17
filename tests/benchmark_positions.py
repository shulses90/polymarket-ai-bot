
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus
from datetime import datetime

class MockCLOBClient:
    def __init__(self, latency=0.2):
        self.latency = latency

    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.55

async def run_benchmark(num_positions=10, latency=0.2):
    print(f"Running benchmark with {num_positions} positions and {latency}s latency per fetch...")

    mock_clob = MockCLOBClient(latency=latency)
    mock_state = MagicMock()
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN,
            opened_at=datetime.now()
        )
        positions.append(pos)

    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -100.0 # No trailing stop trigger

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False # Force use of clob client

    start_time = time.perf_counter()
    result = await tm.check_and_update_positions()
    end_time = time.perf_counter()

    total_time = end_time - start_time
    print(f"Checked {result['checked']} positions in {total_time:.4f} seconds")
    return total_time

if __name__ == "__main__":
    asyncio.run(run_benchmark())
