import asyncio
import unittest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

# Mock modules that might be missing or cause issues
import sys
sys.modules['httpx'] = MagicMock()
sys.modules['pydantic'] = MagicMock()
sys.modules['pydantic_settings'] = MagicMock()
sys.modules['aiofiles'] = MagicMock()

# Mock config
mock_config = MagicMock()
mock_config.get_app_config.return_value = MagicMock(DRY_RUN=False)
mock_config.get_trading_config.return_value = MagicMock()
sys.modules['config.config'] = mock_config

from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

class TestTradeManagerBolt(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_clob = AsyncMock()
        self.mock_state = MagicMock()
        # Mocking async methods of state
        self.mock_state.update_position = AsyncMock()
        self.mock_state.update_trailing_stop = AsyncMock()
        self.mock_state.add_position = AsyncMock()
        self.mock_state.close_position = AsyncMock()
        self.mock_state.save = AsyncMock()

        self.tm = TradeManager(clob_client=self.mock_clob, state_manager=self.mock_state)
        self.tm.dry_run = False

    async def test_check_and_update_positions_parallel(self):
        # Setup mock positions
        p1 = Position(id="p1", market_id="m1", market_question="q1", is_yes=True,
                      token_id="t1", size=100, avg_entry_price=0.5, cost_basis=50,
                      current_price=0.5, status=PositionStatus.OPEN)
        p2 = Position(id="p2", market_id="m2", market_question="q2", is_yes=True,
                      token_id="t2", size=100, avg_entry_price=0.5, cost_basis=50,
                      current_price=0.5, status=PositionStatus.OPEN)

        self.mock_state.open_positions = [p1, p2]
        self.mock_clob.get_midpoint.side_effect = [0.6, 0.4]
        self.mock_state.get_trailing_floor.return_value = -100.0 # No stop loss

        result = await self.tm.check_and_update_positions()

        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["closed"], 0)
        self.assertEqual(p1.current_price, 0.6)
        self.assertEqual(p2.current_price, 0.4)
        self.assertEqual(self.mock_clob.get_midpoint.call_count, 2)
        self.assertEqual(self.mock_state.update_position.call_count, 2)

    async def test_check_and_update_positions_stop_loss(self):
        # p1 will trigger stop loss
        p1 = Position(id="p1", market_id="m1", market_question="q1", is_yes=True,
                      token_id="t1", size=100, avg_entry_price=0.5, cost_basis=50,
                      current_price=0.5, status=PositionStatus.OPEN)

        self.mock_state.open_positions = [p1]
        self.mock_clob.get_midpoint.return_value = 0.3
        self.mock_state.get_trailing_floor.return_value = 0.0 # Profit < 0 triggers stop loss
        self.mock_state.get_position.return_value = p1

        # Mock close_position calls
        self.tm.close_position = AsyncMock(return_value=MagicMock(success=True))

        result = await self.tm.check_and_update_positions()

        self.assertEqual(result["checked"], 1)
        self.assertEqual(result["closed"], 1)
        self.tm.close_position.assert_called_once_with("p1", reason="trailing_stop")

if __name__ == "__main__":
    unittest.main()
