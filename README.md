# 🐋 Ultimate Whale Tracker v3

Bot multi-plateforme qui surveille les **gros trades** (> $5k–$10k) sur les marchés de prédiction avec **Smart Money Scoring** et **dashboard web**.

![Platforms](https://img.shields.io/badge/Platforms-5-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## 🔗 Plateformes supportées

| Plateforme | Type | Données | Seuil |
|---|---|---|---|
| **Polymarket** | Blockchain (Polygon) | Trades individuels publics | $10,000 |
| **SX Bet** | P2P Exchange | Trades via API | $5,000 |
| **Limitless** | Base Chain | Mouvements de prix | $5,000 |
| **Opinion** | BNB Chain | Mouvements de prix | $5,000 |
| **Kalshi** | CFTC Régulé | Désactivé (auth RSA) | $5,000 |

## 🧠 Smart Money Scoring

Score composite **0-100** par wallet:
- **Volume** (25 pts) — Total tradé sur 90 jours
- **Win Rate** (30 pts) — % de trades value
- **P&L** (25 pts) — Profit estimé
- **Streak** (20 pts) — Série gagnante max

**Tiers**: 🐋 Whale God (80+) → 🦈 Smart Money (60+) → 🐬 Solid (40+) → 🐟 Regular (20+) → 🦐 Novice

## 📊 Dashboard Streamlit

Dashboard web temps réel avec:
- Volume par plateforme et catégorie
- Timeline des trades
- Leaderboard Smart Money
- Table des derniers trades
- Auto-refresh toutes les 5 secondes

## 🚀 Démarrage rapide

```bash
# 1. Cloner
git clone https://github.com/TON_USERNAME/ultimate-whale-tracker.git
cd ultimate-whale-tracker

# 2. Environnement
python3 -m venv venv
source venv/bin/activate
pip install -r requirements_final.txt

# 3. Configuration
cp .env.example .env
nano .env  # Remplis avec tes clés

# 4. Lancer
chmod +x run_fused.sh
./run_fused.sh
```

## 🌐 Accéder au dashboard

```
http://IP_DU_SERVEUR:8501
```

## 📁 Structure

```
.
├── ultimate_whale_tracker_fused.py  # Bot principal (fusionné)
├── dashboard.py                      # Dashboard Streamlit
├── requirements_final.txt            # Dépendances
├── run_fused.sh                      # Lance bot + dashboard
├── stop.sh                           # Arrête tout
├── .env.example                      # Template config
├── .gitignore                        # Fichiers exclus
├── whale-tracker.service            # Service systemd
├── Dockerfile                        # Image Docker
└── docker-compose.yml               # Orchestration Docker
```

## ⚠️ Sécurité

- **NE JAMAIS** committer `.env` (contient les clés API)
- **NE JAMAIS** partager ton webhook Discord
- Le `.gitignore` est configuré pour exclure les fichiers sensibles

## 📚 Guides

- [Déploiement Oracle Cloud (téléphone)](ORACLE_CLOUD_GUIDE.md)
- [Déploiement VPS général](DEPLOY_GUIDE.md)
- [Guide GitHub](GITHUB_GUIDE.md)

## 📜 License

MIT
