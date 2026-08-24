#!/usr/bin/env python3
"""
🐋 ULTIMATE WHALE TRACKER v3 — 5-Platform Prediction Market Bot
Tracks large trades across Polymarket, SX Bet, Kalshi, Limitless, and Opinion
with Smart Money scoring, auto-categorization, and Discord alerts.

PLATFORMS:
  • Polymarket  — Full transparency (Polygon blockchain) ✅ BEST
  • SX Bet      — P2P sports betting exchange (public API) ✅ GOOD
  • Limitless   — Base chain prediction market (REST + WS) ⚠️ Partial
  • Opinion     — BNB Chain prediction market (REST API) ⚠️ Partial
  • Kalshi      — CFTC-regulated US markets (optional RSA) ⚠️ Complex

NOTE: Polymarket is the ONLY platform where individual trades + wallets are fully public.
Limitless and Opinion provide market data but individual trade-by-trade wallet tracking
is limited. The bot detects significant market movements on these platforms.
"""

import asyncio
import json
import logging
import os
import sys
import time
import hashlib
import hmac
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Set, Any
from urllib.parse import urlencode

import aiohttp
import websockets
import websockets

# ═══════════════════════════════════════════════════════════════════════════════
# DATA EXPORTER — Intégré nativement pour le Dashboard Streamlit
# ═══════════════════════════════════════════════════════════════════════════════

DATA_FILE = "/tmp/whale_tracker_data.json"
MAX_EXPORT_TRADES = 500


def export_dashboard_data(trades_list, wallets_dict):
    """Exporte les données vers un fichier JSON partagé avec le dashboard"""
    try:
        recent = trades_list[-MAX_EXPORT_TRADES:] if len(trades_list) > MAX_EXPORT_TRADES else trades_list

        trades_export = []
        for t in recent:
            trades_export.append({
                "id": t.id,
                "platform": t.platform,
                "market_name": t.market_name,
                "market_slug": t.market_slug,
                "market_url": t.market_url,
                "wallet": t.wallet,
                "side": t.side,
                "amount": t.amount,
                "price": t.price,
                "timestamp": t.timestamp.isoformat() if t.timestamp else "",
                "category": t.category.key,
                "is_movement_alert": t.is_movement_alert
            })

        wallets_export = {}
        for wallet, stats in wallets_dict.items():
            wallets_export[wallet] = {
                "wallet": stats.wallet,
                "total_volume": stats.total_volume,
                "total_trades": stats.total_trades,
                "winning_trades": stats.winning_trades,
                "win_rate": stats.win_rate,
                "total_pnl": stats.total_pnl,
                "current_streak": stats.current_streak,
                "best_streak": stats.best_streak,
                "smart_money_score": stats.smart_money_score,
                "tier": stats.tier,
                "platforms": list(stats.platforms)
            }

        data = {
            "last_update": datetime.utcnow().isoformat() + "Z",
            "trade_count": len(trades_export),
            "wallet_count": len(wallets_export),
            "trades": trades_export,
            "wallets": wallets_export
        }

        with open(DATA_FILE, 'w') as f:
            json.dump(data, f, default=str)

    except Exception as e:
        logging.debug(f"[DataExporter] Erreur: {e}")


# ═══════════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

class Config:
    # Seuils de détection (en USD)
    WHALE_THRESHOLD_POLYMARKET = 10000
    WHALE_THRESHOLD_SXBET = 5000
    WHALE_THRESHOLD_LIMITLESS = 5000
    WHALE_THRESHOLD_OPINION = 5000
    WHALE_THRESHOLD_KALSHI = 5000

    # Scoring
    SMART_MONEY_MIN_VOLUME = 50000
    SMART_MONEY_MIN_TRADES = 10
    SMART_MONEY_MIN_WINRATE = 0.55

    # Discord
    DISCORD_WEBHOOK_URL = os.getenv(
        "DISCORD_WEBHOOK_URL",
        "https://discord.com/api/webhooks/https://discord.com/api/webhooks/1541578779170971758/nNUBVW7c62wW5hCzINDxUiKktA7CriqJzjWDSe8HD5pgTZHLn61wGngoVpCty_TkubCM"
    )
    DISCORD_RATE_LIMIT = 30

    # API Keys
    SX_BET_API_KEY = os.getenv("SX_BET_API_KEY", "")
    LIMITLESS_API_KEY = os.getenv("LIMITLESS_API_KEY", "")
    OPINION_API_KEY = os.getenv("OPINION_API_KEY", "")
    KALSHI_API_KEY_ID = os.getenv("KALSHI_API_KEY_ID", "")
    KALSHI_PRIVATE_KEY_PATH = os.getenv("KALSHI_PRIVATE_KEY_PATH", "")

    # Catégories
    CATEGORIES_ENABLED = {
        "politics": True, "crypto": True, "sports": True,
        "macro": True, "culture": True, "science": True, "other": True,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# DATA MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class Category(Enum):
    POLITICS = ("politics", "🔴", 0xe74c3c)
    CRYPTO = ("crypto", "🟡", 0xf1c40f)
    SPORTS = ("sports", "🏈", 0x2ecc71)
    MACRO = ("macro", "📊", 0x3498db)
    CULTURE = ("culture", "🎬", 0x9b59b6)
    SCIENCE = ("science", "🔬", 0x1abc9c)
    OTHER = ("other", "📌", 0x95a5a6)

    def __init__(self, key, emoji, color):
        self.key = key
        self.emoji = emoji
        self.color = color


@dataclass
class Trade:
    id: str
    platform: str
    market_name: str
    market_slug: str
    market_url: str
    wallet: str
    side: str
    amount: float
    price: float
    timestamp: datetime
    category: Category = Category.OTHER
    raw_data: dict = field(default_factory=dict)
    is_movement_alert: bool = False  # True si c'est une alerte de mouvement (pas un trade individuel)


@dataclass
class WalletStats:
    wallet: str
    total_volume: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    total_pnl: float = 0.0
    current_streak: int = 0
    best_streak: int = 0
    last_trade_time: Optional[datetime] = None
    platforms: Set[str] = field(default_factory=set)

    @property
    def win_rate(self) -> float:
        if self.total_trades == 0:
            return 0.0
        return self.winning_trades / self.total_trades

    @property
    def smart_money_score(self) -> int:
        if self.total_trades < Config.SMART_MONEY_MIN_TRADES:
            return 0
        if self.total_volume < Config.SMART_MONEY_MIN_VOLUME:
            return 0

        volume_score = min(self.total_volume / 500000 * 25, 25)
        winrate_score = min(max(self.win_rate - 0.5, 0) * 100, 30)
        pnl_score = min(max(self.total_pnl / 10000, 0) * 20, 25)
        streak_score = min(self.best_streak * 2, 20)

        return int(volume_score + winrate_score + pnl_score + streak_score)

    @property
    def tier(self) -> str:
        score = self.smart_money_score
        if score >= 80: return "🐋 WHALE GOD"
        if score >= 60: return "🦈 SMART MONEY"
        if score >= 40: return "🐬 SOLID TRADER"
        if score >= 20: return "🐟 REGULAR"
        return "🦐 NOVICE"


# ═══════════════════════════════════════════════════════════════════════════════
# CATEGORY CLASSIFIER
# ═══════════════════════════════════════════════════════════════════════════════

class CategoryClassifier:
    KEYWORDS = {
        Category.POLITICS: [
            "trump", "biden", "election", "vote", "president", "congress",
            "senate", "house", "republican", "democrat", "gop", "political",
            "parliament", "prime minister", "government", "policy", "campaign",
            "ballot", "polling", "nomination", "primary", "debate", "ukraine",
            "putin", "macron", "merkel", "xi", "modi", "brexit", "referendum"
        ],
        Category.CRYPTO: [
            "bitcoin", "btc", "ethereum", "eth", "solana", "sol", "crypto",
            "blockchain", "token", "altcoin", "defi", "nft", "mining", "halving",
            "etf", "coinbase", "binance", "wallet", "stablecoin", "usdc", "usdt",
            "cardano", "ada", "ripple", "xrp", "dogecoin", "doge", "memecoin"
        ],
        Category.SPORTS: [
            "nba", "nfl", "mlb", "nhl", "soccer", "football", "tennis", "golf",
            "ufc", "mma", "boxing", "olympics", "world cup", "champions league",
            "premier league", "super bowl", "march madness", "f1", "formula 1",
            "nascar", "cricket", "rugby", "baseball", "basketball", "hockey",
            "team", "player", "match", "game", "score", "championship", "playoff"
        ],
        Category.MACRO: [
            "cpi", "inflation", "fed", "federal reserve", "interest rate",
            "recession", "gdp", "unemployment", "jobs report", "nfp",
            "treasury", "yield", "bond", "stock market", "sp500", "nasdaq",
            "dow", "recession", "economy", "economic", "trade war", "tariff",
            "oil", "gas", "commodity", "gold", "silver", "dollar", "eurusd"
        ],
        Category.CULTURE: [
            "oscar", "grammy", "emmy", "movie", "film", "album", "song",
            "artist", "celebrity", "kardashian", "taylor swift", "beyonce",
            "streaming", "netflix", "spotify", "box office", "hollywood",
            "music", "award", "festival", "coachella", "met gala", "fashion"
        ],
        Category.SCIENCE: [
            "spacex", "nasa", "mars", "moon", "rocket", "launch", "satellite",
            "ai", "artificial intelligence", "gpt", "llm", "vaccine", "fda",
            "clinical trial", "drug", "medical", "health", "climate", "warming",
            "temperature", "co2", "renewable", "solar", "fusion", "quantum"
        ],
    }

    @classmethod
    def classify(cls, market_name: str) -> Category:
        name_lower = market_name.lower()
        scores = defaultdict(int)

        for category, keywords in cls.KEYWORDS.items():
            for keyword in keywords:
                if keyword in name_lower:
                    scores[category] += len(keyword)

        if not scores:
            return Category.OTHER

        return max(scores, key=scores.get)


# ═══════════════════════════════════════════════════════════════════════════════
# SMART MONEY SCORER
# ═══════════════════════════════════════════════════════════════════════════════

class SmartMoneyScorer:
    def __init__(self):
        self.wallets: Dict[str, WalletStats] = defaultdict(
            lambda: WalletStats(wallet="")
        )
        self.trade_history: List[Trade] = []
        self._lock = asyncio.Lock()

    async def process_trade(self, trade: Trade):
        async with self._lock:
            wallet = trade.wallet
            if not wallet or wallet == "Unknown":
                return

            stats = self.wallets[wallet]
            stats.wallet = wallet
            stats.total_volume += trade.amount
            stats.total_trades += 1
            stats.last_trade_time = trade.timestamp
            stats.platforms.add(trade.platform)

            is_value_trade = False
            if trade.side == "BUY" and trade.price < 0.5:
                is_value_trade = True
            elif trade.side == "SELL" and trade.price > 0.5:
                is_value_trade = True

            if is_value_trade:
                stats.winning_trades += 1
                stats.current_streak += 1
                stats.best_streak = max(stats.best_streak, stats.current_streak)
                estimated_pnl = (1 - trade.price) * trade.amount
                stats.total_pnl += estimated_pnl
            else:
                stats.current_streak = 0
                estimated_pnl = -trade.price * trade.amount
                stats.total_pnl += estimated_pnl

            self.trade_history.append(trade)

            cutoff = datetime.utcnow() - timedelta(days=90)
            self.trade_history = [t for t in self.trade_history if t.timestamp > cutoff]

    def get_stats(self, wallet: str) -> WalletStats:
        return self.wallets.get(wallet, WalletStats(wallet=wallet))


# ═══════════════════════════════════════════════════════════════════════════════
# DISCORD ALERTER
# ═══════════════════════════════════════════════════════════════════════════════

class DiscordAlerter:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.last_sent: List[float] = []
        self._lock = asyncio.Lock()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    def _format_amount(self, amount: float) -> str:
        if amount >= 1_000_000:
            return f"${amount/1_000_000:.2f}M"
        elif amount >= 1_000:
            return f"${amount/1_000:.1f}k"
        return f"${amount:.2f}"

    def _format_wallet(self, wallet: str) -> str:
        if len(wallet) > 12:
            return f"`{wallet[:6]}...{wallet[-4:]}`"
        return f"`{wallet}`"

    async def _check_rate_limit(self):
        now = time.time()
        self.last_sent = [t for t in self.last_sent if now - t < 60]

        if len(self.last_sent) >= Config.DISCORD_RATE_LIMIT:
            wait_time = 60 - (now - self.last_sent[0])
            if wait_time > 0:
                logging.info(f"⏳ Rate limit Discord, attente {wait_time:.1f}s")
                await asyncio.sleep(wait_time)

    async def send_alert(self, trade: Trade, stats: WalletStats):
        if not Config.CATEGORIES_ENABLED.get(trade.category.key, True):
            return

        await self._check_rate_limit()

        cat = trade.category
        score = stats.smart_money_score
        tier = stats.tier

        if score >= 80:
            color = 0xffd700
        elif score >= 60:
            color = 0x00ff00
        elif score >= 40:
            color = 0x3498db
        else:
            color = cat.color

        side_emoji = "🟢" if trade.side == "BUY" else "🔴"
        platform_emoji = {
            "polymarket": "🔷",
            "sx_bet": "⚡",
            "limitless": "🚀",
            "opinion": "💎",
            "kalshi": "📈"
        }.get(trade.platform, "📊")

        # Badge spécial si c'est une alerte de mouvement (pas un trade individuel traçable)
        movement_badge = ""
        if trade.is_movement_alert:
            movement_badge = "📊 **ALERTE MOUVEMENT** — Données trade individuel non publiques sur cette plateforme\n\n"

        fields = [
            {
                "name": f"{platform_emoji} Plateforme",
                "value": trade.platform.upper(),
                "inline": True
            },
            {
                "name": f"{cat.emoji} Catégorie",
                "value": cat.key.upper(),
                "inline": True
            },
            {
                "name": "💰 Montant",
                "value": f"**{self._format_amount(trade.amount)}**",
                "inline": True
            },
            {
                "name": f"{side_emoji} Side",
                "value": trade.side,
                "inline": True
            },
            {
                "name": "💵 Prix",
                "value": f"${trade.price:.3f}",
                "inline": True
            },
            {
                "name": "👤 Wallet",
                "value": self._format_wallet(trade.wallet),
                "inline": True
            },
        ]

        if stats.total_trades >= Config.SMART_MONEY_MIN_TRADES and not trade.is_movement_alert:
            fields.extend([
                {
                    "name": f"{tier} Score",
                    "value": f"**{score}/100**",
                    "inline": True
                },
                {
                    "name": "📊 Win Rate",
                    "value": f"{stats.win_rate:.1%}",
                    "inline": True
                },
                {
                    "name": "📈 Volume (90j)",
                    "value": self._format_amount(stats.total_volume),
                    "inline": True
                },
            ])

        explorer_links = {
            "polymarket": f"[Polygonscan](https://polygonscan.com/address/{trade.wallet})",
            "sx_bet": f"[SX Explorer](https://explorer.sx.technology/address/{trade.wallet})",
            "limitless": f"[Basescan](https://basescan.org/address/{trade.wallet})",
            "opinion": f"[BscScan](https://bscscan.com/address/{trade.wallet})",
            "kalshi": "[Kalshi Profile](https://kalshi.com)"
        }

        embed = {
            "title": f"🐋 WHALE ALERT — {cat.emoji} {cat.key.upper()}",
            "description": f"{movement_badge}**{trade.market_name}**",
            "url": trade.market_url,
            "color": color,
            "timestamp": trade.timestamp.isoformat() + "Z",
            "fields": fields,
            "footer": {
                "text": f"Ultimate Whale Tracker v3 | {trade.platform.upper()} | {self._format_amount(trade.amount)}"
            }
        }

        payload = {
            "username": "Ultimate Whale Bot v3",
            "avatar_url": "https://i.imgur.com/whale-icon.png",
            "embeds": [embed]
        }

        try:
            async with self.session.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status == 204:
                    self.last_sent.append(time.time())
                    logging.info(f"✅ Discord: {trade.platform} | {cat.key} | {self._format_amount(trade.amount)}")
                elif resp.status == 429:
                    logging.warning("⚠️ Discord rate limit atteint")
                else:
                    logging.warning(f"⚠️ Discord status: {resp.status}")
        except Exception as e:
            logging.error(f"❌ Erreur Discord: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# PLATFORM CONNECTORS
# ═══════════════════════════════════════════════════════════════════════════════

class PlatformConnector(ABC):
    def __init__(self, name: str, threshold: float):
        self.name = name
        self.threshold = threshold
        self.session: Optional[aiohttp.ClientSession] = None
        self.seen_trades: Set[str] = set()
        self.active = True

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    @abstractmethod
    async def stream_trades(self, callback):
        pass

    def _is_duplicate(self, trade_id: str) -> bool:
        if trade_id in self.seen_trades:
            return True
        self.seen_trades.add(trade_id)
        if len(self.seen_trades) > 5000:
            self.seen_trades = set(list(self.seen_trades)[-2500:])
        return False


# ═══════════════════════════════════════════════════════════════════════════════
# POLYMARKET CONNECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class PolymarketConnector(PlatformConnector):
    WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
    GAMMA_URL = "https://gamma-api.polymarket.com"

    def __init__(self):
        super().__init__("polymarket", Config.WHALE_THRESHOLD_POLYMARKET)
        self.market_cache: Dict[str, dict] = {}

    async def _get_market_info(self, slug: str) -> dict:
        if slug in self.market_cache:
            return self.market_cache[slug]
        try:
            url = f"{self.GAMMA_URL}/markets?slug={slug}"
            async with self.session.get(url, timeout=10) as resp:
                if resp.status == 200:
                    dat
