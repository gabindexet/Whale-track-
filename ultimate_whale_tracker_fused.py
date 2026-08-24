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
        "https://discord.com/api/webhooks/YOUR_WEBHOOK_URL"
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
                    data = await resp.json()
                    if data and len(data) > 0:
                        self.market_cache[slug] = data[0]
                        return data[0]
        except Exception as e:
            logging.debug(f"Polymarket market info error: {e}")
        return {}

    async def stream_trades(self, callback):
        while self.active:
            try:
                async with websockets.connect(self.WS_URL) as ws:
                    logging.info("🔷 Polymarket: Connecté au WebSocket")

                    subscribe_msg = {
                        "type": "subscribe",
                        "channel": "trades",
                        "markets": []
                    }
                    await ws.send(json.dumps(subscribe_msg))

                    async for message in ws:
                        try:
                            data = json.loads(message)
                            msg_type = data.get("type", "")

                            if msg_type == "trade":
                                await self._process_single_trade(data, callback)
                            elif msg_type == "trades":
                                for trade in data.get("trades", []):
                                    await self._process_single_trade(trade, callback)
                            elif msg_type == "connected":
                                logging.info("🔷 Polymarket: WebSocket prêt")
                            elif msg_type == "error":
                                logging.error(f"🔷 Polymarket WS error: {data}")
                        except Exception as e:
                            logging.error(f"🔷 Polymarket process error: {e}")
            except websockets.exceptions.ConnectionClosed:
                logging.warning("🔷 Polymarket: Déconnecté, reconnexion dans 5s...")
                await asyncio.sleep(5)
            except Exception as e:
                logging.error(f"🔷 Polymarket connection error: {e}")
                await asyncio.sleep(5)

    async def _process_single_trade(self, data: dict, callback):
        trade_id = data.get("transaction_hash", "") + str(data.get("timestamp", ""))
        if self._is_duplicate(trade_id):
            return

        size = float(data.get("size", 0))
        price = float(data.get("price", 0))
        amount = size * price

        if amount < self.threshold:
            return

        market_slug = data.get("market", "unknown")
        wallet = data.get("maker_address", data.get("trader", "Unknown"))

        market_info = await self._get_market_info(market_slug)
        market_name = market_info.get("question", market_slug)

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=market_slug,
            market_url=f"https://polymarket.com/event/{market_slug}",
            wallet=wallet,
            side=data.get("side", "BUY").upper(),
            amount=amount,
            price=price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data=data,
            is_movement_alert=False
        )

        await callback(trade)


# ═══════════════════════════════════════════════════════════════════════════════
# SX BET CONNECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class SXBetConnector(PlatformConnector):
    API_URL = "https://api.sx.bet"
    WS_URL = "wss://realtime.sx.bet/connection/websocket"

    def __init__(self):
        super().__init__("sx_bet", Config.WHALE_THRESHOLD_SXBET)
        self.ws_token: Optional[str] = None
        self.market_cache: Dict[str, dict] = {}

    async def _get_ws_token(self) -> Optional[str]:
        if not Config.SX_BET_API_KEY:
            return None
        try:
            url = f"{self.API_URL}/user/realtime-token/api-key"
            async with self.session.get(
                url,
                headers={"x-api-key": Config.SX_BET_API_KEY},
                timeout=10
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("token")
        except Exception as e:
            logging.error(f"⚡ SX Bet token error: {e}")
        return None

    async def _get_market_info(self, market_hash: str) -> dict:
        if market_hash in self.market_cache:
            return self.market_cache[market_hash]
        try:
            url = f"{self.API_URL}/markets"
            async with self.session.get(url, params={"marketHashes": market_hash}, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    markets = data.get("data", {}).get("markets", [])
                    if markets:
                        self.market_cache[market_hash] = markets[0]
                        return markets[0]
        except Exception as e:
            logging.debug(f"SX Bet market info error: {e}")
        return {}

    async def stream_trades(self, callback):
        self.ws_token = await self._get_ws_token()

        if not self.ws_token:
            logging.info("⚡ SX Bet: Fallback sur polling REST")
            await self._stream_rest_fallback(callback)
            return

        while self.active:
            try:
                async with websockets.connect(self.WS_URL) as ws:
                    logging.info("⚡ SX Bet: Connecté au WebSocket Centrifugo")

                    auth_msg = {
                        "connect": {
                            "token": self.ws_token,
                            "name": "whale_tracker"
                        }
                    }
                    await ws.send(json.dumps(auth_msg))

                    sub_msg = {
                        "subscribe": {
                            "channel": "recent_trades_consolidated:global"
                        }
                    }
                    await ws.send(json.dumps(sub_msg))

                    async for message in ws:
                        try:
                            data = json.loads(message)
                            if "push" in data:
                                pub = data["push"].get("pub", {})
                                trades_data = pub.get("data", [])
                                if isinstance(trades_data, list):
                                    for trade_data in trades_data:
                                        await self._process_trade(trade_data, callback)
                                elif isinstance(trades_data, dict):
                                    await self._process_trade(trades_data, callback)
                        except Exception as e:
                            logging.error(f"⚡ SX Bet process error: {e}")
            except websockets.exceptions.ConnectionClosed:
                logging.warning("⚡ SX Bet: Déconnecté, reconnexion dans 5s...")
                await asyncio.sleep(5)
            except Exception as e:
                logging.error(f"⚡ SX Bet connection error: {e}")
                await asyncio.sleep(5)

    async def _stream_rest_fallback(self, callback):
        while self.active:
            try:
                url = f"{self.API_URL}/trades"
                async with self.session.get(url, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        trades = data.get("data", [])
                        for trade_data in trades:
                            await self._process_trade(trade_data, callback)
            except Exception as e:
                logging.error(f"⚡ SX Bet REST error: {e}")
            await asyncio.sleep(5)

    async def _process_trade(self, data: dict, callback):
        trade_id = data.get("transactionHash", data.get("orderHash", "")) + str(data.get("timestamp", ""))
        if self._is_duplicate(trade_id):
            return

        amount_raw = float(data.get("betSize", 0))
        amount = amount_raw / 1e6

        if amount < self.threshold:
            return

        market_hash = data.get("marketHash", "unknown")
        wallet = data.get("maker", data.get("taker", "Unknown"))

        market_info = await self._get_market_info(market_hash)
        market_name = market_info.get("title", market_hash)

        is_maker_betting_one = data.get("isMakerBettingOutcomeOne", True)
        side = "BUY" if is_maker_betting_one else "SELL"

        percentage_odds = float(data.get("percentageOdds", 0))
        price = percentage_odds / 1e20

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=market_hash,
            market_url=f"https://sx.bet/market/{market_hash}",
            wallet=wallet,
            side=side,
            amount=amount,
            price=price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data=data,
            is_movement_alert=False
        )

        await callback(trade)


# ═══════════════════════════════════════════════════════════════════════════════
# LIMITLESS CONNECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class LimitlessConnector(PlatformConnector):
    """
    Connecteur Limitless (Base chain)

    NOTE: Limitless ne fournit pas d'endpoint public pour les trades individuels par wallet.
    Ce connecteur détecte les mouvements significatifs via:
    - Les changements d'orderbook
    - Les mises à jour de prix WebSocket
    - Les events de marché

    Les alertes sont marquées comme "movement_alert" car les trades individuels
    ne sont pas traçables publiquement.
    """

    API_URL = "https://api.limitless.exchange"
    WS_URL = "wss://ws-subscriptions.limitless.exchange/ws"

    def __init__(self):
        super().__init__("limitless", Config.WHALE_THRESHOLD_LIMITLESS)
        self.market_cache: Dict[str, dict] = {}
        self.price_cache: Dict[str, float] = {}
        self.ws_token: Optional[str] = None

    async def _get_ws_token(self) -> Optional[str]:
        """Récupère le token WebSocket si une API key est fournie"""
        if not Config.LIMITLESS_API_KEY:
            return None
        try:
            # Limitless utilise HMAC auth pour le WS
            # Pour simplifier, on essaie sans token d'abord
            return None
        except Exception as e:
            logging.debug(f"🚀 Limitless token error: {e}")
        return None

    async def _get_active_markets(self) -> List[dict]:
        """Récupère les marchés actifs"""
        try:
            url = f"{self.API_URL}/markets/active"
            headers = {}
            if Config.LIMITLESS_API_KEY:
                headers["X-API-Key"] = Config.LIMITLESS_API_KEY

            async with self.session.get(url, headers=headers, timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("markets", data if isinstance(data, list) else [])
        except Exception as e:
            logging.error(f"🚀 Limitless markets error: {e}")
        return []

    async def _get_market_orderbook(self, slug: str) -> dict:
        """Récupère l'orderbook d'un marché"""
        try:
            url = f"{self.API_URL}/markets/{slug}/orderbook"
            headers = {}
            if Config.LIMITLESS_API_KEY:
                headers["X-API-Key"] = Config.LIMITLESS_API_KEY

            async with self.session.get(url, headers=headers, timeout=10) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            logging.debug(f"🚀 Limitless orderbook error: {e}")
        return {}

    async def _get_market_info(self, slug: str) -> dict:
        if slug in self.market_cache:
            return self.market_cache[slug]
        try:
            url = f"{self.API_URL}/markets/{slug}"
            headers = {}
            if Config.LIMITLESS_API_KEY:
                headers["X-API-Key"] = Config.LIMITLESS_API_KEY

            async with self.session.get(url, headers=headers, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    self.market_cache[slug] = data
                    return data
        except Exception as e:
            logging.debug(f"🚀 Limitless market info error: {e}")
        return {}

    async def stream_trades(self, callback):
        """
        Stratégie Limitless:
        1. Récupère les marchés actifs
        2. Surveille les changements de prix via WebSocket (si possible) ou polling
        3. Détecte les mouvements significatifs (> seuil)
        4. Génère des alertes de mouvement (pas de trades individuels)
        """

        logging.info("🚀 Limitless: Démarrage du monitoring (détection de mouvements)")
        logging.info("   ⚠️  Limitless ne fournit pas de trades individuels publics.")
        logging.info("   📊 Le bot détectera les mouvements de prix significatifs.")

        # Mode 1: WebSocket pour les prix (si disponible sans auth)
        ws_task = asyncio.create_task(self._ws_price_stream(callback))

        # Mode 2: Polling des orderbooks pour détecter les mouvements
        poll_task = asyncio.create_task(self._poll_orderbook_movements(callback))

        await asyncio.gather(ws_task, poll_task)

    async def _ws_price_stream(self, callback):
        """Stream WebSocket des prix (public)"""
        while self.active:
            try:
                async with websockets.connect(self.WS_URL) as ws:
                    logging.info("🚀 Limitless: WebSocket prix connecté")

                    # Subscribe aux prix de marché (public)
                    sub_msg = {
                        "type": "subscribe",
                        "channel": "market_prices"
                    }
                    await ws.send(json.dumps(sub_msg))

                    async for message in ws:
                        try:
                            data = json.loads(message)
                            # Traiter les mises à jour de prix
                            if isinstance(data, dict):
                                await self._process_price_update(data, callback)
                        except Exception as e:
                            logging.debug(f"🚀 Limitless WS process error: {e}")

            except websockets.exceptions.ConnectionClosed:
                logging.warning("🚀 Limitless WS: Déconnecté, reconnexion dans 10s...")
                await asyncio.sleep(10)
            except Exception as e:
                logging.error(f"🚀 Limitless WS error: {e}")
                await asyncio.sleep(10)

    async def _process_price_update(self, data: dict, callback):
        """Traite une mise à jour de prix"""
        market_slug = data.get("market", data.get("slug", ""))
        new_price = float(data.get("price", 0))
        old_price = self.price_cache.get(market_slug, new_price)

        if market_slug and new_price > 0:
            self.price_cache[market_slug] = new_price

            # Détecter un mouvement significatif (> 10% en 1 minute)
            if old_price > 0:
                change_pct = abs(new_price - old_price) / old_price
                if change_pct > 0.10:
                    await self._generate_movement_alert(market_slug, old_price, new_price, callback)

    async def _poll_orderbook_movements(self, callback):
        """Poll les orderbooks pour détecter les gros mouvements"""
        while self.active:
            try:
                markets = await self._get_active_markets()

                for market in markets[:20]:  # Top 20 marchés les plus liquides
                    slug = market.get("slug", market.get("id", ""))
                    if not slug:
                        continue

                    orderbook = await self._get_market_orderbook(slug)
                    if not orderbook:
                        continue

                    # Analyser l'orderbook pour détecter les gros ordres
                    bids = orderbook.get("bids", [])
                    asks = orderbook.get("asks", [])

                    # Détecter les gros ordres dans le book
                    for side, orders in [("BUY", bids), ("SELL", asks)]:
                        for order in orders[:3]:  # Top 3 niveaux
                            size = float(order.get("size", 0))
                            price = float(order.get("price", 0))
                            amount = size * price

                            if amount >= self.threshold:
                                await self._generate_orderbook_alert(
                                    slug, side, amount, price, callback
                                )

            except Exception as e:
                logging.error(f"🚀 Limitless poll error: {e}")

            await asyncio.sleep(15)  # Poll toutes les 15 secondes

    async def _generate_movement_alert(self, slug: str, old_price: float, new_price: str, callback):
        """Génère une alerte de mouvement de prix"""
        market_info = await self._get_market_info(slug)
        market_name = market_info.get("title", market_info.get("question", slug))

        change_pct = ((new_price - old_price) / old_price) * 100
        side = "BUY" if change_pct > 0 else "SELL"

        # Estimer le volume impliqué (heuristique)
        estimated_amount = self.threshold * 2

        trade_id = f"limitless_movement_{slug}_{int(time.time())}"
        if self._is_duplicate(trade_id):
            return

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=slug,
            market_url=f"https://limitless.exchange/markets/{slug}",
            wallet="Unknown",
            side=side,
            amount=estimated_amount,
            price=new_price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data={"old_price": old_price, "new_price": new_price, "change_pct": change_pct},
            is_movement_alert=True
        )

        await callback(trade)

    async def _generate_orderbook_alert(self, slug: str, side: str, amount: float, price: float, callback):
        """Génère une alerte basée sur un gros ordre dans l'orderbook"""
        market_info = await self._get_market_info(slug)
        market_name = market_info.get("title", market_info.get("question", slug))

        trade_id = f"limitless_ob_{slug}_{side}_{int(time.time())}"
        if self._is_duplicate(trade_id):
            return

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=slug,
            market_url=f"https://limitless.exchange/markets/{slug}",
            wallet="Orderbook",
            side=side,
            amount=amount,
            price=price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data={"source": "orderbook"},
            is_movement_alert=True
        )

        await callback(trade)


# ═══════════════════════════════════════════════════════════════════════════════
# OPINION CONNECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class OpinionConnector(PlatformConnector):
    """
    Connecteur Opinion (BNB Chain)

    NOTE: Opinion fournit une API REST mais les trades individuels en temps réel
    ne sont pas directement accessibles publiquement. Ce connecteur utilise:
    - L'OpenAPI pour les données de marché
    - Le polling des prix pour détecter les mouvements
    - L'orderbook pour les gros ordres

    API Key recommandée mais certaines endpoints sont publiques.
    """

    API_URL = "https://proxy.opinion.trade:8443"

    def __init__(self):
        super().__init__("opinion", Config.WHALE_THRESHOLD_OPINION)
        self.market_cache: Dict[str, dict] = {}
        self.price_cache: Dict[str, float] = {}

    def _get_headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if Config.OPINION_API_KEY:
            headers["X-API-Key"] = Config.OPINION_API_KEY
        return headers

    async def _get_markets(self) -> List[dict]:
        """Récupère les marchés actifs"""
        try:
            url = f"{self.API_URL}/markets"
            async with self.session.get(url, headers=self._get_headers(), timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("markets", data if isinstance(data, list) else [])
                elif resp.status == 401:
                    logging.warning("💎 Opinion: API key requise ou invalide")
        except Exception as e:
            logging.error(f"💎 Opinion markets error: {e}")
        return []

    async def _get_orderbook(self, token_id: str) -> dict:
        """Récupère l'orderbook d'un token"""
        try:
            url = f"{self.API_URL}/orderbook/{token_id}"
            async with self.session.get(url, headers=self._get_headers(), timeout=10) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            logging.debug(f"💎 Opinion orderbook error: {e}")
        return {}

    async def _get_token_price(self, token_id: str) -> dict:
        """Récupère le prix actuel d'un token"""
        try:
            url = f"{self.API_URL}/prices/{token_id}"
            async with self.session.get(url, headers=self._get_headers(), timeout=10) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            logging.debug(f"💎 Opinion price error: {e}")
        return {}

    async def stream_trades(self, callback):
        """
        Stratégie Opinion:
        Polling des marchés et détection des mouvements de prix
        """
        logging.info("💎 Opinion: Démarrage du monitoring (détection de mouvements)")
        logging.info("   ⚠️  Opinion ne fournit pas de trades individuels publics en temps réel.")
        logging.info("   📊 Le bot détectera les mouvements via les changements de prix.")

        while self.active:
            try:
                markets = await self._get_markets()

                for market in markets[:15]:
                    await self._process_market(market, callback)

            except Exception as e:
                logging.error(f"💎 Opinion poll error: {e}")

            await asyncio.sleep(20)  # Poll toutes les 20 secondes

    async def _process_market(self, market: dict, callback):
        """Traite un marché et détecte les mouvements"""
        token_id = market.get("token_id", market.get("id", ""))
        slug = market.get("slug", token_id)
        market_name = market.get("title", market.get("question", "Unknown"))

        if not token_id:
            return

        # Récupérer le prix actuel
        price_data = await self._get_token_price(token_id)
        current_price = float(price_data.get("price", 0))

        if current_price <= 0:
            return

        old_price = self.price_cache.get(token_id, current_price)
        self.price_cache[token_id] = current_price

        # Détecter un mouvement significatif
        if old_price > 0:
            change_pct = abs(current_price - old_price) / old_price
            if change_pct > 0.08:  # 8% de changement
                await self._generate_movement_alert(slug, market_name, old_price, current_price, callback)

        # Vérifier l'orderbook pour les gros ordres
        orderbook = await self._get_orderbook(token_id)
        if orderbook:
            bids = orderbook.get("bids", [])
            asks = orderbook.get("asks", [])

            for side, orders in [("BUY", bids), ("SELL", asks)]:
                for order in orders[:3]:
                    size = float(order.get("size", 0))
                    price = float(order.get("price", 0))
                    amount = size * price

                    if amount >= self.threshold:
                        await self._generate_orderbook_alert(slug, market_name, side, amount, price, callback)

    async def _generate_movement_alert(self, slug: str, market_name: str, old_price: float, new_price: float, callback):
        """Génère une alerte de mouvement"""
        change_pct = ((new_price - old_price) / old_price) * 100
        side = "BUY" if change_pct > 0 else "SELL"

        trade_id = f"opinion_movement_{slug}_{int(time.time())}"
        if self._is_duplicate(trade_id):
            return

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=slug,
            market_url=f"https://opinion.trade/market/{slug}",
            wallet="Unknown",
            side=side,
            amount=self.threshold * 1.5,
            price=new_price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data={"old_price": old_price, "new_price": new_price},
            is_movement_alert=True
        )

        await callback(trade)

    async def _generate_orderbook_alert(self, slug: str, market_name: str, side: str, amount: float, price: float, callback):
        """Génère une alerte d'orderbook"""
        trade_id = f"opinion_ob_{slug}_{side}_{int(time.time())}"
        if self._is_duplicate(trade_id):
            return

        trade = Trade(
            id=trade_id,
            platform=self.name,
            market_name=market_name,
            market_slug=slug,
            market_url=f"https://opinion.trade/market/{slug}",
            wallet="Orderbook",
            side=side,
            amount=amount,
            price=price,
            timestamp=datetime.utcnow(),
            category=CategoryClassifier.classify(market_name),
            raw_data={"source": "orderbook"},
            is_movement_alert=True
        )

        await callback(trade)


# ═══════════════════════════════════════════════════════════════════════════════
# KALSHI CONNECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class KalshiConnector(PlatformConnector):
    """
    Connecteur Kalshi — Nécessite une authentification RSA-PSS complexe.
    Placeholder avec instructions d'activation.
    """

    API_URL = "https://external-api.kalshi.com/trade-api/v2"

    def __init__(self):
        super().__init__("kalshi", Config.WHALE_THRESHOLD_KALSHI)
        self.enabled = bool(
            Config.KALSHI_API_KEY_ID and Config.KALSHI_PRIVATE_KEY_PATH
        )

    async def stream_trades(self, callback):
        if not self.enabled:
            logging.info("📈 Kalshi: Désactivé. Set KALSHI_API_KEY_ID et KALSHI_PRIVATE_KEY_PATH.")
            while self.active:
                await asyncio.sleep(60)
            return

        logging.warning("📈 Kalshi: Auth RSA non implémentée. Voir README pour le setup.")
        while self.active:
            await asyncio.sleep(60)


# ═══════════════════════════════════════════════════════════════════════════════
# ORCHESTRATEUR PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

class UltimateWhaleTracker:
    def __init__(self):
        self.scorer = SmartMoneyScorer()
        self.alerter: Optional[DiscordAlerter] = None
        self.connectors: List[PlatformConnector] = []
        self.global_seen: Set[str] = set()
        self._lock = asyncio.Lock()

    async def _on_trade(self, trade: Trade):
        global_id = f"{trade.platform}:{trade.id}"
        async with self._lock:
            if global_id in self.global_seen:
                return
            self.global_seen.add(global_id)
            if len(self.global_seen) > 10000:
                self.global_seen = set(list(self.global_seen)[-5000:])

        await self.scorer.process_trade(trade)
        stats = self.scorer.get_stats(trade.wallet)

        tier = stats.tier if stats.total_trades >= Config.SMART_MONEY_MIN_TRADES else "🆕 NEW"
        alert_type = "📊 MVT" if trade.is_movement_alert else "🐋 TRADE"

        logging.info(
            f"{alert_type} {trade.platform.upper()} | {trade.category.emoji} {trade.category.key} | "
            f"${trade.amount:,.0f} | {trade.side} | {tier} | {trade.market_name[:50]}"
        )

        if self.alerter:
            await self.alerter.send_alert(trade, stats)

    async def run(self):
        if "YOUR_WEBHOOK_URL" in Config.DISCORD_WEBHOOK_URL:
            logging.warning("⚠️  DISCORD_WEBHOOK_URL non configuré! Les alertes ne seront pas envoyées.")
            logging.warning("   export DISCORD_WEBHOOK_URL='https://discord.com/api/webhooks/...'")

        async with DiscordAlerter(Config.DISCORD_WEBHOOK_URL) as alerter:
            self.alerter = alerter

            connectors = [
                PolymarketConnector(),
                SXBetConnector(),
                LimitlessConnector(),
                OpinionConnector(),
                KalshiConnector(),
            ]

            tasks = []
            for connector in connectors:
                await connector.__aenter__()
                task = asyncio.create_task(
                    self._run_connector(connector),
                    name=f"connector_{connector.name}"
                )
                tasks.append(task)

            logging.info("🚀 ULTIMATE WHALE TRACKER v3 DÉMARRÉ!")
            logging.info("=" * 60)
            logging.info(f"   📊 Plateformes: {len(connectors)}")
            logging.info(f"   🔷 Polymarket  — Trades individuels publics (BEST)")
            logging.info(f"   ⚡ SX Bet      — Trades individuels via API (GOOD)")
            logging.info(f"   🚀 Limitless   — Détection mouvements (Base chain)")
            logging.info(f"   💎 Opinion     — Détection mouvements (BNB Chain)")
            logging.info(f"   📈 Kalshi      — Désactivé (config RSA requise)")
            logging.info("=" * 60)
            logging.info(f"   💰 Seuils: PM ${Config.WHALE_THRESHOLD_POLYMARKET:,} | "
                        f"SX ${Config.WHALE_THRESHOLD_SXBET:,} | "
                        f"LT ${Config.WHALE_THRESHOLD_LIMITLESS:,} | "
                        f"OP ${Config.WHALE_THRESHOLD_OPINION:,}")
            logging.info(f"   🏷️  Catégories: {[k for k,v in Config.CATEGORIES_ENABLED.items() if v]}")

            try:
                await asyncio.gather(*tasks)
            except asyncio.CancelledError:
                logging.info("🛑 Arrêt demandé")
            finally:
                for connector in connectors:
                    await connector.__aexit__(None, None, None)

    async def _run_connector(self, connector: PlatformConnector):
        try:
            await connector.stream_trades(self._on_trade)
        except Exception as e:
            logging.error(f"💥 Connecteur {connector.name} crashé: {e}")
            await asyncio.sleep(10)
            if connector.active:
                asyncio.create_task(self._run_connector(connector))


# ═══════════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("ultimate_whale_tracker.log")
        ]
    )

    tracker = UltimateWhaleTracker()

    try:
        asyncio.run(tracker.run())
    except KeyboardInterrupt:
        logging.info("🛑 Arrêt par l'utilisateur")
        sys.exit(0)
