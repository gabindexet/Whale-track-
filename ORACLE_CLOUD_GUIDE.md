# 🐋 DÉPLOIEMENT ORACLE CLOUD — Guide pour Téléphone

Ce guide est optimisé pour être suivi **depuis ton téléphone**.
Chaque étape est courte, avec une seule action à la fois.

---

## 📱 Pourquoi Oracle Cloud ?

| Avantage | Détail |
|---|---|
| **💰 GRATUIT** | 2 serveurs AMD + 4 serveurs ARM = **TOUJOURS gratuits** |
| **🌐 IP fixe** | Chaque serveur a une IP qui ne change jamais |
| **🔒 Sécurisé** | Firewall intégré, pas besoin de configurer UFW |
| **📊 Puissant** | Jusqu'à 4 CPU + 24GB RAM gratuits |
| **🌍 Global** | Serveurs partout (Paris, Amsterdam, US...) |

> **Pas de carte de crédit demandée** — juste une carte bancaire pour vérification (pas débitée).

---

## ÉTAPE 1: Créer le compte Oracle Cloud (5 min)

### 1.1 — Ouvrir le site

Sur ton téléphone, ouvre Chrome/Safari et va sur:

```
cloud.oracle.com
```

### 1.2 — Cliquer "Start for free"

Touche le gros bouton **orange** "Start for free" ou "Sign up for free".

### 1.3 — Remplir le formulaire

| Champ | Quoi mettre |
|---|---|
| **Email** | Ton vrai email (reçois un code de vérification) |
| **Password** | Un mot de passe fort (note-le dans tes notes) |
| **Country** | France |
| **Account name** | "whale-tracker" ou ce que tu veux |

### 1.4 — Vérifier l'email

Ouvre ton app Mail/Gmail, trouve l'email d'Oracle, copie le code de vérification, colle-le.

### 1.5 — Informations personnelles

| Champ | Quoi mettre |
|---|---|
| **First/Last name** | Ton vrai nom |
| **Address** | Ton adresse réelle |
| **Phone** | Ton numéro de téléphone (reçois un SMS) |
| **Payment** | Carte bancaire (VISA/Mastercard) — **PAS débitée**, juste vérification |

> 💡 Si tu n'as pas de carte, demande à un proche de te prêter la sienne 2 minutes.

### 1.6 — Choisir la région

Touche **"Frankfurt"** (Allemagne) ou **"Paris"** si disponible.
C'est le plus proche de la France = moins de latence.

### 1.7 — Attendre l'activation

Oracle vérifie ton compte. Ça prend **quelques minutes à quelques heures**.
Tu reçois un email quand c'est prêt.

**Pendant l'attente** → passe à l'étape 2 (préparer les fichiers).

---

## ÉTAPE 2: Préparer les fichiers sur ton téléphone (10 min)

### 2.1 — Télécharger les fichiers

Depuis cette conversation, télécharge ces 4 fichiers:

1. `ultimate_whale_tracker_v3.py`
2. `dashboard.py`
3. `data_exporter.py`
4. `requirements_v3.txt`

> Sur la plupart des téléphones: touche long sur le lien → "Télécharger le fichier".

### 2.2 — Les mettre dans un dossier

Crée un dossier "whale-bot" dans ton téléphone et mets les 4 fichiers dedans.

---

## ÉTAPE 3: Créer le serveur sur Oracle Cloud (10 min)

### 3.1 — Se connecter

Ouvre Chrome sur ton téléphone, va sur:
```
cloud.oracle.com
```
Touche "Sign In" → rentre ton email + mot de passe.

### 3.2 — Aller dans "Compute"

1. Touche le **menu hamburger** (☰) en haut à gauche
2. Descends et touche **"Compute"** → **"Instances"**
3. Touche le bouton bleu **"Create instance"**

### 3.3 — Configurer le serveur

Tu vois un formulaire. Touche chaque champ et modifie:

| Champ | Valeur |
|---|---|
| **Name** | `whale-tracker` |
| **Compartment** | Laisse par défaut |
| **Placement** | Laisse par défaut |

### 3.4 — Choisir l'image (OS)

Touche **"Edit"** à côté de "Image and shape".

1. Touche **"Change image"**
2. Sélectionne **"Canonical Ubuntu"**
3. Choisis **"Ubuntu 22.04"**
4. Touche **"Select"**

### 3.5 — Choisir la forme (puissance)

Touche **"Change shape"**.

1. Sélectionne l'onglet **"Ampere"** (ARM)
2. Choisis **"VM.Standard.A1.Flex"**
3. **OCPUs**: 1
4. **Memory**: 6 GB
5. Touche **"Select"**

> 💡 Pourquoi 6GB ? Le dashboard Streamlit + le bot consomment ~2-3GB. 6GB = confortable.

### 3.6 — Ajouter les clés SSH

Touche **"Edit"** à côté de "Add SSH keys".

1. Sélectionne **"Generate a key pair for me"**
2. Touche **"Save private key"** → télécharge le fichier `.key`
3. Touche **"Save public key"** → télécharge le fichier `.pub`
4. **IMPORTANT**: Mets ces 2 fichiers dans un dossier sécurisé sur ton téléphone (Google Drive, Notes, ou fichiers).

### 3.7 — Créer le serveur

Touche le gros bouton **"Create"** en bas.

Attends 1-2 minutes. Le statut passe de "Provisioning" → "Running".

### 3.8 — Noter l'IP publique

Touche sur le nom de ton serveur (`whale-tracker`).
Tu vois un champ **"Public IP address"**.

**Note cette IP** (ex: `132.145.123.45`) dans tes notes.

---

## ÉTAPE 4: Ouvrir les ports (Firewall) (3 min)

Le dashboard web a besoin que le port 8501 soit ouvert.

### 4.1 — Aller dans le subnet

1. Touche le nom de ton serveur
2. Descends et touche **"Subnet"** (c'est un lien bleu)
3. Touche le **nom du subnet** (ex: `subnet-...`)
4. Touche l'onglet **"Security Lists"**
5. Touche le **nom de la security list** (ex: `Default Security List`)

### 4.2 — Ajouter une règle pour le dashboard

1. Touche **"Add Ingress Rules"**
2. Remplis:
   - **Source CIDR**: `0.0.0.0/0`
   - **Destination Port Range**: `8501`
   - **Description**: `Streamlit dashboard`
3. Touche **"Add Ingress Rules"**

### 4.3 — Ajouter une règle pour SSH

Normalement c'est déjà fait, mais vérifie:
- Port `22` doit être ouvert (sinon tu ne peux pas te connecter).

---

## ÉTAPE 5: Se connecter au serveur (5 min)

### 5.1 — Installer une app SSH

Va sur le Play Store/App Store et installe **"Termius"** (gratuit).

C'est la meilleure app SSH sur téléphone.

### 5.2 — Configurer Termius

1. Ouvre Termius
2. Touche le **"+"** en bas
3. Touche **"New Host"**
4. Remplis:
   - **Alias**: `whale-bot`
   - **Hostname**: L'IP que tu as notée (ex: `132.145.123.45`)
   - **Username**: `ubuntu`
   - **Password**: Laisse vide
5. Descends et touche **"Key"** → **"Import from file"**
6. Trouve le fichier `.key` que tu as téléchargé à l'étape 3.6
7. Touche **"Save"**

### 5.3 — Se connecter

Touche sur `whale-bot` dans la liste.

Tu vois un terminal noir avec du texte. C'est ton serveur !

---

## ÉTAPE 6: Installer le bot (10 min)

Dans Termius, tape ces commandes UNE PAR UNE.

### 6.1 — Mettre à jour le système

```bash
sudo apt update && sudo apt upgrade -y
```

> Attends que ça finisse (2-3 min). Tu vois plein de lignes défiler.

### 6.2 — Installer Python et les outils

```bash
sudo apt install -y python3 python3-pip python3-venv git curl
```

### 6.3 — Créer le dossier du projet

```bash
mkdir -p ~/whale-tracker && cd ~/whale-tracker
```

### 6.4 — Créer l'environnement virtuel

```bash
python3 -m venv venv
source venv/bin/activate
```

> Tu vois `(venv)` apparaître au début de la ligne. C'est bon.

### 6.5 — Installer les dépendances

```bash
pip install aiohttp websockets streamlit plotly pandas
```

> Attends 3-5 minutes. Ça télécharge plein de packages.

---

## ÉTAPE 7: Uploader les fichiers (5 min)

### 7.1 — Méthode simple: copier-coller

Dans Termius, tape:

```bash
cd ~/whale-tracker
```

Puis pour chaque fichier, tape:

```bash
nano ultimate_whale_tracker_v3.py
```

1. Sur ton téléphone, ouvre le fichier `ultimate_whale_tracker_v3.py` dans ton app Fichiers/Notes
2. Sélectionne TOUT le texte → Copier
3. Dans Termius, touche l'écran pour faire apparaître le clavier
4. Colle le texte (touche long dans le terminal → "Paste")
5. Tape: **Ctrl+X** (dans Termius: touche le bouton "Ctrl" puis "X")
6. Tape: **Y** (pour confirmer)
7. Tape: **Entrée**

Répète pour les 3 autres fichiers:
- `dashboard.py`
- `data_exporter.py`
- `requirements_v3.txt`

> 💡 C'est long mais sûr. Alternative: utiliser l'app "ServerAuditor" ou "Termius" qui supporte le transfert de fichiers SFTP.

---

## ÉTAPE 8: Configurer le bot (5 min)

### 8.1 — Créer le fichier .env

```bash
cd ~/whale-tracker
nano .env
```

Colle ce texte (modifie avec TES vraies infos):

```
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/TON_ID/TON_TOKEN
SX_BET_API_KEY=
LIMITLESS_API_KEY=
OPINION_API_KEY=
```

> Pour Discord: va sur Discord → ton canal → Paramètres → Intégrations → Webhook → Copier l'URL.

Sauvegarde: **Ctrl+X** → **Y** → **Entrée**.

### 8.2 — Sécuriser le fichier

```bash
chmod 600 .env
```

---

## ÉTAPE 9: Tester le bot (2 min)

```bash
cd ~/whale-tracker
source .env
python ultimate_whale_tracker_v3.py
```

Tu dois voir:
```
🚀 ULTIMATE WHALE TRACKER v3 DÉMARRÉ!
```

**Pour arrêter**: tape **Ctrl+C** dans Termius.

---

## ÉTAPE 10: Lancer le dashboard (2 min)

Ouvre un **NOUVEAU terminal** dans Termius (touche le "+" en bas → "New Terminal" → choisis `whale-bot`).

Dans le nouveau terminal:

```bash
cd ~/whale-tracker
source venv/bin/activate
streamlit run dashboard.py --server.port 8501 --server.address 0.0.0.0
```

Tu vois:
```
You can now view your Streamlit app in your browser.
  URL: http://0.0.0.0:8501
```

### 10.1 — Ouvrir le dashboard sur ton téléphone

Ouvre Chrome et tape:
```
http://TON_IP:8501
```

Remplace `TON_IP` par l'IP de ton serveur (ex: `132.145.123.45`).

Exemple:
```
http://132.145.123.45:8501
```

**Tu vois ton dashboard ! 🎉**

---

## ÉTAPE 11: Garder tout en ligne 24/7 (5 min)

Quand tu fermes Termius, tout s'arrête. Il faut utiliser **tmux**.

### 11.1 — Installer tmux

```bash
sudo apt install -y tmux
```

### 11.2 — Lancer le bot dans tmux

Dans Termius:

```bash
cd ~/whale-tracker
tmux new -s bot
```

Tu vois une barre verte en bas. C'est tmux.

```bash
source venv/bin/activate
source .env
python ultimate_whale_tracker_v3.py
```

**Détacher tmux** (le bot continue de tourner):
- Dans Termius: touche le bouton "Ctrl" puis tape **B**, relâche, puis tape **D**
- Ou: glisse vers la droite dans Termius pour voir les commandes tmux

Tu reviens au terminal normal. Le bot tourne en arrière-plan !

### 11.3 — Lancer le dashboard dans tmux

```bash
tmux new -s dashboard
```

```bash
cd ~/whale-tracker
source venv/bin/activate
streamlit run dashboard.py --server.port 8501 --server.address 0.0.0.0
```

**Détacher**: Ctrl+B puis D.

### 11.4 — Vérifier que ça tourne

```bash
tmux ls
```

Tu dois voir:
```
bot: 1 windows
dashboard: 1 windows
```

### 11.5 — Se reconnecter plus tard

Si tu fermes Termius et tu reviens:

```bash
tmux attach -t bot        # Pour voir le bot
tmux attach -t dashboard  # Pour voir le dashboard
```

---

## ÉTAPE 12: Commandes essentielles

| Action | Commande |
|---|---|
| **Voir les sessions tmux** | `tmux ls` |
| **Revoir le bot** | `tmux attach -t bot` |
| **Revoir le dashboard** | `tmux attach -t dashboard` |
| **Arrêter le bot** | `tmux attach -t bot` puis Ctrl+C |
| **Redémarrer le serveur** | `sudo reboot` |
| **Espace disque** | `df -h` |
| **RAM utilisée** | `free -h` |

---

## 🎯 Checklist finale

- [ ] Compte Oracle Cloud créé et activé
- [ ] Serveur Ubuntu 22.04 créé (1 OCPU, 6GB RAM)
- [ ] Port 8501 ouvert dans le firewall
- [ ] Termius installé avec la clé SSH
- [ ] Connecté au serveur
- [ ] Python + dépendances installées
- [ ] 4 fichiers uploadés sur le serveur
- [ ] `.env` créé avec le webhook Discord
- [ ] Bot testé et fonctionnel
- [ ] Dashboard accessible sur `http://TON_IP:8501`
- [ ] Bot lancé dans tmux (24/7)
- [ ] Dashboard lancé dans tmux (24/7)

---

## 🆘 Problèmes fréquents sur téléphone

### "Connection refused" sur le dashboard
→ Le port 8501 n'est pas ouvert. Retourne à l'étape 4.

### "Permission denied (publickey)" dans Termius
→ La clé SSH n'est pas bien importée. Retourne à l'étape 5.2.

### Le bot ne détecte rien
→ Normal au début. Attends 10-30 minutes qu'un gros trade arrive.

### "No space left on device"
→ `df -h` pour vérifier. Si plein: `sudo apt clean && sudo apt autoremove -y`

### Le dashboard est vide
→ Le bot doit écrire dans `/tmp/whale_tracker_data.json`. Vérifie que le bot tourne: `tmux attach -t bot`

---

**Ton bot est en ligne 24/7 ! 🐋🎉**
