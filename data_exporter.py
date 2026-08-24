#!/usr/bin/env python3
"""
📊 Data Exporter — Module d'export JSON pour le Dashboard Streamlit
Le bot écrit les données ici, le dashboard les lit.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any

DATA_FILE = "/tmp/whale_tracker_data.json"
MAX_TRADES = 500  # Garder les 500 derniers trades pour éviter un fichier trop gros


def export_data(trades: List[Dict], wallets: Dict[str, Any]):
    """Exporte les données vers un fichier JSON partagé"""

    # Limiter le nombre de trades
    recent_trades = trades[-MAX_TRADES:] if len(trades) > MAX_TRADES else trades

    data = {
        "last_update": datetime.utcnow().isoformat() + "Z",
        "trade_count": len(recent_trades),
        "wallet_count": len(wallets),
        "trades": recent_trades,
        "wallets": wallets
    }

    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(data, f, default=str)
    except Exception as e:
        print(f"[DataExporter] Erreur export: {e}")


def load_data():
    """Charge les données (utilisé par le dashboard)"""
    if not os.path.exists(DATA_FILE):
        return {"trades": [], "wallets": {}, "last_update": None}
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"trades": [], "wallets": {}, "last_update": None}
