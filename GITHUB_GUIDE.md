# 🐋 Ultimate Whale Tracker — Guide GitHub

## Dois-je mettre mon projet sur GitHub ?

**OUI**, mais avec précaution. Voici ce que tu dois savoir.

---

## ✅ Ce que tu PEUX mettre sur GitHub

| Fichier | Pourquoi |
|---|---|
| `ultimate_whale_tracker_fused.py` | Code source du bot |
| `dashboard.py` | Code source du dashboard |
| `requirements_final.txt` | Dépendances |
| `run_fused.sh` | Script de lancement |
| `stop.sh` | Script d'arrêt |
| `whale-tracker.service` | Service systemd |
| `Dockerfile` | Image Docker |
| `docker-compose.yml` | Orchestration Docker |
| `.gitignore` | Fichiers à exclure |
| `README.md` | Documentation |

---

## ❌ Ce que tu ne dois JAMAIS mettre sur GitHub

| Fichier | Risque |
|---|---|
| `.env` | Contient ton **webhook Discord** et tes **clés API** |
| `*.log` | Peut contenir des infos sensibles |
| `*.pem`, `*.key` | Clés SSH privées |
| `venv/` | Environnement virtuel (inutile et lourd) |

> ⚠️ **Si tu pushes ton .env, n'importe qui peut:**
> - Envoyer des messages sur ton canal Discord
> - Utiliser tes clés API à ta place
> - Vider ton compte si tu as des clés avec fonds

---

## 🚀 Comment créer ton repo GitHub (depuis ton téléphone)

### Étape 1: Créer le compte GitHub

1. Ouvre Chrome sur ton téléphone
2. Va sur **github.com**
3. Touche **"Sign up"**
4. Remplis email, mot de passe, username
5. Vérifie ton email

### Étape 2: Créer le repository

1. Sur GitHub, touche le **"+"** en haut à droite
2. Touche **"New repository"**
3. **Repository name**: `ultimate-whale-tracker`
4. **Description**: `Multi-platform prediction market whale tracker with Smart Money scoring`
5. Laisse **"Public"** (ou "Private" si tu veux)
6. Touche **"Create repository"**

### Étape 3: Uploader les fichiers (méthode simple)

1. Sur la page du repo, touche **"uploading an existing file"**
2. Touche **"choose your files"**
3. Sélectionne ces fichiers depuis ton téléphone:
   - `ultimate_whale_tracker_fused.py`
   - `dashboard.py`
   - `requirements_final.txt`
   - `run_fused.sh`
   - `stop.sh`
   - `whale-tracker.service`
   - `Dockerfile`
   - `docker-compose.yml`
   - `.gitignore`
4. Touche **"Commit changes"**

> 💡 **NE SÉLECTIONNE PAS** `.env`, `*.log`, ou `venv/`

### Étape 4: Vérifier que .env est bien ignoré

1. Sur GitHub, vérifie que le fichier `.gitignore` est bien uploadé
2. Vérifie que `.env` n'apparaît PAS dans la liste des fichiers
3. Si `.env` est là → **supprime-le immédiatement** et régénère tes clés

---

## 🔧 Comment cloner le repo sur ton serveur

### Depuis ton serveur (Termius):

```bash
# Installer git
sudo apt install -y git

# Cloner TON repo (remplace par ton vrai username)
git clone https://github.com/TON_USERNAME/ultimate-whale-tracker.git
cd ultimate-whale-tracker

# Créer le virtualenv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements_final.txt

# Créer le .env localement (NE PAS le mettre sur GitHub!)
cp .env.example .env
nano .env  # Remplis avec TES vraies clés

# Lancer
chmod +x run_fused.sh
./run_fused.sh
```

---

## 🔄 Workflow recommandé

```
Sur ton téléphone:
  1. Modifie le code dans l'app GitHub ou Notes
  2. Upload sur GitHub (web interface)

Sur ton serveur (Termius):
  3. git pull origin main
  4. ./stop.sh
  5. ./run_fused.sh
```

---

## 🛡️ Sécurité supplémentaire

### Si tu as déjà pushé ton .env par erreur

1. **Supprime le fichier** de GitHub immédiatement
2. **Régénère TOUTES tes clés**:
   - Recrée le webhook Discord
   - Régénère les clés API SX Bet, Limitless, Opinion
3. **Change le .env** sur ton serveur avec les nouvelles clés
4. **Vérifie l'historique** Git pour qu'il n'y ait plus trace des anciennes clés

### Utiliser GitHub Secrets (avancé)

Si tu veux automatiser le déploiement avec GitHub Actions:
- Va dans **Settings → Secrets and variables → Actions**
- Ajoute tes clés comme **Repository secrets**
- Le bot les récupère automatiquement lors du déploiement

---

## 📱 Alternative: Ne pas utiliser GitHub

Si tu ne veux pas t'embêter avec GitHub:

1. Garde les fichiers sur ton téléphone (dans un dossier)
2. Upload-les directement sur le serveur via **Termius SFTP** ou **copier-coller**
3. Pas besoin de versionning — le code est sur ton serveur

> GitHub est utile pour:
> - Sauvegarder ton code
> - Partager avec d'autres
> - Suivre les modifications
> - Déployer automatiquement

---

**Résumé: Mets le code sur GitHub, garde tes secrets (.env) pour toi.** 🔒
