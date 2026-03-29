
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

class TestTradeManagerOptimization(unittest.IsolatedAsyncioTestCase):
    async def test_check_and_update_positions_parallel(self):
        # Setup mocks
        mock_clob = MagicMock()
        # Mock get_midpoint to return price after 0.1s delay
        async def mock_get_midpoint(token_id):
            await asyncio.sleep(0.1)
            if token_id == "fail_token":
                raise Exception("API error")
            return 0.60

        mock_clob.get_midpoint = AsyncMock(side_effect=mock_get_midpoint)

        mock_state = MagicMock()

        # Mock positions
        pos1 = Position(id="pos1", market_id="m1", market_question="Q1", is_yes=True,
                        token_id="tok1", size=100, avg_entry_price=0.50, cost_basis=50.0,
                        current_price=0.50, status=PositionStatus.OPEN)
        pos2 = Position(id="pos2", market_id="m2", market_question="Q2", is_yes=True,
                        token_id="fail_token", size=100, avg_entry_price=0.50, cost_basis=50.0,
                        current_price=0.50, status=PositionStatus.OPEN)

        mock_state.open_positions = [pos1, pos2]
        mock_state.update_position = AsyncMock()
        mock_state.get_trailing_floor.return_value = -10.0 # No TS triggered
        mock_state.update_trailing_stop = AsyncMock()

        # Initialize TradeManager
        tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
        tm.dry_run = False

        # Execution
        import time
        start = time.time()
        result = await tm.check_and_update_positions()
        duration = time.time() - start

        # Verification
        # Should take ~0.1s (parallel), not ~0.2s (sequential)
        self.assertLess(duration, 0.15)

        # Result checks
        self.assertEqual(result["checked"], 2)

        # Check that pos1 was updated with new price
        self.assertAlmostEqual(pos1.current_price, 0.60)
        self.assertAlmostEqual(pos1.unrealized_pnl, 10.0) # (0.60 - 0.50) * 100

        # Check that pos2 (failed fetch) was NOT updated
        self.assertEqual(pos2.current_price, 0.50)
        self.assertEqual(pos2.unrealized_pnl, 0.0)

        # Ensure state updates were called
        self.assertEqual(mock_state.update_position.call_count, 2)
        self.assertEqual(mock_state.update_trailing_stop.call_count, 2)

if __name__ == "__main__":
    unittest.main()
