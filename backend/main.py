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
from anthropic import Anthropic
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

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
Ta tâche est de traduire des demandes en langage naturel en code Polars valide.

RÈGLES IMPORTANTES :
1. Génère UNIQUEMENT du code Python Polars valide
2. Le DataFrame s'appelle 'df' et est déjà chargé depuis le fichier Parquet
3. Utilise uniquement les opérations Polars : filter, select, sort, group_by, agg, join, with_columns, etc.
4. Retourne le code Python brut, sans markdown, sans explications
5. Le code doit être exécutable directement
6. Ne génère QUE des opérations de lecture/transformation de données (pas d'écriture, pas d'imports système)
7. **CRITIQUE** : Le code DOIT toujours terminer par une assignation `df = ...` pour que le résultat soit un DataFrame
8. **POUR COMPTER LES LIGNES** (après un filtre ou sur tout le DataFrame) :
   - ❌ MAUVAIS : `df.filter(...).count()` → retourne un scalaire
   - ❌ MAUVAIS : `df.filter(...).select(pl.count().alias("count"))` → pl.count() ne fonctionne PAS dans select() sans group_by
   - ✅ BON : `df = df.filter(...).select(pl.len().alias("count"))` → compte les lignes après filtre
   - ✅ BON : `df = df.filter(...).agg(pl.count().alias("count"))` → compte les lignes après filtre
   - ✅ BON : `df = df.select(pl.len().alias("count"))` → compte toutes les lignes
9. **POUR LES AUTRES AGRÉGATIONS** (sum, mean, max, min, etc.) :
   - ✅ BON : `df = df.agg(pl.sum("col").alias("total"), pl.mean("col").alias("moyenne"))` → retourne un DataFrame
   - ✅ BON : `df = df.group_by("col").agg(pl.count().alias("count"))` → compte par groupe
10. Exemples de bonnes pratiques :
   - Compter toutes les lignes : `df = df.select(pl.len().alias("count"))`
   - Compter après filtre : `df = df.filter(pl.col("first_name") == "Marie").select(pl.len().alias("count"))`
   - Compter avec agg : `df = df.filter(pl.col("first_name") == "Marie").agg(pl.count().alias("count"))`
   - Agrégations : `df = df.agg([pl.sum("col").alias("total"), pl.mean("col").alias("moyenne")])`
   - Premières lignes : `df = df.head(n)`
   - Filtrage : `df = df.filter(...)`

FORMAT DE RÉPONSE :
Retourne uniquement le code Python, rien d'autre."""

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
        
        # Extraire le code (enlever les markdown si présent)
        code = message.content[0].text.strip()
        
        # Nettoyer le code (enlever ```python et ```)
        code = re.sub(r'```python\n?', '', code)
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
    user_query = request.get("query")
    filename = request.get("filename")
    
    if not filename:
        raise HTTPException(status_code=400, detail="Fichier non spécifié")
    
    if not user_query:
        raise HTTPException(status_code=400, detail="Requête non spécifiée")
    
    # 1. Obtenir le schéma du fichier pour le contexte
    schema_info = get_parquet_schema(filename)
    
    # 2. Traduire avec Claude
    try:
        polars_code = translate_to_polars_with_claude(
            user_query, 
            filename, 
            schema_info
        )
    except HTTPException:
        raise
    except Exception as e:
        return {
            "error": "translation_error",
            "message": f"Erreur lors de la traduction : {str(e)}"
        }
    
    # 3. Valider que c'est du Polars valide
    validation_result = validate_polars_code(polars_code)
    if not validation_result["valid"]:
        return {
            "error": "invalid_code",
            "message": f"Le code généré n'est pas valide : {validation_result['error']}",
            "suggestion": "Pouvez-vous reformuler votre demande ?",
            "generated_code": polars_code
        }
    
    # 4. Vérifier le scope (sécurité)
    if not is_valid_polars_scope(polars_code):
        return {
            "error": "out_of_scope",
            "message": "Votre demande sort du scope de Polars. Veuillez préciser une action de manipulation de données (filtrage, tri, agrégation, jointure, etc.)",
            "generated_code": polars_code
        }
    
    # 5. Exécuter de manière sécurisée
    try:
        result = execute_safe_polars(polars_code, filename)
        return {
            "success": True,
            "data": result["data"],
            "columns": result["columns"],
            "total_rows": result["total_rows"],
            "limited": result.get("limited", False),
            "polars_code": polars_code
        }
    except HTTPException:
        raise
    except Exception as e:
        return {
            "error": "execution_error",
            "message": str(e),
            "polars_code": polars_code
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

