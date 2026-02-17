"""
Bot Polymarket - Main Entry Point
===================================
Point d'entrée principal du bot de trading Polymarket.
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from config.config import (
    get_app_config,
    get_trading_config,
    get_polymarket_config,
)
from services.state_manager import StateManager
from services.market_scanner import MarketScanner
from services.signal_service import SignalGenerator
from services.trade_manager import TradeManager
from services.ai_brain import AIBrainOrchestrator
from services.polymarket.gamma_client import GammaAPIClient
from services.polymarket.clob_client import CLOBAPIClient
from config.models import MarketCategory


# Configuration du logging
def setup_logging():
    app_config = get_app_config()
    logging.basicConfig(
        level=getattr(logging, app_config.LOG_LEVEL),
        format=app_config.LOG_FORMAT,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(app_config.LOGS_DIR / "bot.log"),
        ]
    )
    
    # Réduire le bruit des librairies
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


class PolymarketBot:
    """
    Bot de trading principal.
    
    Workflow:
    1. Scanner les marchés intéressants
    2. Analyser via AI Brain
    3. Générer des signaux
    4. Exécuter les trades
    5. Gérer les positions (trailing stops, exits)
    """
    
    def __init__(self):
        self.app_config = get_app_config()
        self.trading_config = get_trading_config()
        
        # Initialiser les composants
        self.gamma = GammaAPIClient()
        self.clob = CLOBAPIClient()
        self.state = StateManager()
        self.scanner = MarketScanner(self.gamma, self.state)
        self.ai_brain = AIBrainOrchestrator()
        self.signal_gen = SignalGenerator(self.ai_brain, self.state)
        self.trade_manager = TradeManager(self.clob, self.state)
        
        self.logger = logging.getLogger("bot")
        self.running = False
    
    async def initialize(self) -> bool:
        """Initialise le bot"""
        self.logger.info("=" * 50)
        self.logger.info("POLYMARKET BOT - INITIALIZATION")
        self.logger.info("=" * 50)
        
        # Créer les dossiers nécessaires
        self.app_config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.app_config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Charger l'état précédent
        await self.state.load()
        
        # Afficher la config
        self.logger.info(f"Dry Run Mode: {self.app_config.DRY_RUN}")
        self.logger.info(f"Max Position: {self.trading_config.MAX_POSITION_SIZE_USDC} USDC")
        self.logger.info(f"Max Exposure: {self.trading_config.MAX_TOTAL_EXPOSURE_USDC} USDC")
        self.logger.info(f"Categories: {self.trading_config.ACTIVE_CATEGORIES}")
        
        if self.state.open_positions:
            self.logger.info(f"Loaded {len(self.state.open_positions)} open positions")
        
        return True
    
    async def run_single_cycle(self) -> dict:
        """
        Exécute un cycle complet de trading.
        
        Returns:
            Statistiques du cycle
        """
        cycle_start = datetime.now()
        stats = {
            "markets_scanned": 0,
            "signals_generated": 0,
            "trades_executed": 0,
            "positions_checked": 0,
        }
        
        try:
            # Étape 1: Scanner les marchés
            self.logger.info("Step 1: Scanning markets...")
            categories = [MarketCategory(c) for c in self.trading_config.ACTIVE_CATEGORIES]
            
            scan_result = await self.scanner.scan(
                categories=categories,
                min_volume_24h=5000.0,
                min_liquidity=10000.0,
                max_markets=10,
            )
            
            stats["markets_scanned"] = scan_result.total_scanned
            self.logger.info(f"Found {len(scan_result.markets)} potential markets")
            
            if not scan_result.markets:
                self.logger.info("No markets to analyze this cycle")
                return stats
            
            # Étape 2: Générer les signaux
            self.logger.info("Step 2: Generating signals...")
            signal_result = await self.signal_gen.generate_signals(
                markets=scan_result.markets[:5],  # Limiter à 5 par cycle
                max_concurrent=2,
            )
            
            stats["signals_generated"] = signal_result.signals_generated
            
            if signal_result.signals:
                self.logger.info(f"Generated {len(signal_result.signals)} signals")
                
                # Créer un lookup pour les marchés afin de les passer au trade_manager
                market_lookup = {m.id: m for m in scan_result.markets}

                # Étape 3: Exécuter les trades
                self.logger.info("Step 3: Executing trades...")
                for signal in signal_result.signals:
                    market = market_lookup.get(signal.market_id)
                    if not market:
                        self.logger.warning(f"Market {signal.market_id} not found for signal {signal.id}")
                        continue

                    result = await self.trade_manager.execute_signal(signal, market)
                    if result.success:
                        stats["trades_executed"] += 1
                        self.logger.info(f"Trade executed: {signal.market_id}")
                    else:
                        self.logger.warning(f"Trade failed: {result.error_message}")
            
            # Étape 4: Vérifier les positions
            self.logger.info("Step 4: Checking positions...")
            position_check = await self.trade_manager.check_and_update_positions()
            stats["positions_checked"] = position_check["checked"]
            
            # Sauvegarder l'état
            await self.state.save()
            
            cycle_time = (datetime.now() - cycle_start).total_seconds()
            self.logger.info(f"Cycle complete in {cycle_time:.1f}s")
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Cycle error: {e}", exc_info=True)
            return stats
    
    async def run_continuous(self):
        """
        Exécute le bot en continu.
        """
        self.running = True
        cycle_count = 0
        
        self.logger.info("=" * 50)
        self.logger.info("STARTING CONTINUOUS TRADING")
        self.logger.info("=" * 50)
        
        while self.running:
            cycle_count += 1
            self.logger.info(f"\n--- Cycle #{cycle_count} ---")
            
            try:
                stats = await self.run_single_cycle()
                
                # Afficher les stats
                self.logger.info(
                    f"Cycle stats: scanned={stats['markets_scanned']}, "
                    f"signals={stats['signals_generated']}, "
                    f"trades={stats['trades_executed']}"
                )
                
                # Afficher le P&L
                session_stats = self.state.get_stats()
                self.logger.info(
                    f"Session P&L: {session_stats['total_pnl']:.2f} USDC, "
                    f"Win rate: {session_stats['win_rate']}"
                )
                
            except Exception as e:
                self.logger.error(f"Cycle error: {e}")
            
            # Attendre avant le prochain cycle
            await asyncio.sleep(self.app_config.SCAN_INTERVAL_SECONDS)
    
    def stop(self):
        """Arrête le bot proprement"""
        self.logger.info("Stopping bot...")
        self.running = False
    
    async def cleanup(self):
        """Nettoie les ressources"""
        await self.gamma.close()
        await self.clob.close()
        await self.state.save()
        self.logger.info("Cleanup complete")


async def main():
    """Point d'entrée principal"""
    setup_logging()
    
    bot = PolymarketBot()
    
    try:
        await bot.initialize()
        
        # Mode continu ou single cycle
        import sys
        if "--once" in sys.argv:
            await bot.run_single_cycle()
        else:
            await bot.run_continuous()
            
    except KeyboardInterrupt:
        bot.stop()
    finally:
        await bot.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
