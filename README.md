# Parquet Viewer

Application web pour visualiser et explorer des fichiers Parquet avec un tableur interactif et un assistant de chat alimenté par Claude (Anthropic).

## 🎉 Refactoring Complet

**Le projet a été entièrement refactorisé !** Voir [REFACTORING.md](./REFACTORING.md) pour les détails.

## Structure du projet

```
test-soft/
├── backend/
│   ├── app/                    # Application modulaire
│   │   ├── models/            # Modèles Pydantic
│   │   ├── routes/            # Routes API
│   │   ├── services/          # Logique métier
│   │   ├── utils/             # Utilitaires
│   │   ├── prompts/           # Prompts système
│   │   ├── config.py          # Configuration
│   │   └── main.py            # Point d'entrée FastAPI
│   ├── run.py                 # Démarrage application
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── api/               # Service API
│       ├── config/            # Configuration
│       ├── types/             # Types TypeScript
│       ├── hooks/             # Hooks personnalisés
│       ├── utils/             # Utilitaires
│       └── components/        # Composants React
├── parquet/                   # Fichiers Parquet générés
└── *.csv                      # Fichiers CSV sources
```

## Installation

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configurer la clé API Claude
cp .env.example .env
# Éditer .env et ajouter votre ANTHROPIC_API_KEY
```

### Frontend

```bash
cd frontend
npm install
```

## Démarrage

### 1. Démarrer le backend

```bash
cd backend
source venv/bin/activate
python run.py
```

Le serveur API sera accessible sur `http://localhost:8000`

### 2. Démarrer le frontend

```bash
cd frontend
npm run dev
```

L'application sera accessible sur `http://localhost:5173`

## Fonctionnalités

- **Sélection de fichiers** : Choisissez parmi les fichiers Parquet disponibles
- **Tableur interactif** : Visualisez les données avec TanStack Table
  - Tri par colonnes
  - Pagination
  - Recherche et filtrage
- **Chat assistant** : Interface de chat pour interagir avec vos données

## Génération des fichiers Parquet

Pour générer les fichiers CSV et les convertir en Parquet :

```bash
# Générer les CSV
python3 generate_csv_datasets.py

# Convertir en Parquet
source venv/bin/activate
python3 csv_to_parquet.py
```

Les fichiers Parquet seront créés dans le répertoire `parquet/`.

