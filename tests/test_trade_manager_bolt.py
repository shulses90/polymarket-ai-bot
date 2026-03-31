import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup positions
    pos1 = Position(
        id="pos_1",
        market_id="mkt_1",
        market_question="Q1",
        is_yes=True,
        token_id="tok_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        strategy="test",
        signal_id="sig_1"
    )
    pos2 = Position(
        id="pos_2",
        market_id="mkt_2",
        market_question="Q2",
        is_yes=True,
        token_id="tok_2",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        strategy="test",
        signal_id="sig_2"
    )

    positions = [pos1, pos2]

    # Mock dependencies
    mock_clob = MagicMock()
    mock_clob.get_midpoint = AsyncMock(side_effect=[0.6, 0.4])

    mock_state = MagicMock()
    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -1.0
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    # Mock config
    with patch("services.trade_manager.trade_manager.get_app_config") as mock_get_app_config:
        mock_get_app_config.return_value.DRY_RUN = False

        manager = TradeManager(clob_client=mock_clob, state_manager=mock_state)
        # Patch close_position on the instance
        manager.close_position = AsyncMock(return_value=MagicMock(success=True))

        # Run the method
        result = await manager.check_and_update_positions()

        # Verifications
        assert result["checked"] == 2
        # Use approx for float comparisons
        from pytest import approx
        assert pos1.current_price == approx(0.6)
        assert pos2.current_price == approx(0.4)

        # Verify get_midpoint was called for both
        assert mock_clob.get_midpoint.call_count == 2
        mock_clob.get_midpoint.assert_any_call("tok_1")
        mock_clob.get_midpoint.assert_any_call("tok_2")

        # Verify state updates
        assert mock_state.update_position.call_count == 2
        # Both positions have profit >= floor because floor is -1.0
        # pos1 profit: (0.6 - 0.5) * 100 = 10
        # pos2 profit: (0.4 - 0.5) * 100 = -10
        # Wait, if floor is -1.0, -10 < -1.0 is TRUE, so it triggers trailing stop.
        # Actually PnL is (current - entry) * size
        # pos2: (0.4 - 0.5) * 100 = -10.0
        # floor: -1.0
        # -10.0 < -1.0 is True.

        assert mock_state.update_trailing_stop.call_count == 1
        assert manager.close_position.call_count == 1

@pytest.mark.asyncio
async def test_check_and_update_positions_with_exception():
    # Setup positions
    pos1 = Position(
        id="pos_1",
        market_id="mkt_1",
        market_question="Q1",
        is_yes=True,
        token_id="tok_1",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        strategy="test",
        signal_id="sig_1"
    )
    pos2 = Position(
        id="pos_2",
        market_id="mkt_2",
        market_question="Q2",
        is_yes=True,
        token_id="tok_2",
        size=100.0,
        avg_entry_price=0.5,
        cost_basis=50.0,
        current_price=0.5,
        status=PositionStatus.OPEN,
        strategy="test",
        signal_id="sig_2"
    )

    positions = [pos1, pos2]

    # Mock dependencies
    mock_clob = MagicMock()
    # One succeeds, one fails
    mock_clob.get_midpoint = AsyncMock(side_effect=[0.6, Exception("API Error")])

    mock_state = MagicMock()
    mock_state.open_positions = positions
    mock_state.get_trailing_floor.return_value = -100.0 # Very low floor
    mock_state.update_position = AsyncMock()
    mock_state.update_trailing_stop = AsyncMock()

    # Mock config
    with patch("services.trade_manager.trade_manager.get_app_config") as mock_get_app_config:
        mock_get_app_config.return_value.DRY_RUN = False

        manager = TradeManager(clob_client=mock_clob, state_manager=mock_state)
        manager.close_position = AsyncMock(return_value=MagicMock(success=True))

        # Run the method
        result = await manager.check_and_update_positions()

        # Verifications
        assert result["checked"] == 2
        assert pos1.current_price == 0.6
        assert pos2.current_price == 0.5 # Remained the same due to exception

        # Verify both tasks were attempted
        assert mock_clob.get_midpoint.call_count == 2
