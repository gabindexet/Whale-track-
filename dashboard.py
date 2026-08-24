#!/usr/bin/env python3
"""
🐋 ULTIMATE WHALE DASHBOARD — Streamlit Web App
Visualise en temps réel les whales, le scoring, et les stats des plateformes.
"""

import json
import os
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Configuration
DATA_FILE = "/tmp/whale_tracker_data.json"
LOG_FILE = "ultimate_whale_tracker.log"
REFRESH_INTERVAL = 5  # secondes

# Page config
st.set_page_config(
    page_title="🐋 Whale Tracker Dashboard",
    page_icon="🐋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS pour mobile-friendly
st.markdown("""
<style>
    .main { background-color: #0f172a; }
    .stMetric { background: #1e293b; border-radius: 10px; padding: 10px; }
    .stDataFrame { font-size: 12px; }
    div[data-testid="stVerticalBlock"] > div {
        background: #1e293b;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
        border: 1px solid #334155;
    }
    h1, h2, h3 { color: #22d3ee !important; }
    .stAlert { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)


def load_data():
    """Charge les données du bot depuis le fichier JSON"""
    if not os.path.exists(DATA_FILE):
        return {"trades": [], "wallets": {}, "last_update": None}
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"trades": [], "wallets": {}, "last_update": None}


def get_tier_emoji(score):
    if score >= 80: return "🐋"
    if score >= 60: return "🦈"
    if score >= 40: return "🐬"
    if score >= 20: return "🐟"
    return "🦐"


def get_tier_name(score):
    if score >= 80: return "WHALE GOD"
    if score >= 60: return "SMART MONEY"
    if score >= 40: return "SOLID TRADER"
    if score >= 20: return "REGULAR"
    return "NOVICE"


def format_amount(amount):
    if amount >= 1_000_000:
        return f"${amount/1_000_000:.2f}M"
    elif amount >= 1_000:
        return f"${amount/1_000:.1f}k"
    return f"${amount:.0f}"


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.image("https://i.imgur.com/whale-icon.png", width=80)
    st.title("🐋 Whale Tracker")
    st.markdown("**v3.0** — Multi-Platform")

    st.divider()

    # Filtres
    st.subheader("🔍 Filtres")

    platform_filter = st.multiselect(
        "Plateforme",
        ["polymarket", "sx_bet", "limitless", "opinion", "kalshi"],
        default=["polymarket", "sx_bet", "limitless", "opinion"]
    )

    category_filter = st.multiselect(
        "Catégorie",
        ["politics", "crypto", "sports", "macro", "culture", "science", "other"],
        default=["politics", "crypto", "sports", "macro"]
    )

    min_amount = st.slider("Montant min", 1000, 100000, 5000, step=1000)

    st.divider()

    # Auto-refresh
    auto_refresh = st.toggle("🔄 Auto-refresh", value=True)
    if auto_refresh:
        st.caption(f"Refresh toutes les {REFRESH_INTERVAL}s")
        time.sleep(REFRESH_INTERVAL)
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN CONTENT
# ═══════════════════════════════════════════════════════════════════════════════

data = load_data()
trades = data.get("trades", [])
wallets = data.get("wallets", {})

# Filtrer
filtered_trades = [
    t for t in trades
    if t.get("platform") in platform_filter
    and t.get("category", "other") in category_filter
    and t.get("amount", 0) >= min_amount
]

# Prendre les 100 derniers trades
recent_trades = filtered_trades[-100:][::-1]

# ═══════════════════════════════════════════════════════════════════════════════
# HEADER METRICS
# ═══════════════════════════════════════════════════════════════════════════════

st.title("🐋 Ultimate Whale Dashboard")

if data.get("last_update"):
    st.caption(f"Dernière mise à jour: {data['last_update']}")

# Metrics row
cols = st.columns(4)

with cols[0]:
    total_volume = sum(t.get("amount", 0) for t in filtered_trades)
    st.metric("💰 Volume Total", format_amount(total_volume))

with cols[1]:
    st.metric("📊 Trades Détectés", len(filtered_trades))

with cols[2]:
    unique_wallets = len(set(t.get("wallet", "") for t in filtered_trades if t.get("wallet")))
    st.metric("👤 Wallets Uniques", unique_wallets)

with cols[3]:
    smart_wallets = sum(1 for w in wallets.values() if w.get("smart_money_score", 0) >= 60)
    st.metric("🦈 Smart Money", smart_wallets)

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# GRAPHS
# ═══════════════════════════════════════════════════════════════════════════════

graph_col1, graph_col2 = st.columns(2)

with graph_col1:
    st.subheader("📈 Volume par Plateforme")

    if filtered_trades:
        df_platform = pd.DataFrame(filtered_trades)
        platform_volumes = df_platform.groupby("platform")["amount"].sum().reset_index()
        platform_volumes["amount_formatted"] = platform_volumes["amount"].apply(format_amount)

        fig = px.pie(
            platform_volumes,
            values="amount",
            names="platform",
            color_discrete_sequence=["#3b82f6", "#f59e0b", "#8b5cf6", "#ec4899", "#10b981"],
            hole=0.4
        )
        fig.update_layout(
            paper_bgcolor="#0f172a",
            plot_bgcolor="#0f172a",
            font_color="#e2e8f0",
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2)
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Aucune donnée disponible")

with graph_col2:
    st.subheader("🏷️ Volume par Catégorie")

    if filtered_trades:
        df_cat = pd.DataFrame(filtered_trades)
        cat_volumes = df_cat.groupby("category")["amount"].sum().reset_index()

        cat_colors = {
            "politics": "#e74c3c", "crypto": "#f1c40f", "sports": "#2ecc71",
            "macro": "#3498db", "culture": "#9b59b6", "science": "#1abc9c", "other": "#95a5a6"
        }

        fig = px.bar(
            cat_volumes,
            x="category",
            y="amount",
            color="category",
            color_discrete_map=cat_colors,
            text=cat_volumes["amount"].apply(format_amount)
        )
        fig.update_layout(
            paper_bgcolor="#0f172a",
            plot_bgcolor="#0f172a",
            font_color="#e2e8f0",
            xaxis_title="",
            yaxis_title="Volume ($)",
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Aucune donnée disponible")

# ═══════════════════════════════════════════════════════════════════════════════
# TIMELINE
# ═══════════════════════════════════════════════════════════════════════════════

st.subheader("⏰ Timeline des Trades (dernières 24h)")

if filtered_trades:
    df_time = pd.DataFrame(filtered_trades)
    df_time["timestamp"] = pd.to_datetime(df_time["timestamp"])
    df_time = df_time[df_time["timestamp"] > datetime.utcnow() - timedelta(hours=24)]

    if not df_time.empty:
        df_time = df_time.set_index("timestamp").resample("1H")["amount"].sum().reset_index()

        fig = px.area(
            df_time,
            x="timestamp",
            y="amount",
            color_discrete_sequence=["#22d3ee"],
            fillcolor="rgba(34, 211, 238, 0.2)"
        )
        fig.update_layout(
            paper_bgcolor="#0f172a",
            plot_bgcolor="#1e293b",
            font_color="#e2e8f0",
            xaxis_title="Heure",
            yaxis_title="Volume ($)",
            hovermode="x unified"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Aucun trade dans les dernières 24h")
else:
    st.info("Aucune donnée disponible")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# SMART MONEY LEADERBOARD
# ═══════════════════════════════════════════════════════════════════════════════

st.subheader("🏆 Smart Money Leaderboard")

if wallets:
    wallet_data = []
    for wallet, stats in wallets.items():
        score = stats.get("smart_money_score", 0)
        if score > 0:
            wallet_data.append({
                "Wallet": f"{wallet[:6]}...{wallet[-4:]}",
                "Tier": f"{get_tier_emoji(score)} {get_tier_name(score)}",
                "Score": score,
                "Win Rate": f"{stats.get('win_rate', 0):.1%}",
                "Volume": format_amount(stats.get("total_volume", 0)),
                "Trades": stats.get("total_trades", 0),
                "P&L": format_amount(stats.get("total_pnl", 0)),
                "Platforms": ", ".join(stats.get("platforms", []))
            })

    if wallet_data:
        df_wallets = pd.DataFrame(wallet_data)
        df_wallets = df_wallets.sort_values("Score", ascending=False)

        st.dataframe(
            df_wallets,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Score": st.column_config.ProgressColumn("Score", max_value=100, format="%d"),
                "Trades": st.column_config.NumberColumn("Trades", format="%d"),
            }
        )
    else:
        st.info("Pas assez de données pour scorer les wallets")
else:
    st.info("Aucun wallet tracké encore")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# RECENT TRADES TABLE
# ═══════════════════════════════════════════════════════════════════════════════

st.subheader("📋 Derniers Trades")

if recent_trades:
    trade_data = []
    for t in recent_trades[:50]:
        trade_data.append({
            "Time": t.get("timestamp", "")[11:19] if len(t.get("timestamp", "")) > 10 else "?",
            "Platform": t.get("platform", "").upper(),
            "Category": t.get("category", "other").upper(),
            "Market": t.get("market_name", "")[:40] + "..." if len(t.get("market_name", "")) > 40 else t.get("market_name", ""),
            "Side": "🟢 BUY" if t.get("side") == "BUY" else "🔴 SELL",
            "Amount": format_amount(t.get("amount", 0)),
            "Price": f"${t.get('price', 0):.3f}",
            "Wallet": f"{t.get('wallet', 'Unknown')[:6]}...{t.get('wallet', 'Unknown')[-4:]}" if len(t.get("wallet", "")) > 10 else t.get("wallet", "Unknown"),
            "Type": "📊 MVT" if t.get("is_movement_alert") else "🐋 TRADE"
        })

    df_trades = pd.DataFrame(trade_data)
    st.dataframe(df_trades, use_container_width=True, hide_index=True)
else:
    st.info("Aucun trade détecté. Le bot est-il en cours d'exécution ?")

# ═══════════════════════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════════════════════

st.divider()
st.caption("🐋 Ultimate Whale Tracker v3 | Dashboard Streamlit | Refresh auto: 5s")
