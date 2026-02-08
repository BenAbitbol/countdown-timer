#!/bin/bash
# ═══════════════════════════════════════════════════════════════
#  Email Countdown Timer - Démarrage automatique (Mac)
#  Double-clique sur ce fichier pour lancer le serveur !
# ═══════════════════════════════════════════════════════════════

# Se placer dans le bon dossier
cd "$(dirname "$0")"

echo ""
echo "  ⏱️  Email Countdown Timer"
echo "  ════════════════════════════"
echo ""

# Vérifier Python
if ! command -v python3 &> /dev/null; then
    echo "  ❌ Python 3 n'est pas installé."
    echo ""
    echo "  Pour l'installer :"
    echo "  1. Ouvre le Terminal (Cmd+Espace → tape 'Terminal')"
    echo "  2. Tape : xcode-select --install"
    echo "  3. Puis relance ce script"
    echo ""
    read -p "  Appuie sur Entrée pour fermer..."
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
echo "  ✅ $PYTHON_VERSION trouvé"

# Installer Pillow si nécessaire
echo "  📦 Vérification de Pillow (génération d'images)..."
if ! python3 -c "import PIL" 2>/dev/null; then
    echo "  📥 Installation de Pillow..."
    pip3 install pillow --user --break-system-packages 2>/dev/null || pip3 install pillow --user 2>/dev/null || pip3 install pillow 2>/dev/null
    if ! python3 -c "import PIL" 2>/dev/null; then
        echo "  ❌ Impossible d'installer Pillow automatiquement."
        echo "  Essaie manuellement dans le Terminal :"
        echo "     pip3 install pillow"
        read -p "  Appuie sur Entrée pour fermer..."
        exit 1
    fi
fi
echo "  ✅ Pillow OK"

# Vérifier si le port est déjà utilisé
if lsof -Pi :8080 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo ""
    echo "  ⚠️  Le port 8080 est déjà utilisé."
    echo "  Le serveur tourne peut-être déjà ?"
    echo "  👉 Ouvre http://localhost:8080 dans ton navigateur"
    echo ""
    read -p "  Appuie sur Entrée pour fermer..."
    exit 0
fi

echo ""
echo "  🚀 Démarrage du serveur..."
echo "  ──────────────────────────"
echo ""
echo "  👉 Ouvre ton navigateur à : http://localhost:8080"
echo ""
echo "  Pour arrêter : ferme cette fenêtre ou appuie sur Ctrl+C"
echo ""

# Ouvrir le navigateur automatiquement après 2 secondes
(sleep 2 && open "http://localhost:8080") &

# Lancer le serveur
python3 app.py --stdlib
