#!/bin/bash

# Script de démarrage pour Parquet Viewer

echo "🚀 Démarrage de Parquet Viewer..."

# Vérifier si le répertoire parquet existe
if [ ! -d "parquet" ]; then
    echo "⚠️  Le répertoire 'parquet' n'existe pas."
    echo "📦 Génération des fichiers Parquet..."
    source venv/bin/activate
    python3 csv_to_parquet.py
fi

# Démarrer le backend
echo "🔧 Démarrage du backend..."
cd backend
source ../venv/bin/activate
python main.py &
BACKEND_PID=$!
cd ..

# Attendre que le backend soit prêt
sleep 2

# Démarrer le frontend
echo "🎨 Démarrage du frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Application démarrée !"
echo "📊 Backend: http://localhost:8000"
echo "🌐 Frontend: http://localhost:5173"
echo ""
echo "Appuyez sur Ctrl+C pour arrêter les serveurs"

# Attendre l'interruption
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait

