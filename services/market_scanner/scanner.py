"""
Market Scanner - Découverte et filtrage des marchés
====================================================
Scanne Polymarket pour trouver les marchés intéressants à analyser.
"""

import asyncio
from typing import List, Optional, Dict, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

from services.polymarket.gamma_client import GammaAPIClient
from services.state_manager import StateManager
from config.config import get_trading_config, get_app_config
from config.models import Market, MarketCategory

logger = logging.getLogger(__name__)


@dataclass
class ScanResult:
    """Résultat d'un scan de marchés"""
    markets: List[Market]
    total_scanned: int
    filtered_count: int
    scan_time_ms: float
    timestamp: datetime


class MarketScanner:
    """
    Scanner de marchés Polymarket.
    
    Fonctionnalités:
    - Découverte des marchés actifs via Gamma API
    - Filtrage par catégorie, volume, liquidité
    - Évite de re-scanner les marchés récemment analysés
    - Priorise les marchés par potentiel
    """
    
    def __init__(
        self,
        gamma_client: Optional[GammaAPIClient] = None,
        state_manager: Optional[StateManager] = None,
    ):
        self.gamma = gamma_client or GammaAPIClient()
        self.state = state_manager
        self.trading_config = get_trading_config()
        self.app_config = get_app_config()
        
        self.logger = logging.getLogger("scanner")
        
        # Cache des marchés récemment scannés
        self._recently_scanned: Dict[str, datetime] = {}
        self._scan_cooldown_minutes = 30  # Re-scanner après 30 min
    
    async def scan(
        self,
        categories: Optional[List[MarketCategory]] = None,
        min_volume_24h: float = 1000.0,
        min_liquidity: float = 5000.0,
        max_markets: int = 20,
        exclude_analyzed: bool = True,
    ) -> ScanResult:
        """
        Scanne les marchés selon les critères.
        
        Args:
            categories: Catégories à inclure (None = toutes)
            min_volume_24h: Volume minimum sur 24h
            min_liquidity: Liquidité minimum
            max_markets: Nombre max de marchés à retourner
            exclude_analyzed: Exclure les marchés récemment analysés
        
        Returns:
            ScanResult avec les marchés filtrés
        """
        now = datetime.now()
        start_time = now
        
        self.logger.info(f"Starting market scan, categories={categories}")
        
        try:
            # Récupérer tous les marchés actifs
            all_markets = await self._fetch_all_markets()
            total_scanned = len(all_markets)
            
            # Appliquer les filtres
            filtered = self._apply_filters(
                markets=all_markets,
                categories=categories,
                min_volume_24h=min_volume_24h,
                min_liquidity=min_liquidity,
                now=now,
            )
            
            # Exclure les récemment analysés
            if exclude_analyzed:
                filtered = self._exclude_recently_analyzed(filtered, now=now)
            
            # Scorer et trier par priorité
            scored = self._score_markets(filtered, now=now)
            
            # Limiter
            final = scored[:max_markets]
            
            # Marquer comme scannés
            for m in final:
                self._recently_scanned[m.id] = now
            
            scan_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self.logger.info(
                f"Scan complete: {total_scanned} total, "
                f"{len(filtered)} filtered, {len(final)} returned"
            )
            
            return ScanResult(
                markets=final,
                total_scanned=total_scanned,
                filtered_count=len(filtered),
                scan_time_ms=scan_time,
                timestamp=datetime.now(),
            )
            
        except Exception as e:
            self.logger.error(f"Scan failed: {e}")
            return ScanResult(
                markets=[],
                total_scanned=0,
                filtered_count=0,
                scan_time_ms=0,
                timestamp=datetime.now(),
            )
    
    async def _fetch_all_markets(self, limit: int = 200) -> List[Market]:
        """Récupère tous les marchés actifs depuis Gamma"""
        return await self.gamma.get_parsed_markets(limit=limit)
    
    def _apply_filters(
        self,
        markets: List[Market],
        categories: Optional[List[MarketCategory]],
        min_volume_24h: float,
        min_liquidity: float,
        now: Optional[datetime] = None,
    ) -> List[Market]:
        """Applique les filtres aux marchés"""
        filtered = []
        now = now or datetime.now()
        
        for m in markets:
            # Catégorie
            if categories and m.category not in categories:
                continue
            
            # Volume
            if m.volume_24h < min_volume_24h:
                continue
            
            # Liquidité
            if m.liquidity < min_liquidity:
                continue
            
            # Marché actif
            if not m.is_active:
                continue
            
            # Pas terminé
            if m.end_date <= now:
                continue
            
            # Pas trop proche de la résolution (min 1h)
            if m.get_time_to_resolution(now) < 1.0:
                continue
            
            # Prix valides (pas 0 ou 1)
            if m.yes_price < 0.02 or m.yes_price > 0.98:
                continue
            
            filtered.append(m)
        
        return filtered
    
    def _exclude_recently_analyzed(
        self,
        markets: List[Market],
        now: Optional[datetime] = None,
    ) -> List[Market]:
        """Exclut les marchés analysés récemment"""
        now = now or datetime.now()
        cutoff = now - timedelta(minutes=self._scan_cooldown_minutes)
        
        result = []
        for m in markets:
            last_scan = self._recently_scanned.get(m.id)
            
            # Aussi vérifier le state manager si disponible
            if self.state:
                # Optimized access to state.state
                state_obj = self.state.state
                last_analyzed = state_obj.analyzed_markets.get(m.id)
                if last_analyzed and last_analyzed > cutoff:
                    continue
            
            if last_scan and last_scan > cutoff:
                continue
            
            result.append(m)
        
        return result
    
    def _score_markets(
        self,
        markets: List[Market],
        now: Optional[datetime] = None,
    ) -> List[Market]:
        """
        Calcule un score de priorité pour chaque marché.
        
        Critères:
        - Volume élevé = plus intéressant
        - Liquidité élevée = meilleure exécution
        - Prix proche de 50% = plus d'incertitude = plus de valeur
        - Temps avant résolution modéré = sweet spot
        """
        now = now or datetime.now()
        active_cats = {MarketCategory(c) for c in self.trading_config.ACTIVE_CATEGORIES}

        def score(m: Market) -> float:
            s = 0.0
            
            # Volume (log scale)
            s += min(m.volume_24h / 10000, 5.0)  # Max 5 points
            
            # Liquidité
            s += min(m.liquidity / 20000, 3.0)  # Max 3 points
            
            # Incertitude (prix proche de 50%)
            uncertainty = 1 - abs(m.yes_price - 0.5) * 2
            s += uncertainty * 3.0  # Max 3 points
            
            # Temps avant résolution (préférer 1-7 jours)
            hours = m.get_time_to_resolution(now)
            if 24 <= hours <= 168:  # 1-7 jours
                s += 2.0
            elif 6 <= hours < 24:  # 6h-1j
                s += 1.0
            
            # Bonus catégories configurées actives
            if m.category in active_cats:
                s += 1.5
            
            return s
        
        # Trier par score décroissant
        return sorted(markets, key=score, reverse=True)
    
    async def scan_by_category(
        self,
        category: MarketCategory,
        max_markets: int = 10,
    ) -> List[Market]:
        """Shortcut pour scanner une catégorie spécifique"""
        result = await self.scan(
            categories=[category],
            max_markets=max_markets,
        )
        return result.markets
    
    async def get_hot_markets(self, limit: int = 5) -> List[Market]:
        """
        Récupère les marchés les plus "chauds".
        
        Basé sur le volume 24h et l'activité récente.
        """
        result = await self.scan(
            min_volume_24h=10000.0,  # Volume élevé
            min_liquidity=10000.0,
            max_markets=limit,
            exclude_analyzed=False,  # Montrer même les analysés
        )
        return result.markets
    
    def mark_as_analyzed(self, market_id: str) -> None:
        """Marque un marché comme analysé"""
        self._recently_scanned[market_id] = datetime.now()
        
        if self.state:
            self.state.state.analyzed_markets[market_id] = datetime.now()
    
    def clear_scan_cache(self) -> None:
        """Vide le cache des scans récents"""
        self._recently_scanned.clear()
        self.logger.info("Scan cache cleared")
