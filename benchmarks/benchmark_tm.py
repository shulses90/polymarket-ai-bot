
import asyncio
import time
import logging
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("benchmark")

class MockCLOBClient:
    def __init__(self, latency=0.1):
        self.latency = latency

    async def get_midpoint(self, token_id):
        await asyncio.sleep(self.latency)
        return 0.55

class MockStateManager:
    def __init__(self):
        self.open_positions = []
        self.trailing_floors = {}

    async def update_position(self, position):
        pass

    def get_trailing_floor(self, position_id):
        return self.trailing_floors.get(position_id, 0.0)

    async def update_trailing_stop(self, position_id, current_profit):
        pass

async def run_benchmark(num_positions=10, latency=0.1):
    clob = MockCLOBClient(latency=latency)
    state = MockStateManager()

    # Create mock positions
    for i in range(num_positions):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Question {i}",
            is_yes=True,
            token_id=f"token_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        state.open_positions.append(pos)

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    logger.info(f"Starting benchmark with {num_positions} positions and {latency}s latency per call")

    start_time = time.perf_counter()
    result = await tm.check_and_update_positions()
    end_time = time.perf_counter()

    duration = end_time - start_time
    logger.info(f"Finished benchmark in {duration:.4f} seconds")
    logger.info(f"Result: {result}")

    return duration

if __name__ == "__main__":
    asyncio.run(run_benchmark())
