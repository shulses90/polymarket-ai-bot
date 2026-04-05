
import asyncio
import pytest
import unittest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel():
    # Setup mocks
    mock_clob = AsyncMock()
    mock_clob.get_midpoint.side_effect = [0.6, 0.7, 0.8]

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q {i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(3)
    ]

    mock_state = MagicMock()
    mock_state.open_positions = positions
    mock_state.update_position = AsyncMock()
    mock_state.get_trailing_floor = MagicMock(return_value=-100.0)
    mock_state.update_trailing_stop = AsyncMock()

    manager = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    manager.dry_run = False

    # Execute
    result = await manager.check_and_update_positions()

    # Verify
    assert result["checked"] == 3
    assert mock_clob.get_midpoint.call_count == 3

    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.7
    assert positions[2].current_price == 0.8

    assert mock_state.update_position.call_count == 3

@pytest.mark.asyncio
async def test_check_and_update_positions_exception_handling():
    # Setup mocks where one call fails
    mock_clob = AsyncMock()
    mock_clob.get_midpoint.side_effect = [0.6, Exception("API Error"), 0.8]

    positions = [
        Position(
            id=f"pos_{i}",
            market_id=f"m_{i}",
            market_question=f"Q {i}",
            is_yes=True,
            token_id=f"t_{i}",
            size=100.0,
            avg_entry_price=0.5,
            cost_basis=50.0,
            current_price=0.5,
            status=PositionStatus.OPEN
        ) for i in range(3)
    ]

    mock_state = MagicMock()
    mock_state.open_positions = positions
    mock_state.update_position = AsyncMock()
    mock_state.get_trailing_floor = MagicMock(return_value=-100.0)
    mock_state.update_trailing_stop = AsyncMock()

    manager = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    manager.dry_run = False

    # Execute
    result = await manager.check_and_update_positions()

    # Verify
    assert result["checked"] == 3
    assert positions[0].current_price == 0.6
    assert positions[1].current_price == 0.5  # Unchanged due to exception
    assert positions[2].current_price == 0.8

    assert mock_state.update_position.call_count == 3

if __name__ == "__main__":
    import sys
    pytest.main([__file__])
