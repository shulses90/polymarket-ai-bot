import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, PropertyMock
from datetime import datetime
from services.trade_manager.trade_manager import TradeManager
from config.models import Position, PositionStatus

@pytest.mark.asyncio
async def test_check_and_update_positions_parallel_success():
    """Vérifie que les prix sont mis à jour correctement en parallèle"""
    clob = MagicMock()
    # Chaque appel prend 50ms
    async def mocked_get_midpoint(token_id):
        await asyncio.sleep(0.05)
        return 0.60
    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()
    pos1 = Position(
        id="pos_1", market_id="m1", market_question="?", is_yes=True,
        token_id="t1", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN, strategy="test",
        signal_id="s1", opened_at=datetime.now()
    )
    pos2 = Position(
        id="pos_2", market_id="m2", market_question="?", is_yes=True,
        token_id="t2", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN, strategy="test",
        signal_id="s2", opened_at=datetime.now()
    )

    type(state).open_positions = PropertyMock(return_value=[pos1, pos2])
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-10.0)
    state.update_trailing_stop = AsyncMock()

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    start_time = asyncio.get_event_loop().time()
    result = await tm.check_and_update_positions()
    end_time = asyncio.get_event_loop().time()

    # Vérifications
    assert result["checked"] == 2
    assert pos1.current_price == 0.60
    assert pos2.current_price == 0.60
    assert pos1.unrealized_pnl == pytest.approx(10.0)

    # Doit être proche de 50ms, pas 100ms
    duration = end_time - start_time
    assert duration < 0.09 # Marge de sécurité pour overhead

@pytest.mark.asyncio
async def test_check_and_update_positions_partial_failure():
    """Vérifie qu'une erreur sur un prix ne bloque pas les autres"""
    clob = MagicMock()

    async def mocked_get_midpoint(token_id):
        if token_id == "error_token":
            raise Exception("API Error")
        return 0.70

    clob.get_midpoint = AsyncMock(side_effect=mocked_get_midpoint)

    state = MagicMock()
    pos_ok = Position(
        id="pos_ok", market_id="m1", market_question="?", is_yes=True,
        token_id="ok_token", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN, strategy="test",
        signal_id="s1", opened_at=datetime.now()
    )
    pos_err = Position(
        id="pos_err", market_id="m2", market_question="?", is_yes=True,
        token_id="error_token", size=100.0, avg_entry_price=0.50, cost_basis=50.0,
        current_price=0.50, status=PositionStatus.OPEN, strategy="test",
        signal_id="s2", opened_at=datetime.now()
    )

    type(state).open_positions = PropertyMock(return_value=[pos_ok, pos_err])
    state.update_position = AsyncMock()
    state.get_trailing_floor = MagicMock(return_value=-10.0)
    state.update_trailing_stop = AsyncMock() # Fix: needed this to be AsyncMock

    tm = TradeManager(clob_client=clob, state_manager=state)
    tm.dry_run = False

    result = await tm.check_and_update_positions()

    assert result["checked"] == 2
    assert pos_ok.current_price == 0.70
    assert pos_err.current_price == 0.50 # Inchangé
