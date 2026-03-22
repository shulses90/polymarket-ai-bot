"""
Benchmark Bolt ⚡ - Measuring Performance Improvements
======================================================
"""

import asyncio
import time
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, timedelta

from services.trade_manager.trade_manager import TradeManager
from services.polymarket.clob_client import CLOBAPIClient
from services.state_manager import StateManager
from config.models import Position, PositionStatus, Signal, OrderSide

async def benchmark_position_updates():
    print("\n--- Benchmarking Position Updates ---")

    # Setup mocks
    mock_clob = MagicMock(spec=CLOBAPIClient)
    # Simulate 200ms network latency per call
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.2)
        return 0.55
    mock_clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    mock_state = MagicMock(spec=StateManager)

    # Create 10 dummy positions
    positions = []
    for i in range(10):
        pos = Position(
            id=f"pos_{i}",
            market_id=f"mkt_{i}",
            market_question=f"Q{i}",
            is_yes=True,
            token_id=f"tok_{i}",
            size=100,
            avg_entry_price=0.5,
            cost_basis=50,
            current_price=0.5,
            status=PositionStatus.OPEN
        )
        positions.append(pos)

    mock_state.open_positions = positions
    mock_state.update_position = AsyncMock()
    mock_state.get_trailing_floor = MagicMock(return_value=0.0)
    mock_state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False # Force mock calls

    start_time = time.time()
    await tm.check_and_update_positions()
    end_time = time.time()

    duration = end_time - start_time
    print(f"Updated 10 positions in: {duration:.2f}s")
    print(f"Average time per position: {duration/10:.3f}s")

    # Sequential would have taken 10 * 0.2s = 2.0s
    # With semaphore=5 and 10 positions, it should take ~2 * 0.2s = 0.4s
    expected_sequential = 10 * 0.2
    improvement = (1 - (duration / expected_sequential)) * 100
    print(f"Estimated improvement over sequential: {improvement:.1f}%")

async def benchmark_trade_execution():
    print("\n--- Benchmarking Trade Execution ---")

    mock_clob = MagicMock(spec=CLOBAPIClient)
    # Simulate 200ms latency
    async def mocked_place_order(**kwargs):
        await asyncio.sleep(0.2)
        return {"order_id": "ord_123", "status": "FILLED"}
    mock_clob.place_order = AsyncMock(side_effect=mocked_place_order)

    mock_state = MagicMock(spec=StateManager)
    mock_state.can_open_position = MagicMock(return_value=(True, "OK"))
    mock_state.add_position = AsyncMock()

    tm = TradeManager(clob_client=mock_clob, state_manager=mock_state)
    tm.dry_run = False

    signals = []
    for i in range(10):
        sig = Signal(
            id=f"sig_{i}",
            prediction_id=f"pred_{i}",
            market_id=f"mkt_{i}",
            action=OrderSide.BUY,
            is_yes=True,
            recommended_size_usdc=50,
            max_size_usdc=100,
            entry_price=0.5,
            target_exit_price=0.7,
            stop_loss_price=0.4,
            expected_value=0.1,
            risk_reward_ratio=2.0,
            confidence_score=0.8,
            expires_at=datetime.now() + timedelta(hours=1)
        )
        signals.append(sig)

    start_time = time.time()
    # Using the new parallel method
    await tm.execute_multiple_signals(signals, max_concurrent=5)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Executed 10 trades in: {duration:.2f}s")

    expected_sequential = 10 * 0.2
    improvement = (1 - (duration / expected_sequential)) * 100
    print(f"Estimated improvement over sequential: {improvement:.1f}%")

if __name__ == "__main__":
    asyncio.run(benchmark_position_updates())
    asyncio.run(benchmark_trade_execution())
