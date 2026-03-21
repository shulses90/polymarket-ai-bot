"""
Telegram Bot Handler - Interface utilisateur
==============================================
Gère les notifications et les commandes admin via Telegram.
"""

import asyncio
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime
import logging

try:
    from telegram import Update, Bot
    from telegram.ext import (
        Application, CommandHandler, MessageHandler,
        ContextTypes, filters
    )
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

    # Dummy classes for type hints when telegram is not installed
    class Update: pass
    class Bot: pass
    class ContextTypes:
        class DEFAULT_TYPE: pass

from config.config import get_telegram_config, get_app_config
from config.models import Signal, Position, Prediction

logger = logging.getLogger(__name__)


class TelegramHandler:
    """
    Handler Telegram pour le bot.
    
    Fonctionnalités:
    - Notifications de trades (ouverture, fermeture)
    - Alertes de signaux
    - Rapports P&L
    - Commandes admin (/status, /positions, /stop, etc.)
    """
    
    def __init__(self):
        self.config = get_telegram_config()
        self.app_config = get_app_config()
        
        self.bot: Optional[Bot] = None
        self.application = None
        self.admin_chat_id = self.config.TG_ADMIN_CHAT_ID
        
        self.logger = logging.getLogger("telegram")
        self._callbacks: Dict[str, Callable] = {}
        
        if not TELEGRAM_AVAILABLE:
            self.logger.warning("python-telegram-bot not installed, Telegram disabled")
    
    async def initialize(self) -> bool:
        """Initialise le bot Telegram"""
        if not TELEGRAM_AVAILABLE:
            return False
        
        if not self.config.TG_BOT_TOKEN:
            self.logger.warning("No Telegram token configured")
            return False
        
        try:
            self.application = Application.builder().token(
                self.config.TG_BOT_TOKEN
            ).build()
            
            self.bot = self.application.bot
            
            # Enregistrer les handlers de commandes
            self._register_handlers()
            
            # Démarrer le bot en mode polling
            await self.application.initialize()
            await self.application.start()
            
            self.logger.info("Telegram bot initialized")
            
            # Envoyer message de démarrage
            await self.send_admin("🤖 Bot Polymarket démarré!")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Telegram: {e}")
            return False
    
    def _register_handlers(self):
        """Enregistre les handlers de commandes"""
        self.application.add_handler(
            CommandHandler("start", self._cmd_start)
        )
        self.application.add_handler(
            CommandHandler("status", self._cmd_status)
        )
        self.application.add_handler(
            CommandHandler("positions", self._cmd_positions)
        )
        self.application.add_handler(
            CommandHandler("pnl", self._cmd_pnl)
        )
        self.application.add_handler(
            CommandHandler("stop", self._cmd_stop)
        )
        self.application.add_handler(
            CommandHandler("resume", self._cmd_resume)
        )
        self.application.add_handler(
            CommandHandler("help", self._cmd_help)
        )
    
    def register_callback(self, name: str, callback: Callable):
        """Enregistre un callback pour les commandes"""
        self._callbacks[name] = callback
    
    # ==========================================
    # COMMANDES
    # ==========================================
    
    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /start"""
        await update.message.reply_text(
            "🤖 *Bot Polymarket*\n\n"
            "Commandes disponibles:\n"
            "/status - Status du bot\n"
            "/positions - Positions ouvertes\n"
            "/pnl - P&L de la session\n"
            "/stop - Arrêter le trading\n"
            "/resume - Reprendre le trading\n"
            "/help - Aide",
            parse_mode="Markdown"
        )
    
    async def _cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /status"""
        if not self._is_admin(update):
            return
        
        callback = self._callbacks.get("get_status")
        if callback:
            stats = await callback()
            
            msg = (
                "📊 *Status Bot*\n\n"
                f"⏱ Session: {stats.get('session_duration', 'N/A')}\n"
                f"🔄 Trades: {stats.get('trades_count', 0)}\n"
                f"📈 Win rate: {stats.get('win_rate', '0%')}\n"
                f"💰 P&L: {stats.get('total_pnl', 0):.2f} USDC\n"
                f"📍 Positions: {stats.get('open_positions', 0)}\n"
                f"💵 Exposure: {stats.get('total_exposure', 0):.2f} USDC\n"
                f"🛑 Cooldown: {'Oui' if stats.get('in_cooldown') else 'Non'}"
            )
        else:
            msg = "⚠️ Status non disponible"
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    async def _cmd_positions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /positions"""
        if not self._is_admin(update):
            return
        
        callback = self._callbacks.get("get_positions")
        if callback:
            positions = await callback()
            
            if not positions:
                msg = "📍 Aucune position ouverte"
            else:
                lines = ["📍 *Positions Ouvertes*\n"]
                for pos in positions[:10]:  # Max 10
                    pnl = pos.get('unrealized_pnl', 0)
                    pnl_emoji = "🟢" if pnl >= 0 else "🔴"
                    lines.append(
                        f"{pnl_emoji} {pos.get('market_question', 'N/A')[:30]}...\n"
                        f"   Side: {'YES' if pos.get('is_yes') else 'NO'} | "
                        f"P&L: {pnl:+.2f}"
                    )
                msg = "\n".join(lines)
        else:
            msg = "⚠️ Positions non disponibles"
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    async def _cmd_pnl(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /pnl"""
        if not self._is_admin(update):
            return
        
        callback = self._callbacks.get("get_status")
        if callback:
            stats = await callback()
            
            msg = (
                "💰 *P&L Report*\n\n"
                f"📈 Realized: {stats.get('realized_pnl', 0):+.2f} USDC\n"
                f"📊 Unrealized: {stats.get('unrealized_pnl', 0):+.2f} USDC\n"
                f"💵 Total: {stats.get('total_pnl', 0):+.2f} USDC\n"
                f"📅 Daily: {stats.get('daily_pnl', 0):+.2f} USDC\n\n"
                f"✅ Wins: {stats.get('wins', 0)}\n"
                f"❌ Losses: {stats.get('losses', 0)}\n"
                f"📊 Win rate: {stats.get('win_rate', '0%')}"
            )
        else:
            msg = "⚠️ P&L non disponible"
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    async def _cmd_stop(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /stop"""
        if not self._is_admin(update):
            return
        
        callback = self._callbacks.get("stop_trading")
        if callback:
            await callback()
            await update.message.reply_text("🛑 Trading arrêté")
        else:
            await update.message.reply_text("⚠️ Commande non disponible")
    
    async def _cmd_resume(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /resume"""
        if not self._is_admin(update):
            return
        
        callback = self._callbacks.get("resume_trading")
        if callback:
            await callback()
            await update.message.reply_text("▶️ Trading repris")
        else:
            await update.message.reply_text("⚠️ Commande non disponible")
    
    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler /help"""
        await update.message.reply_text(
            "🤖 *Bot Polymarket - Aide*\n\n"
            "*Commandes:*\n"
            "/status - État actuel du bot\n"
            "/positions - Liste des positions ouvertes\n"
            "/pnl - Rapport de profits/pertes\n"
            "/stop - Arrêter le trading (pause)\n"
            "/resume - Reprendre le trading\n\n"
            "*Notifications automatiques:*\n"
            "• Nouveau trade ouvert\n"
            "• Position fermée (+P&L)\n"
            "• Alertes de risque\n"
            "• Rapport quotidien",
            parse_mode="Markdown"
        )
    
    def _is_admin(self, update: Update) -> bool:
        """Vérifie si l'utilisateur est admin"""
        if not self.admin_chat_id:
            return True  # Pas de restriction
        return str(update.effective_chat.id) == str(self.admin_chat_id)
    
    # ==========================================
    # NOTIFICATIONS
    # ==========================================
    
    async def send_admin(self, message: str):
        """Envoie un message à l'admin"""
        if not self.bot or not self.admin_chat_id:
            return
        
        try:
            await self.bot.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode="Markdown"
            )
        except Exception as e:
            self.logger.error(f"Failed to send Telegram message: {e}")
    
    async def notify_new_trade(
        self,
        market_question: str,
        side: str,
        size: float,
        entry_price: float,
        strategy: str,
    ):
        """Notifie un nouveau trade"""
        msg = (
            "🆕 *Nouveau Trade*\n\n"
            f"📌 {market_question[:50]}...\n"
            f"📊 Side: {side}\n"
            f"💰 Size: {size:.2f} USDC\n"
            f"💵 Entry: {entry_price:.3f}\n"
            f"🎯 Strategy: {strategy}"
        )
        await self.send_admin(msg)
    
    async def notify_trade_closed(
        self,
        market_question: str,
        side: str,
        realized_pnl: float,
        reason: str,
    ):
        """Notifie une fermeture de position"""
        emoji = "🟢" if realized_pnl >= 0 else "🔴"
        msg = (
            f"{emoji} *Position Fermée*\n\n"
            f"📌 {market_question[:50]}...\n"
            f"📊 Side: {side}\n"
            f"💰 P&L: {realized_pnl:+.2f} USDC\n"
            f"📝 Raison: {reason}"
        )
        await self.send_admin(msg)
    
    async def notify_signal(self, signal: Signal):
        """Notifie un nouveau signal détecté"""
        msg = (
            "🔔 *Signal Détecté*\n\n"
            f"📌 Market: {signal.market_id[:20]}...\n"
            f"📊 Side: {'YES' if signal.is_yes else 'NO'}\n"
            f"🎯 Edge: {signal.expected_value:.2%}\n"
            f"💪 Confidence: {signal.confidence_score:.0%}\n"
            f"💰 Size recommandé: {signal.recommended_size_usdc:.2f} USDC"
        )
        await self.send_admin(msg)
    
    async def notify_alert(self, title: str, message: str, level: str = "info"):
        """Envoie une alerte"""
        emoji_map = {
            "info": "ℹ️",
            "warning": "⚠️",
            "error": "🚨",
            "success": "✅",
        }
        emoji = emoji_map.get(level, "ℹ️")
        
        msg = f"{emoji} *{title}*\n\n{message}"
        await self.send_admin(msg)
    
    async def send_daily_report(self, stats: Dict[str, Any]):
        """Envoie le rapport quotidien"""
        msg = (
            "📊 *Rapport Quotidien*\n\n"
            f"📅 Date: {datetime.now().strftime('%Y-%m-%d')}\n\n"
            f"💰 P&L du jour: {stats.get('daily_pnl', 0):+.2f} USDC\n"
            f"🔄 Trades: {stats.get('trades_today', 0)}\n"
            f"✅ Wins: {stats.get('wins_today', 0)}\n"
            f"❌ Losses: {stats.get('losses_today', 0)}\n"
            f"📈 Win rate: {stats.get('win_rate_today', '0%')}\n\n"
            f"💵 Total P&L: {stats.get('total_pnl', 0):+.2f} USDC\n"
            f"📍 Positions ouvertes: {stats.get('open_positions', 0)}"
        )
        await self.send_admin(msg)
    
    async def shutdown(self):
        """Arrête proprement le bot"""
        if self.application:
            await self.send_admin("👋 Bot Polymarket arrêté")
            await self.application.stop()
            await self.application.shutdown()
            self.logger.info("Telegram bot shutdown complete")
