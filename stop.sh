#!/bin/bash
# 🛑 Arrêter le Whale Tracker

echo "🛑 Arrêt du Whale Tracker..."

tmux kill-session -t bot 2>/dev/null && echo "✅ Bot arrêté" || echo "ℹ️  Bot déjà arrêté"
tmux kill-session -t dashboard 2>/dev/null && echo "✅ Dashboard arrêté" || echo "ℹ️  Dashboard déjà arrêté"

echo ""
echo "🐋 Whale Tracker arrêté."
