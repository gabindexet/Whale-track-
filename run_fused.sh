#!/bin/bash
# 🐋 Ultimate Whale Tracker — Script de lancement (Version FUSIONNÉE)
# Lance le bot ET le dashboard ensemble

cd "$(dirname "$0")"

# Vérifier que le virtualenv existe
if [ ! -d "venv" ]; then
    echo "❌ Virtualenv non trouvé. Crée-le d'abord:"
    echo "   python3 -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install -r requirements_final.txt"
    exit 1
fi

source venv/bin/activate

# Charger les variables d'environnement
if [ -f ".env" ]; then
    export $(cat .env | xargs)
    echo "✅ Configuration chargée depuis .env"
else
    echo "⚠️  Fichier .env non trouvé. Le bot risque de ne pas fonctionner correctement."
    echo "   Copie .env.example en .env et remplis-le."
fi

echo ""
echo "🚀 Démarrage du Whale Tracker (Version FUSIONNÉE)..."
echo ""

# Lancer le bot en arrière-plan (tmux)
if ! tmux has-session -t bot 2>/dev/null; then
    echo "🐋 Lancement du bot..."
    tmux new-session -d -s bot
    tmux send-keys -t bot "cd $(pwd) && source venv/bin/activate && source .env && python ultimate_whale_tracker_fused.py" Enter
    echo "✅ Bot lancé dans tmux session 'bot'"
else
    echo "✅ Bot déjà en cours d'exécution"
fi

echo ""

# Lancer le dashboard en arrière-plan (tmux)
if ! tmux has-session -t dashboard 2>/dev/null; then
    echo "📊 Lancement du dashboard..."
    tmux new-session -d -s dashboard
    tmux send-keys -t dashboard "cd $(pwd) && source venv/bin/activate && streamlit run dashboard.py --server.port 8501 --server.address 0.0.0.0" Enter
    echo "✅ Dashboard lancé dans tmux session 'dashboard'"
    echo ""
    IP=$(curl -s ifconfig.me 2>/dev/null || echo "TON_IP")
    echo "🌐 Accède au dashboard: http://${IP}:8501"
else
    echo "✅ Dashboard déjà en cours d'exécution"
fi

echo ""
echo "📋 Commandes utiles:"
echo "   tmux attach -t bot        → Voir le bot"
echo "   tmux attach -t dashboard  → Voir le dashboard"
echo "   tmux ls                   → Lister les sessions"
echo "   ./stop.sh                 → Arrêter tout"
echo ""
