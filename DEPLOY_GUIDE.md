# 🐋 ULTIMATE WHALE TRACKER v3 — Guide de Déploiement Complet

Ce guide t'explique **étape par étape** comment déployer le bot sur ton serveur (VPS, cloud, ou local).

---

## 📋 Table des matières

1. [Prérequis](#1-prérequis)
2. [Choix de l'hébergement](#2-choix-de-lhébergement)
3. [Installation du serveur](#3-installation-du-serveur)
4. [Configuration des API Keys](#4-configuration-des-api-keys)
5. [Configuration Discord](#5-configuration-discord)
6. [Lancement du bot](#6-lancement-du-bot)
7. [Déploiement en production (systemd)](#7-déploiement-en-production-systemd)
8. [Déploiement avec Docker](#8-déploiement-avec-docker-optionnel)
9. [Monitoring et logs](#9-monitoring-et-logs)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Prérequis

### Matériel minimum

| Ressource | Minimum | Recommandé |
|---|---|---|
| **RAM** | 512 MB | 1 GB |
| **CPU** | 1 core | 2 cores |
| **Stockage** | 5 GB | 10 GB |
| **Réseau** | 10 Mbps | 100 Mbps |
| **OS** | Ubuntu 22.04 | Ubuntu 24.04 LTS |

### Comptes nécessaires

- [ ] **Discord** — pour créer le webhook
- [ ] **SX Bet** (optionnel) — pour l'API key WebSocket
- [ ] **Limitless** (optionnel) — pour l'API key
- [ ] **Opinion** (optionnel) — pour l'API key
- [ ] **Kalshi** (optionnel) — pour l'auth RSA (complexe)

> **Note**: Polymarket ne nécessite AUCUNE clé API — c'est la seule plateforme 100% publique.

---

## 2. Choix de l'hébergement

### Option A: VPS Cloud (Recommandé)

| Fournisseur | Prix/mois | Lien |
|---|---|---|
| **Hetzner** | ~€4 | [hetzner.com/cloud](https://www.hetzner.com/cloud) |
| **DigitalOcean** | ~$6 | [digitalocean.com](https://www.digitalocean.com) |
| **Linode** | ~$5 | [linode.com](https://www.linode.com) |
| **Vultr** | ~$5 | [vultr.com](https://www.vultr.com) |
| **AWS Lightsail** | ~$5 | [aws.amazon.com/lightsail](https://aws.amazon.com/lightsail) |

**Pourquoi un VPS ?**
- Toujours en ligne (24/7)
- IP fixe
- Facile à scaler
- Backup automatisé

### Option B: Hébergement local (Raspberry Pi / PC)

- Gratuit si tu as déjà la machine
- Nécessite une connexion stable
- IP dynamique = problème pour certains services
- Moins fiable (coupures électricité/réseau)

### Option C: Cloud gratuit (Tier limité)

| Service | Offre | Limitation |
|---|---|---|
| **Oracle Cloud** | 2 VMs gratuites forever | Setup complexe |
| **Google Cloud** | $300 crédits 90j | Expire |
| **AWS Free Tier** | 750h/mois 12 mois | Expire |

---

## 3. Installation du serveur

### Étape 3.1 — Se connecter au serveur

```bash
# Remplace par l'IP de ton serveur
ssh root@TON_IP

# Ou avec une clé SSH
ssh -i ~/.ssh/ta_cle root@TON_IP
```

### Étape 3.2 — Mettre à jour le système

```bash
apt update && apt upgrade -y
```

### Étape 3.3 — Installer les dépendances

```bash
# Python et outils
apt install -y python3 python3-pip python3-venv git curl wget tmux

# Vérifier l'installation
python3 --version  # Doit afficher 3.10+
pip3 --version
```

### Étape 3.4 — Créer un utilisateur dédié (sécurité)

```bash
# Créer l'utilisateur
useradd -m -s /bin/bash whalebot

# Lui donner les droits sudo (optionnel)
usermod -aG sudo whalebot

# Passer sur cet utilisateur
su - whalebot
```

### Étape 3.5 — Créer l'environnement

```bash
# Créer le dossier du projet
mkdir -p ~/whale-tracker
cd ~/whale-tracker

# Créer un virtualenv
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install aiohttp websockets

# Vérifier
pip list | grep -E "aiohttp|websockets"
```

### Étape 3.6 — Télécharger le bot

```bash
cd ~/whale-tracker

# Option 1: Copier le fichier depuis ton PC
# (Sur ton PC local)
scp ultimate_whale_tracker_v3.py whalebot@TON_IP:~/whale-tracker/

# Option 2: Créer le fichier directement sur le serveur
nano ultimate_whale_tracker_v3.py
# Puis copier-coller le contenu du script
```

---

## 4. Configuration des API Keys

### 4.1 — SX Bet API Key (Recommandé)

1. Va sur [sx.bet](https://sx.bet)
2. Crée un compte
3. Va dans **Settings → API Keys**
4. Génère une clé et copie-la
5. Sur le serveur:

```bash
echo 'export SX_BET_API_KEY="ta_cle_sx_bet"' >> ~/.bashrc
source ~/.bashrc
```

> Sans cette clé, SX Bet fonctionne en mode **fallback REST** (moins rapide).

### 4.2 — Limitless API Key (Optionnel)

1. Va sur [limitless.exchange](https://limitless.exchange)
2. Connecte ton wallet (Base)
3. Va dans la section Developer/API
4. Génère une API key
5. Sur le serveur:

```bash
echo 'export LIMITLESS_API_KEY="ta_cle_limitless"' >> ~/.bashrc
source ~/.bashrc
```

> Sans clé, Limitless fonctionne en mode **lecture publique limitée**.

### 4.3 — Opinion API Key (Optionnel)

1. Va sur [opinion.trade](https://opinion.trade)
2. Connecte ton wallet (BNB Chain)
3. Va dans **Settings → API**
4. Génère une API key (ou utilise le formulaire [ici](https://docs.opinion.trade))
5. Sur le serveur:

```bash
echo 'export OPINION_API_KEY="ta_cle_opinion"' >> ~/.bashrc
source ~/.bashrc
```

> Certaines endpoints Opinion sont publiques sans clé, mais le rate limit est plus strict.

### 4.4 — Kalshi (Avancé — Optionnel)

Kalshi nécessite une authentification RSA-PSS. C'est complexe et hors scope de ce guide de base.

Voir: [docs.kalshi.com](https://docs.kalshi.com) pour le guide complet.

---

## 5. Configuration Discord

### Étape 5.1 — Créer le Webhook

1. Ouvre Discord (web ou app)
2. Va sur ton serveur
3. **Clic droit** sur le canal texte où tu veux les alertes
4. **Paramètres du salon** → **Intégrations**
5. **Webhooks** → **Nouveau webhook**
6. Nomme-le: `Ultimate Whale Bot`
7. **Copier l'URL du webhook**

### Étape 5.2 — Configurer sur le serveur

```bash
# Remplace par TON vrai webhook URL
echo 'export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/123456789/abcdef..."' >> ~/.bashrc
source ~/.bashrc

# Vérifier
echo $DISCORD_WEBHOOK_URL
```

### Étape 5.3 — Sécuriser le webhook

```bash
# Créer un fichier .env (plus sécurisé que .bashrc)
cd ~/whale-tracker
cat > .env << 'EOF'
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/TON_WEBHOOK_URL
SX_BET_API_KEY=ta_cle_sx_bet
LIMITLESS_API_KEY=ta_cle_limitless
OPINION_API_KEY=ta_cle_opinion
EOF

chmod 600 .env  # Lecture seule pour toi
```

> ⚠️ **NE JAMAIS** committer ce fichier dans Git !

---

## 6. Lancement du bot

### Test manuel

```bash
cd ~/whale-tracker
source venv/bin/activate
source .env  # Charger les variables

python ultimate_whale_tracker_v3.py
```

Tu devrais voir:
```
🚀 ULTIMATE WHALE TRACKER v3 DÉMARRÉ!
============================================================
   📊 Plateformes: 5
   🔷 Polymarket  — Trades individuels publics (BEST)
   ⚡ SX Bet      — Trades individuels via API (GOOD)
   🚀 Limitless   — Détection mouvements (Base chain)
   💎 Opinion     — Détection mouvements (BNB Chain)
   📈 Kalshi      — Désactivé (config RSA requise)
============================================================
```

**Arrêter le bot**: `Ctrl + C`

---

## 7. Déploiement en production (systemd)

Pour que le bot tourne 24/7, même après un redémarrage du serveur.

### Étape 7.1 — Créer le service systemd

```bash
sudo tee /etc/systemd/system/whale-tracker.service << 'EOF'
[Unit]
Description=Ultimate Whale Tracker Bot
After=network.target

[Service]
Type=simple
User=whalebot
WorkingDirectory=/home/whalebot/whale-tracker
Environment=PYTHONUNBUFFERED=1
EnvironmentFile=/home/whalebot/whale-tracker/.env
ExecStart=/home/whalebot/whale-tracker/venv/bin/python /home/whalebot/whale-tracker/ultimate_whale_tracker_v3.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
```

### Étape 7.2 — Activer et démarrer le service

```bash
# Recharger systemd
sudo systemctl daemon-reload

# Activer au démarrage
sudo systemctl enable whale-tracker

# Démarrer le service
sudo systemctl start whale-tracker

# Vérifier le statut
sudo systemctl status whale-tracker
```

### Étape 7.3 — Commandes de gestion

```bash
# Voir les logs en temps réel
sudo journalctl -u whale-tracker -f

# Redémarrer le bot
sudo systemctl restart whale-tracker

# Arrêter le bot
sudo systemctl stop whale-tracker

# Voir les 50 dernières lignes
sudo journalctl -u whale-tracker --no-pager -n 50
```

---

## 8. Déploiement avec Docker (Optionnel)

### Étape 8.1 — Installer Docker

```bash
# Script d'installation officiel
curl -fsSL https://get.docker.com | sh

# Ajouter l'utilisateur au groupe docker
sudo usermod -aG docker whalebot
newgrp docker
```

### Étape 8.2 — Créer le Dockerfile

```bash
cd ~/whale-tracker
cat > Dockerfile << 'EOF'
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends     gcc     && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ultimate_whale_tracker_v3.py .

ENV PYTHONUNBUFFERED=1

CMD ["python", "ultimate_whale_tracker_v3.py"]
EOF
```

### Étape 8.3 — Créer docker-compose.yml

```bash
cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  whale-tracker:
    build: .
    container_name: whale-tracker
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
EOF
```

### Étape 8.4 — Lancer avec Docker

```bash
# Builder et lancer
docker-compose up -d --build

# Voir les logs
docker-compose logs -f

# Redémarrer
docker-compose restart

# Arrêter
docker-compose down
```

---

## 9. Monitoring et logs

### 9.1 — Logs du bot

```bash
# Fichier log local
tail -f ~/whale-tracker/ultimate_whale_tracker.log

# Logs systemd
sudo journalctl -u whale-tracker -f --since "1 hour ago"
```

### 9.2 — Monitoring basique avec htop

```bash
sudo apt install -y htop
htop
```

Regarde:
- **CPU** du process Python
- **RAM** utilisée
- **Uptime** du service

### 9.3 — Alertes si le bot crash (optionnel)

Tu peux configurer un bot Discord secondaire qui vérifie si le premier est vivant:

```bash
# Créer un script de healthcheck
cat > ~/whale-tracker/healthcheck.sh << 'EOF'
#!/bin/bash
if ! pgrep -f "ultimate_whale_tracker_v3.py" > /dev/null; then
    curl -X POST "$DISCORD_WEBHOOK_URL"         -H "Content-Type: application/json"         -d '{"content":"🚨 ALERTE: Le Whale Tracker est DOWN!"}'
fi
EOF

chmod +x ~/whale-tracker/healthcheck.sh

# Ajouter au crontab (toutes les 5 minutes)
crontab -l > /tmp/crontab.txt 2>/dev/null || true
echo "*/5 * * * * /home/whalebot/whale-tracker/healthcheck.sh" >> /tmp/crontab.txt
crontab /tmp/crontab.txt
```

---

## 10. Troubleshooting

### Problème: "ModuleNotFoundError"

```bash
# Réinstaller les dépendances
cd ~/whale-tracker
source venv/bin/activate
pip install --force-reinstall aiohttp websockets
```

### Problème: "Discord webhook status: 404"

```bash
# Vérifier l'URL
echo $DISCORD_WEBHOOK_URL

# Recréer le webhook sur Discord et mettre à jour le .env
nano ~/whale-tracker/.env
sudo systemctl restart whale-tracker
```

### Problème: "Permission denied"

```bash
# Vérifier les droits
ls -la ~/whale-tracker/

# Corriger
sudo chown -R whalebot:whalebot ~/whale-tracker
chmod +x ~/whale-tracker/ultimate_whale_tracker_v3.py
```

### Problème: Bot consomme trop de RAM

```bash
# Vérifier la consommation
ps aux | grep python

# Redémarrer le service
sudo systemctl restart whale-tracker

# Si persistant, ajouter une limite dans le service systemd:
sudo systemctl edit whale-tracker
# Ajouter:
# [Service]
# MemoryMax=512M
```

### Problème: "No space left on device"

```bash
# Nettoyer les logs
sudo journalctl --vacuum-time=3d

# Nettoyer les vieux fichiers
cd ~/whale-tracker
find . -name "*.log" -mtime +7 -delete
```

### Problème: Limitless/Opinion ne détectent rien

C'est **normal** si:
- Tu n'as pas de clé API → rate limit très strict
- Les marchés sont peu liquides → pas de gros mouvements
- Les APIs ont changé → mettre à jour le bot

Vérifie les logs:
```bash
sudo journalctl -u whale-tracker -n 100 | grep -E "Limitless|Opinion"
```

---

## 🎯 Checklist de déploiement

- [ ] VPS acheté/configuré
- [ ] Ubuntu 22.04+ installé
- [ ] Python 3.10+ installé
- [ ] Fichier `ultimate_whale_tracker_v3.py` copié
- [ ] Virtualenv créé et dépendances installées
- [ ] `.env` créé avec `DISCORD_WEBHOOK_URL`
- [ ] Webhook Discord testé et fonctionnel
- [ ] `SX_BET_API_KEY` configurée (optionnel)
- [ ] `LIMITLESS_API_KEY` configurée (optionnel)
- [ ] `OPINION_API_KEY` configurée (optionnel)
- [ ] Test manuel réussi (`python ultimate_whale_tracker_v3.py`)
- [ ] Service systemd créé et activé
- [ ] Bot démarré et stable (`systemctl status whale-tracker`)
- [ ] Logs Discord reçus sur le canal
- [ ] Healthcheck configuré (optionnel)

---

## 🔒 Sécurité

1. **Ne partage JAMAIS ton `.env`** — contient tes clés API
2. **Ne committe JAMAIS** le `.env` dans Git
3. **Firewall**: N'ouvre que les ports nécessaires (22 pour SSH)
4. **Mises à jour**: `apt update && apt upgrade` régulièrement
5. **Clés SSH**: Désactive l'auth par mot de passe, utilise des clés SSH

```bash
# Désactiver l'auth par mot de passe
sudo sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo systemctl restart sshd
```

---

**Bon déploiement ! 🐋**
