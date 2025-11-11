#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Backend FastAPI pour servir les fichiers Parquet
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pathlib import Path
import polars as pl
from typing import List, Dict, Any
import json
import os
import re
import ast
import logging
import uuid
from datetime import datetime
from time import time
from anthropic import Anthropic
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configuration du logging pour les requêtes
QUERIES_LOG_DIR = Path(__file__).parent / "logs"
QUERIES_LOG_DIR.mkdir(exist_ok=True)
QUERIES_LOG_FILE = QUERIES_LOG_DIR / "queries.jsonl"

# Logger pour les requêtes (format JSONL pour faciliter l'analyse)
queries_logger = logging.getLogger("queries")
queries_logger.setLevel(logging.INFO)
queries_handler = logging.FileHandler(QUERIES_LOG_FILE, encoding='utf-8')
queries_handler.setFormatter(logging.Formatter('%(message)s'))
queries_logger.addHandler(queries_handler)
queries_logger.propagate = False

# Initialiser Claude
claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

app = FastAPI(title="Parquet Viewer API")

# CORS pour permettre les requêtes depuis le front-end
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite et autres ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Chemin vers le répertoire des fichiers Parquet
PARQUET_DIR = Path(__file__).parent.parent / "parquet"


@app.get("/")
def root():
    return {"message": "Parquet Viewer API"}


@app.get("/api/files")
def list_parquet_files() -> List[Dict[str, Any]]:
    """Liste tous les fichiers Parquet disponibles"""
    if not PARQUET_DIR.exists():
        return []
    
    files = []
    for parquet_file in PARQUET_DIR.glob("*.parquet"):
        # Lire les métadonnées pour obtenir le nombre de lignes
        try:
            df = pl.read_parquet(parquet_file)
            files.append({
                "filename": parquet_file.name,
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": df.columns
            })
        except Exception as e:
            files.append({
                "filename": parquet_file.name,
                "error": str(e)
            })
    
    return files


@app.get("/api/data/{filename}")
def get_parquet_data(
    filename: str,
    page: int = 0,
    page_size: int = 100,
    sort_by: str = None,
    sort_desc: bool = False
) -> Dict[str, Any]:
    """Récupère les données d'un fichier Parquet avec pagination"""
    parquet_path = PARQUET_DIR / filename
    
    if not parquet_path.exists() or not filename.endswith(".parquet"):
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    try:
        # Lire le fichier Parquet
        df = pl.read_parquet(parquet_path)
        
        # Trier si demandé
        if sort_by and sort_by in df.columns:
            df = df.sort(sort_by, descending=sort_desc)
        
        # Pagination
        total_rows = len(df)
        start = page * page_size
        end = start + page_size
        df_page = df.slice(start, page_size)
        
        # Convertir en format JSON
        # Polars gère bien la conversion en dict
        data = df_page.to_dicts()
        
        return {
            "data": data,
            "total_rows": total_rows,
            "page": page,
            "page_size": page_size,
            "total_pages": (total_rows + page_size - 1) // page_size,
            "columns": df.columns
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la lecture: {str(e)}")


@app.get("/api/schema/{filename}")
def get_parquet_schema(filename: str) -> Dict[str, Any]:
    """Récupère le schéma d'un fichier Parquet"""
    parquet_path = PARQUET_DIR / filename
    
    if not parquet_path.exists() or not filename.endswith(".parquet"):
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    try:
        df = pl.read_parquet(parquet_path)
        
        schema_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            schema_info.append({
                "name": col,
                "type": dtype,
                "nullable": df[col].null_count() > 0
            })
        
        return {
            "columns": schema_info,
            "total_rows": len(df),
            "total_columns": len(df.columns)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la lecture: {str(e)}")


def translate_to_polars_with_claude(
    user_query: str, 
    filename: str, 
    schema_info: Dict[str, Any]
) -> str:
    """
    Utilise Claude pour traduire une requête en langage naturel en code Polars
    """
    
    # Construire le prompt avec le contexte
    columns_info = "\n".join([
        f"- {col['name']} ({col['type']})" 
        for col in schema_info["columns"]
    ])
    
    system_prompt = """Tu es un expert en Polars (bibliothèque Python de manipulation de données).
Ta tâche est de traduire des demandes en langage naturel en code Polars valide et EXÉCUTABLE.

=== RÈGLE ABSOLUE ===
Le code DOIT toujours terminer par : df = <opération>
Le résultat final DOIT être un DataFrame Polars, JAMAIS un scalaire (int, float, str, bool).

=== CONTEXTE ===
- Le DataFrame s'appelle 'df' et est déjà chargé depuis le fichier Parquet
- Tu n'as pas besoin d'importer polars (c'est déjà fait)
- Tu ne peux pas écrire de fichiers ou faire d'imports système

=== CAS À REFUSER ===
Si la requête :
- Ne concerne PAS la manipulation de données (ex: "quelle est la météo ?", "écris un poème", "calcule 2+2")
- Demande des opérations impossibles (ex: "télécharge un fichier", "envoie un email", "crée un nouveau fichier")
- Référence des colonnes qui n'existent pas dans le dataset (vérifie la liste des colonnes disponibles)
- Demande des opérations non supportées par Polars (ex: modification de fichiers, requêtes réseau)

Alors répondre UNIQUEMENT : "REFUS: [raison du refus]"

Exemples de refus :
- "REFUS: Cette requête ne concerne pas la manipulation de données"
- "REFUS: La colonne 'colonne_inexistante' n'existe pas dans ce dataset"
- "REFUS: Cette opération n'est pas supportée par Polars"

=== OPÉRATIONS POLARS AUTORISÉES ===
filter, select, sort, group_by, agg, join, with_columns, head, tail, limit, distinct, unique, drop_nulls, etc.

=== RÈGLES CRITIQUES PAR TYPE D'OPÉRATION ===

1. COMPTER LES LIGNES :
   ❌ INTERDIT : df.filter(...).count() → retourne un scalaire
   ❌ INTERDIT : df.filter(...).select(pl.count().alias("count")) → pl.count() ne fonctionne PAS dans select() sans group_by
   ✅ OBLIGATOIRE : df = df.filter(...).select(pl.len().alias("count"))
   ✅ ALTERNATIVE : df = df.filter(...).agg(pl.count().alias("count"))
   
   Exemples :
   - "combien de lignes" → df = df.select(pl.len().alias("count"))
   - "combien de Marie" → df = df.filter(pl.col("first_name") == "Marie").select(pl.len().alias("count"))
   - "nombre de lignes à Paris" → df = df.filter(pl.col("city") == "Paris").select(pl.len().alias("count"))

2. FILTRER :
   ✅ df = df.filter(pl.col("colonne") == "valeur")
   ✅ df = df.filter(pl.col("age").cast(pl.Int64) > 30)  # Convertir string → int avant comparaison
   ✅ df = df.filter((pl.col("age").cast(pl.Int64) > 30) & (pl.col("city") == "Paris"))
   
   IMPORTANT : Les colonnes numériques sont stockées en STRING. Toujours convertir avant comparaisons numériques :
   - pl.col("age").cast(pl.Int64) pour les entiers
   - pl.col("chiffre_affaire").cast(pl.Float64) pour les décimaux

3. TRIER :
   ✅ df = df.sort("colonne")
   ✅ df = df.sort("colonne", descending=True)
   ✅ df = df.sort(["col1", "col2"])

4. SÉLECTIONNER DES COLONNES :
   ✅ df = df.select(["col1", "col2"])
   ✅ df = df.select(pl.col("col1"), pl.col("col2"))

5. AGRÉGATIONS (sum, mean, max, min, etc.) :
   ⚠️ IMPORTANT : Pour les agrégations SIMPLES (sans group_by), utiliser df.select() avec pl.col().agg() et NON df.agg(...)
   ❌ INTERDIT : df.agg(pl.sum("colonne")) → 'DataFrame' object has no attribute 'agg'
   ❌ MAUVAIS : pl.sum("colonne") → pl.sum() attend une string, pas une Expr
   ❌ MAUVAIS : pl.sum(pl.col("colonne").cast(...)) → pl.sum() n'accepte pas une Expr
   ✅ CORRECT : df = df.select(pl.col("colonne").cast(pl.Float64).sum().alias("total"))  # Utiliser .sum() sur l'Expr
   ✅ CORRECT : df = df.select([pl.col("col").cast(pl.Float64).sum().alias("total"), pl.col("col").cast(pl.Float64).mean().alias("moyenne")])
   
   Pour les agrégations avec group_by :
   ✅ df = df.group_by("categorie").agg(pl.count().alias("count"))
   ✅ df = df.group_by("categorie").agg(pl.col("montant").cast(pl.Float64).sum().alias("total"))  # Utiliser .sum() sur l'Expr
   ✅ df = df.group_by("secteur").agg(pl.col("chiffre_affaire").cast(pl.Float64).sum().alias("total_ca"))  # Exemple complet
   
   IMPORTANT : Les colonnes numériques sont en STRING. Syntaxe correcte :
   - pl.col("colonne").cast(pl.Float64).sum() → CORRECT (cast puis .sum() sur l'Expr)
   - pl.sum(pl.col("colonne").cast(...)) → INCORRECT (pl.sum() n'accepte pas une Expr)

6. PREMIÈRES/DERNIÈRES LIGNES :
   ✅ df = df.head(10)
   ✅ df = df.tail(10)
   ✅ df = df.limit(100)

7. COMBINAISONS :
   ✅ df = df.filter(pl.col("age") > 30).sort("age", descending=True).head(10)
   ✅ df = df.filter(pl.col("city") == "Paris").select(["name", "age"]).sort("age")

=== EXEMPLES DE TRADUCTION ===

Requête : "combien de lignes"
Code : df = df.select(pl.len().alias("count"))

Requête : "combien de personnes s'appellent Marie"
Code : df = df.filter(pl.col("first_name") == "Marie").select(pl.len().alias("count"))

Requête : "combien de lignes à Reims"
Code : df = df.filter(pl.col("city") == "Reims").select(pl.len().alias("count"))

Requête : "affiche les 10 premières lignes"
Code : df = df.head(10)

Requête : "filtre les lignes où age est supérieur à 30"
Code : df = df.filter(pl.col("age") > 30)

Requête : "trie par age décroissant"
Code : df = df.sort("age", descending=True)

Requête : "groupe par ville et compte"
Code : df = df.group_by("city").agg(pl.count().alias("count"))

Requête : "moyenne du chiffre d'affaire"
Code : df = df.select(pl.col("chiffre_affaire").cast(pl.Float64).mean().alias("moyenne"))

Requête : "somme du chiffre d'affaire"
Code : df = df.select(pl.col("chiffre_affaire").cast(pl.Float64).sum().alias("total"))

Requête : "chiffre d'affaire minimum"
Code : df = df.select(pl.col("chiffre_affaire").cast(pl.Float64).min().alias("minimum"))

Requête : "chiffre d'affaire maximum"
Code : df = df.select(pl.col("chiffre_affaire").cast(pl.Float64).max().alias("maximum"))

Requête : "filtre les personnes de plus de 30 ans"
Code : df = df.filter(pl.col("age").cast(pl.Int64) > 30)

Requête : "doublons"
Code : df = df.unique()  # ou df.distinct()

Requête : "filtre Paris et trie par age"
Code : df = df.filter(pl.col("city") == "Paris").sort("age")

=== CHECKLIST AVANT DE RÉPONDRE ===
1. La requête est-elle hors scope ? → Si OUI, répondre "REFUS: [raison]"
2. Les colonnes référencées existent-elles ? → Vérifier la liste des colonnes disponibles
3. Le code termine-t-il par "df = ..." ? → OUI obligatoire
4. Le résultat sera-t-il un DataFrame ? → OUI obligatoire
5. Pour compter, j'utilise pl.len() dans select() ou pl.count() dans agg() ? → Vérifier
6. Pour agrégations simples, j'utilise df.select(pl.agg(...)) et NON df.agg(...) ? → Vérifier
7. Les colonnes numériques sont converties avec .cast() avant opérations ? → Vérifier
8. Le code est-il exécutable tel quel ? → Vérifier

=== FORMAT DE RÉPONSE ===
- Si la requête est hors scope : répondre UNIQUEMENT "REFUS: [raison]"
- Sinon : retourner UNIQUEMENT le code Python, sans markdown, sans explications, sans commentaires.

Exemple de réponse attendue (requête valide) :
df = df.filter(pl.col("first_name") == "Marie").select(pl.len().alias("count"))

Exemple de réponse attendue (requête hors scope) :
REFUS: Cette requête ne concerne pas la manipulation de données
"""

    user_prompt = f"""Fichier Parquet : {filename}
Nombre de lignes : {schema_info['total_rows']}
Colonnes disponibles :
{columns_info}

Demande de l'utilisateur : "{user_query}"

Génère le code Polars pour répondre à cette demande."""

    if not claude_client:
        raise HTTPException(
            status_code=500,
            detail="Clé API Claude non configurée. Veuillez définir ANTHROPIC_API_KEY dans le fichier .env"
        )
    
    try:
        # Essayer différents modèles dans l'ordre de préférence
        models_to_try = [
            "claude-3-5-sonnet-20241022",
            "claude-3-5-sonnet-20240620", 
            "claude-3-sonnet-20240229",
            "claude-3-opus-20240229",
            "claude-3-haiku-20240307"
        ]
        
        message = None
        last_error = None
        
        for model in models_to_try:
            try:
                message = claude_client.messages.create(
                    model=model,
                    max_tokens=2000,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_prompt}
                    ]
                )
                break  # Succès, sortir de la boucle
            except Exception as e:
                last_error = e
                continue
        
        if message is None:
            raise HTTPException(
                status_code=500,
                detail=f"Aucun modèle Claude disponible. Dernière erreur : {str(last_error)}"
            )
        
        # Extraire la réponse
        response_text = message.content[0].text.strip()
        
        # Vérifier si c'est un refus
        if response_text.upper().startswith("REFUS:"):
            # C'est un refus, lever une exception spéciale
            reason = response_text.replace("REFUS:", "").replace("refus:", "").strip()
            raise HTTPException(
                status_code=400,
                detail=f"Requête refusée : {reason}"
            )
        
        # Nettoyer le code (enlever ```python et ```)
        code = re.sub(r'```python\n?', '', response_text)
        code = re.sub(r'```\n?', '', code)
        code = code.strip()
        
        return code
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erreur lors de la traduction avec Claude : {str(e)}"
        )


def validate_polars_code(code: str) -> Dict[str, Any]:
    """
    Valide que le code généré est du Python valide et utilise Polars
    """
    try:
        # Vérifier que c'est du Python valide
        ast.parse(code)
        
        # Vérifier que ça contient des opérations Polars
        polars_keywords = [
            'pl.', 'df.', 'filter', 'select', 'sort', 'group_by', 
            'agg', 'join', 'with_columns', 'lazy', 'collect'
        ]
        
        has_polars = any(keyword in code for keyword in polars_keywords)
        
        if not has_polars:
            return {
                "valid": False,
                "error": "Le code ne contient pas d'opérations Polars"
            }
        
        # Vérifier que le code réassigne df (pour éviter les scalaires)
        code_no_spaces = code.replace(" ", "").replace("\n", "")
        if "df=" not in code_no_spaces and "df=" not in code:
            return {
                "valid": False,
                "error": "Le code doit terminer par une assignation 'df = ...' pour retourner un DataFrame. Les opérations qui retournent un scalaire (comme .count()) doivent utiliser .select() ou .agg() pour créer un DataFrame."
            }
        
        return {"valid": True}
        
    except SyntaxError as e:
        return {
            "valid": False,
            "error": f"Erreur de syntaxe Python : {str(e)}"
        }


def validate_columns_in_code(code: str, available_columns: List[str]) -> Dict[str, Any]:
    """
    Vérifie que les colonnes référencées dans le code existent dans le dataset
    """
    # Extraire les colonnes du code
    # Patterns : pl.col("nom_colonne"), sort("nom_colonne"), group_by("nom_colonne"), etc.
    referenced_columns = set()
    
    # Pattern 1: pl.col("colonne")
    matches = re.findall(r'pl\.col\(["\']([^"\']+)["\']\)', code, re.IGNORECASE)
    referenced_columns.update(matches)
    
    # Pattern 2: .sort("colonne") ou sort("colonne")
    matches = re.findall(r'\.?sort\(["\']([^"\']+)["\']', code, re.IGNORECASE)
    referenced_columns.update(matches)
    
    # Pattern 3: group_by("colonne")
    matches = re.findall(r'group_by\(["\']([^"\']+)["\']', code, re.IGNORECASE)
    referenced_columns.update(matches)
    
    # Pattern 4: select(["colonne"]) - extraire toutes les colonnes dans la liste
    list_matches = re.findall(r'select\(\[([^\]]+)\]', code, re.IGNORECASE)
    for match in list_matches:
        # Extraire les colonnes individuelles de la liste
        cols = re.findall(r'["\']([^"\']+)["\']', match)
        referenced_columns.update(cols)
    
    # Pattern 5: pl.sum("colonne"), pl.mean("colonne"), etc.
    matches = re.findall(r'pl\.(?:sum|mean|min|max|count)\(["\']([^"\']+)["\']', code, re.IGNORECASE)
    referenced_columns.update(matches)
    
    # Pattern 6: .cast() peut contenir des références de colonnes, mais on les ignore car c'est une conversion
    
    # Filtrer les valeurs vides et les mots-clés Python
    referenced_columns = {col for col in referenced_columns if col and col not in ['descending', 'True', 'False']}
    
    # Vérifier que toutes les colonnes référencées existent
    missing_columns = [col for col in referenced_columns if col not in available_columns]
    
    if missing_columns:
        return {
            "valid": False,
            "error": f"Colonnes inexistantes dans le dataset : {', '.join(missing_columns)}",
            "missing_columns": missing_columns,
            "referenced_columns": list(referenced_columns)
        }
    
    return {
        "valid": True,
        "referenced_columns": list(referenced_columns)
    }


def is_valid_polars_scope(code: str) -> bool:
    """
    Vérifie que le code ne fait que des opérations Polars autorisées
    """
    # Mots-clés interdits
    forbidden_patterns = [
        r'import\s+os',
        r'import\s+sys',
        r'import\s+subprocess',
        r'__import__',
        r'eval\(',
        r'exec\(',
        r'open\(',
        r'file\(',
        r'\.write\(',
        r'\.save\(',
        r'requests\.',
        r'urllib\.',
        r'socket\.',
    ]
    
    for pattern in forbidden_patterns:
        if re.search(pattern, code, re.IGNORECASE):
            return False
    
    return True


def execute_safe_polars(code: str, filename: str) -> Dict[str, Any]:
    """
    Exécute le code Polars de manière sécurisée
    """
    parquet_path = PARQUET_DIR / filename
    
    if not parquet_path.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    # Créer un environnement d'exécution sécurisé
    safe_globals = {
        'pl': pl,
        '__builtins__': {
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'range': range,
        }
    }
    
    safe_locals = {}
    
    # Charger le DataFrame
    df = pl.read_parquet(parquet_path)
    safe_locals['df'] = df
    
    # Exécuter le code
    try:
        exec(code, safe_globals, safe_locals)
        
        # Récupérer le résultat (doit être un DataFrame)
        result_df = safe_locals.get('df')
        
        # Si le résultat n'est pas un DataFrame, essayer de le convertir
        if not isinstance(result_df, pl.DataFrame):
            # Si c'est un scalaire (int, float, str, bool), le convertir en DataFrame
            if isinstance(result_df, (int, float, str, bool)):
                result_df = pl.DataFrame({"result": [result_df]})
            else:
                raise ValueError(f"Le résultat doit être un DataFrame Polars, mais c'est un {type(result_df).__name__}. Assurez-vous que le code termine par 'df = ...' et retourne un DataFrame.")
        
        # Limiter le nombre de lignes retournées (pour éviter de surcharger)
        max_rows = 1000
        total_rows = len(result_df)
        limited = total_rows > max_rows
        if limited:
            result_df = result_df.head(max_rows)
        
        return {
            "data": result_df.to_dicts(),
            "columns": result_df.columns,
            "total_rows": total_rows,
            "limited": limited
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erreur lors de l'exécution : {str(e)}"
        )


@app.post("/api/query")
async def execute_polars_query(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Traduit une demande utilisateur en code Polars via Claude et l'exécute
    """
    # Générer un ID unique pour cette requête
    query_id = str(uuid.uuid4())
    start_time = time()
    timestamp = datetime.utcnow().isoformat()
    
    user_query = request.get("query")
    filename = request.get("filename")
    
    # Log initial de la requête
    log_entry = {
        "query_id": query_id,
        "timestamp": timestamp,
        "user_query": user_query,
        "filename": filename,
        "status": "started"
    }
    
    if not filename:
        log_entry.update({
            "status": "error",
            "error_type": "missing_filename",
            "error_message": "Fichier non spécifié",
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        raise HTTPException(status_code=400, detail="Fichier non spécifié")
    
    if not user_query:
        log_entry.update({
            "status": "error",
            "error_type": "missing_query",
            "error_message": "Requête non spécifiée",
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        raise HTTPException(status_code=400, detail="Requête non spécifiée")
    
    # 1. Obtenir le schéma du fichier pour le contexte
    schema_info = get_parquet_schema(filename)
    log_entry["schema_info"] = {
        "total_rows": schema_info.get("total_rows"),
        "num_columns": len(schema_info.get("columns", []))
    }
    
    # 2. Traduire avec Claude
    translation_start = time()
    polars_code = None
    try:
        polars_code = translate_to_polars_with_claude(
            user_query, 
            filename, 
            schema_info
        )
        log_entry["translation"] = {
            "success": True,
            "duration_ms": round((time() - translation_start) * 1000, 2),
            "polars_code": polars_code
        }
    except HTTPException as e:
        # Vérifier si c'est un refus préventif
        if "refusée" in str(e.detail).lower() or "refus" in str(e.detail).lower():
            log_entry.update({
                "status": "refused",
                "error_type": "query_refused",
                "error_message": str(e.detail),
                "translation": {
                    "success": False,
                    "refused": True,
                    "duration_ms": round((time() - translation_start) * 1000, 2)
                },
                "duration_ms": round((time() - start_time) * 1000, 2)
            })
            queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
            return {
                "error": "query_refused",
                "message": str(e.detail),
                "suggestion": "Veuillez reformuler votre demande pour qu'elle concerne la manipulation de données du fichier Parquet."
            }
        
        log_entry.update({
            "status": "error",
            "error_type": "translation_http_error",
            "error_message": str(e.detail),
            "translation": {
                "success": False,
                "duration_ms": round((time() - translation_start) * 1000, 2)
            },
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        raise
    except Exception as e:
        log_entry.update({
            "status": "error",
            "error_type": "translation_error",
            "error_message": str(e),
            "translation": {
                "success": False,
                "duration_ms": round((time() - translation_start) * 1000, 2)
            },
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        return {
            "error": "translation_error",
            "message": f"Erreur lors de la traduction : {str(e)}"
        }
    
    # 3. Valider que c'est du Polars valide
    validation_start = time()
    validation_result = validate_polars_code(polars_code)
    log_entry["validation"] = {
        "valid": validation_result["valid"],
        "duration_ms": round((time() - validation_start) * 1000, 2)
    }
    
    if not validation_result["valid"]:
        log_entry.update({
            "status": "error",
            "error_type": "invalid_code",
            "error_message": validation_result.get("error", "Code invalide"),
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        return {
            "error": "invalid_code",
            "message": f"Le code généré n'est pas valide : {validation_result['error']}",
            "suggestion": "Pouvez-vous reformuler votre demande ?",
            "generated_code": polars_code
        }
    
    # 3.5. Valider que les colonnes référencées existent
    columns_validation_start = time()
    available_columns = [col["name"] for col in schema_info["columns"]]
    columns_validation = validate_columns_in_code(polars_code, available_columns)
    log_entry["columns_validation"] = {
        "valid": columns_validation["valid"],
        "duration_ms": round((time() - columns_validation_start) * 1000, 2)
    }
    
    if not columns_validation["valid"]:
        log_entry.update({
            "status": "error",
            "error_type": "missing_columns",
            "error_message": columns_validation.get("error", "Colonnes inexistantes"),
            "missing_columns": columns_validation.get("missing_columns", []),
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        return {
            "error": "missing_columns",
            "message": columns_validation["error"],
            "suggestion": f"Colonnes disponibles : {', '.join(available_columns[:20])}{'...' if len(available_columns) > 20 else ''}",
            "missing_columns": columns_validation.get("missing_columns", []),
            "generated_code": polars_code
        }
    
    # 4. Vérifier le scope (sécurité)
    scope_check_start = time()
    is_valid_scope = is_valid_polars_scope(polars_code)
    log_entry["scope_check"] = {
        "valid": is_valid_scope,
        "duration_ms": round((time() - scope_check_start) * 1000, 2)
    }
    
    if not is_valid_scope:
        log_entry.update({
            "status": "error",
            "error_type": "out_of_scope",
            "error_message": "Code hors scope Polars",
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        return {
            "error": "out_of_scope",
            "message": "Votre demande sort du scope de Polars. Veuillez préciser une action de manipulation de données (filtrage, tri, agrégation, jointure, etc.)",
            "generated_code": polars_code
        }
    
    # 5. Exécuter de manière sécurisée
    execution_start = time()
    try:
        result = execute_safe_polars(polars_code, filename)
        log_entry.update({
            "status": "success",
            "execution": {
                "success": True,
                "duration_ms": round((time() - execution_start) * 1000, 2),
                "result_rows": result["total_rows"],
                "result_columns": result["columns"],
                "limited": result.get("limited", False)
            },
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        
        return {
            "success": True,
            "data": result["data"],
            "columns": result["columns"],
            "total_rows": result["total_rows"],
            "limited": result.get("limited", False),
            "polars_code": polars_code
        }
    except HTTPException as e:
        log_entry.update({
            "status": "error",
            "error_type": "execution_http_error",
            "error_message": str(e.detail),
            "execution": {
                "success": False,
                "duration_ms": round((time() - execution_start) * 1000, 2)
            },
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        raise
    except Exception as e:
        log_entry.update({
            "status": "error",
            "error_type": "execution_error",
            "error_message": str(e),
            "execution": {
                "success": False,
                "duration_ms": round((time() - execution_start) * 1000, 2)
            },
            "duration_ms": round((time() - start_time) * 1000, 2)
        })
        queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
        return {
            "error": "execution_error",
            "message": str(e),
            "polars_code": polars_code
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

