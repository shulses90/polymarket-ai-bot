
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark():
    # Setup
    state = StateManager()
    clob = AsyncMock()

    # Mock midpoint price with some latency
    async def mock_midpoint(token_id):
        await asyncio.sleep(0.1) # 100ms latency
        return 0.55

    clob.get_midpoint.side_effect = mock_midpoint

    trade_manager = TradeManager(clob_client=clob, state_manager=state)
    trade_manager.dry_run = False

    # Create 10 mock positions
    for i in range(10):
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
            status=PositionStatus.OPEN
        )
        await state.add_position(pos)

    print(f"Benchmarking with {len(state.open_positions)} positions...")

    start_time = time.time()
    result = await trade_manager.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Duration: {duration:.4f} seconds")
    print(f"Checked: {result['checked']}, Closed: {result['closed']}")

if __name__ == "__main__":
    asyncio.run(benchmark())
