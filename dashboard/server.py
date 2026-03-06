"""
Web Dashboard - Interface de monitoring
========================================
Dashboard web pour visualiser l'état du bot en temps réel.
"""

import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import json
import logging

try:
    from flask import Flask, render_template, jsonify, request
    from flask_cors import CORS
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    Flask = None

from config.config import get_app_config
from services.state_manager import StateManager

logger = logging.getLogger(__name__)


class DashboardServer:
    """
    Serveur web pour le dashboard de monitoring.
    
    Endpoints:
    - GET /              - Page principale
    - GET /api/status    - Status du bot
    - GET /api/positions - Positions ouvertes
    - GET /api/stats     - Statistiques session
    - GET /api/trades    - Historique trades
    - POST /api/control  - Contrôle (stop/resume)
    """
    
    def __init__(
        self,
        state_manager: Optional[StateManager] = None,
        host: str = "127.0.0.1",
        port: int = 5000,
    ):
        self.host = host
        self.port = port
        self.state_manager = state_manager
        
        self._is_running = False
        self._bot_active = True
        
        if FLASK_AVAILABLE:
            self.app = Flask(
                __name__,
                template_folder=str(Path(__file__).parent / "templates"),
                static_folder=str(Path(__file__).parent / "static"),
            )
            CORS(self.app)
            self._register_routes()
        else:
            self.app = None
            logger.warning("Flask not installed, dashboard disabled")
    
    def _register_routes(self):
        """Enregistre les routes de l'API"""
        
        @self.app.route("/")
        def index():
            return render_template("dashboard.html")
        
        @self.app.route("/api/status")
        def api_status():
            status = self._get_status()
            return jsonify(status)
        
        @self.app.route("/api/positions")
        def api_positions():
            positions = self._get_positions()
            return jsonify(positions)
        
        @self.app.route("/api/stats")
        def api_stats():
            stats = self._get_stats()
            return jsonify(stats)
        
        @self.app.route("/api/trades")
        def api_trades():
            trades = self._get_trades()
            return jsonify(trades)
        
        @self.app.route("/api/control", methods=["POST"])
        def api_control():
            data = request.json or {}
            action = data.get("action")
            
            if action == "stop":
                self._bot_active = False
                return jsonify({"success": True, "message": "Bot stopped"})
            elif action == "resume":
                self._bot_active = True
                return jsonify({"success": True, "message": "Bot resumed"})
            else:
                return jsonify({"success": False, "message": "Unknown action"}), 400
    
    def _get_status(self) -> Dict[str, Any]:
        """Récupère le status du bot"""
        if self.state_manager:
            state = self.state_manager.state
            return {
                "active": self._bot_active,
                "session_start": state.session_start.isoformat() if state.session_start else None,
                "open_positions": len(self.state_manager.open_positions),
                "total_exposure": self.state_manager.total_exposure,
                "in_cooldown": self.state_manager.is_cooldown_active(),
                "last_update": datetime.now().isoformat(),
            }
        return {
            "active": self._bot_active,
            "session_start": None,
            "open_positions": 0,
            "total_exposure": 0,
            "in_cooldown": False,
            "last_update": datetime.now().isoformat(),
        }
    
    def _get_positions(self) -> Dict[str, Any]:
        """Récupère les positions ouvertes"""
        if self.state_manager:
            positions = []
            for pos in self.state_manager.open_positions:
                positions.append({
                    "id": pos.id,
                    "market": pos.market_question[:50],
                    "side": "YES" if pos.is_yes else "NO",
                    "size": pos.size,
                    "entry_price": pos.avg_entry_price,
                    "current_price": pos.current_price,
                    "unrealized_pnl": pos.unrealized_pnl,
                    "unrealized_pnl_pct": pos.pnl_percent,
                })
            return {"positions": positions, "count": len(positions)}
        return {"positions": [], "count": 0}
    
    def _get_stats(self) -> Dict[str, Any]:
        """Récupère les statistiques"""
        if self.state_manager:
            stats = self.state_manager.get_stats()
            return {
                "realized_pnl": stats.get("realized_pnl", 0),
                "unrealized_pnl": stats.get("unrealized_pnl", 0),
                "total_pnl": stats.get("total_pnl", 0),
                "trades_count": stats.get("trades_count", 0),
                "wins": stats.get("wins", 0),
                "losses": stats.get("losses", 0),
                "win_rate": stats.get("win_rate", "0%"),
                "avg_trade": stats.get("avg_trade", 0),
                "best_trade": stats.get("best_trade", 0),
                "worst_trade": stats.get("worst_trade", 0),
            }
        return {
            "realized_pnl": 0,
            "unrealized_pnl": 0,
            "total_pnl": 0,
            "trades_count": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": "0%",
        }
    
    def _get_trades(self) -> Dict[str, Any]:
        """Récupère l'historique des trades"""
        if self.state_manager:
            trades = []
            # In StateManager, closed positions are not explicitly stored in a list in TradingState,
            # but we can get them if we had a history. For now, let's use an empty list or mock.
            # Assuming TradingState might have it or we just return empty if not found.
            closed = getattr(self.state_manager.state, 'closed_positions', [])
            for trade in closed[-20:]:  # Last 20
                trades.append({
                    "id": trade.id,
                    "market": trade.market_question[:50],
                    "side": "YES" if trade.is_yes else "NO",
                    "realized_pnl": trade.realized_pnl,
                    "closed_at": trade.closed_at.isoformat() if trade.closed_at else None,
                })
            return {"trades": trades, "count": len(trades)}
        return {"trades": [], "count": 0}
    
    def run(self):
        """Lance le serveur"""
        if not FLASK_AVAILABLE:
            logger.error("Flask not available, cannot start dashboard")
            return
        
        self._is_running = True
        logger.info(f"Dashboard starting at http://{self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=False, threaded=True)
    
    def is_bot_active(self) -> bool:
        """Retourne si le bot est actif"""
        return self._bot_active


def create_dashboard(state_manager: StateManager = None) -> DashboardServer:
    """Factory pour créer le dashboard"""
    return DashboardServer(state_manager=state_manager)
