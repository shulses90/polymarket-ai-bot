import asyncio
import time
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# Add root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.trade_manager.trade_manager import TradeManager
from services.state_manager import StateManager
from config.models import Position, PositionStatus

async def benchmark_position_updates(num_positions: int = 10, latency: float = 0.1):
    print(f"⚡ Benchmarking with {num_positions} positions and {latency*1000}ms simulated latency...")

    # Mock dependencies
    state_manager = StateManager()
    clob_client = MagicMock()

    # Simulate API latency
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(latency)
        return 0.55

    clob_client.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    # Create dummy positions
    positions = []
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Question {i}?",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100.0,
            avg_entry_price=0.50,
            cost_basis=50.0,
            current_price=0.50,
            status=PositionStatus.OPEN
        )
        positions.append(pos)
        state_manager.state.positions[pos.id] = pos

    trade_manager = TradeManager(clob_client=clob_client, state_manager=state_manager)
    trade_manager.dry_run = False # Force real-ish logic

    start_time = time.perf_counter()
    await trade_manager.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    print(f"⏱ Total time: {duration:.4f}s")
    print(f"🏃 Average per position: {duration/num_positions:.4f}s")

    # Basic check to ensure it actually did something
    for pos_id, pos in state_manager.state.positions.items():
        assert pos.current_price == 0.55

    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates())
