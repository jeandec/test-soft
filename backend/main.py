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
from typing import List, Dict, Any, Optional, Tuple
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
from dataclasses import dataclass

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


@dataclass
class Task:
    """Structure pour représenter une tâche de transformation"""
    id: int
    type: str  # "filter", "select", "extract", "format", "map", "copy", "aggregate", "count"
    target: Optional[str] = None  # Colonne cible ou opération
    source: Optional[str] = None  # Colonne source
    operation: Optional[str] = None  # Détails de l'opération
    dependencies: List[str] = None  # Colonnes nécessaires
    transformation: Dict[str, Any] = None  # Paramètres spécifiques (regex, format, mapping)
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.transformation is None:
            self.transformation = {}


def parse_query_tasks(user_query: str) -> List[Task]:
    """
    Parse une requête utilisateur pour identifier les tâches à exécuter.
    Retourne toujours une liste de tâches, même si une seule.
    """
    tasks = []
    query_lower = user_query.lower()
    
    # Détecter les patterns de tâches multiples (colonnes)
    column_pattern = r"colonne\s+([A-Z])\s*[:]"
    column_matches = list(re.finditer(column_pattern, user_query, re.IGNORECASE))
    
    if column_matches:
        # Requête multi-colonnes : découper par colonne
        for i, match in enumerate(column_matches):
            col_letter = match.group(1)
            start_pos = match.end()
            end_pos = column_matches[i + 1].start() if i + 1 < len(column_matches) else len(user_query)
            col_instruction = user_query[start_pos:end_pos].strip()
            
            task = _parse_column_task(col_letter, col_instruction, i + 1)
            if task:
                tasks.append(task)
    else:
        # Requête simple : analyser le type d'opération
        task = _parse_simple_task(user_query, 1)
        if task:
            tasks.append(task)
    
    # Si aucune tâche détectée, créer une tâche générique
    if not tasks:
        tasks.append(Task(id=1, type="unknown", operation=user_query))
    
    return tasks


def _parse_column_task(col_letter: str, instruction: str, task_id: int) -> Optional[Task]:
    """Parse une instruction pour une colonne spécifique"""
    instruction_lower = instruction.lower()
    
    # Détecter le type d'opération
    if "importer" in instruction_lower or "copier" in instruction_lower:
        # Extraire la colonne source
        source_match = re.search(r"(?:depuis|de|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE)
        source_col = source_match.group(1) if source_match else None
        return Task(
            id=task_id,
            type="copy",
            target=f"Colonne_{col_letter}",
            source=source_col,
            operation=instruction
        )
    
    elif "extraire" in instruction_lower:
        # Extraction (regex)
        source_match = re.search(r"(?:de|depuis|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE)
        source_col = source_match.group(1) if source_match else None
        # Détecter le pattern d'extraction
        extract_pattern = None
        if "code postal" in instruction_lower or "5 chiffres" in instruction_lower:
            extract_pattern = r"(\d{5})"
        elif "ville" in instruction_lower:
            extract_pattern = r"(\d{5})\s+(.+?)(?:\s|$)"
        
        return Task(
            id=task_id,
            type="extract",
            target=f"Colonne_{col_letter}",
            source=source_col,
            operation=instruction,
            transformation={"pattern": extract_pattern}
        )
    
    elif "formater" in instruction_lower or "format" in instruction_lower:
        # Formatage
        source_match = re.search(r"(?:la|le|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE)
        source_col = source_match.group(1) if source_match else None
        # Détecter le format
        format_type = None
        if "+33" in instruction or "téléphone" in instruction_lower or "phone" in instruction_lower:
            format_type = "phone_fr"
        
        return Task(
            id=task_id,
            type="format",
            target=f"Colonne_{col_letter}",
            source=source_col,
            operation=instruction,
            transformation={"format_type": format_type}
        )
    
    elif "affecter" in instruction_lower or "en fonction" in instruction_lower:
        # Mapping conditionnel
        source_match = re.search(r"(?:du|de|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE)
        source_col = source_match.group(1) if source_match else None
        return Task(
            id=task_id,
            type="map",
            target=f"Colonne_{col_letter}",
            source=source_col,
            operation=instruction,
            transformation={"mapping": "table"}  # Sera enrichi plus tard
        )
    
    return None


def _parse_simple_task(query: str, task_id: int) -> Optional[Task]:
    """Parse une requête simple en une tâche"""
    query_lower = query.lower()
    
    # Compter
    if "combien" in query_lower or "nombre" in query_lower or "count" in query_lower:
        # Extraire le filtre si présent
        filter_col = None
        filter_val = None
        if "de" in query_lower:
            parts = query_lower.split("de", 1)
            if len(parts) > 1:
                filter_val = parts[1].strip()
        
        return Task(
            id=task_id,
            type="count",
            operation=query,
            transformation={"filter": filter_val}
        )
    
    # Filtrer
    elif "filtre" in query_lower or "filter" in query_lower or "sélectionne" in query_lower or "sélectionner" in query_lower:
        return Task(
            id=task_id,
            type="filter",
            operation=query
        )
    
    # Agrégation
    elif any(word in query_lower for word in ["somme", "moyenne", "min", "max", "sum", "mean"]):
        return Task(
            id=task_id,
            type="aggregate",
            operation=query
        )
    
    # Grouper
    elif "groupe" in query_lower or "group" in query_lower:
        return Task(
            id=task_id,
            type="group_by",
            operation=query
        )
    
    # Sélectionner
    elif "affiche" in query_lower or "montre" in query_lower or "select" in query_lower:
        return Task(
            id=task_id,
            type="select",
            operation=query
        )
    
    return None


def validate_task_dependencies(tasks: List[Task], available_columns: List[str]) -> Tuple[bool, Optional[str]]:
    """
    Valide que toutes les dépendances des tâches sont satisfaites.
    Retourne (is_valid, error_message)
    """
    created_columns = set(available_columns)
    
    for task in tasks:
        # Vérifier les colonnes sources
        if task.source:
            # Normaliser le nom de colonne (peut être "AX", "gmaps_businessName", etc.)
            source_cols = _extract_column_names(task.source)
            for col in source_cols:
                if col not in created_columns and col not in available_columns:
                    return False, f"Colonne source '{col}' n'existe pas pour la tâche {task.id}"
        
        # Ajouter la colonne cible aux colonnes créées
        if task.target:
            created_columns.add(task.target)
    
    return True, None


def _extract_column_names(text: str) -> List[str]:
    """Extrait les noms de colonnes d'un texte"""
    # Patterns : "AX", "gmaps_businessName", "colonne AX", etc.
    patterns = [
        r"\b([A-Z]{1,2})\b",  # Lettres majuscules (AX, BF)
        r"\b([a-z_]+)\b",  # Noms de colonnes (gmaps_businessName)
    ]
    columns = set()
    for pattern in patterns:
        matches = re.findall(pattern, text)
        columns.update(matches)
    return list(columns)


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


def generate_code_for_task(task: Task, schema_info: Dict[str, Any]) -> str:
    """
    Génère le code Polars pour une tâche spécifique.
    Pour les tâches complexes, utilise Claude. Pour les simples, génère directement.
    """
    if task.type == "copy":
        # Copie simple
        return f'df = df.with_columns(pl.col("{task.source}").alias("{task.target}"))'
    
    elif task.type == "extract":
        # Extraction regex
        pattern = task.transformation.get("pattern", r"(.+)")
        return f'df = df.with_columns(pl.col("{task.source}").str.extract(r"{pattern}").alias("{task.target}"))'
    
    elif task.type == "format":
        # Formatage
        format_type = task.transformation.get("format_type")
        if format_type == "phone_fr":
            return f'df = df.with_columns(pl.col("{task.source}").str.replace_all(r"^0", "+33 ").str.replace_all(r"(\\d{{2}})", r"\\1 ").alias("{task.target}"))'
        return f'df = df.with_columns(pl.col("{task.source}").alias("{task.target}"))'
    
    elif task.type == "map":
        # Mapping - nécessite Claude pour les cas complexes
        return None  # Sera géré par Claude
    
    elif task.type == "filter":
        # Filtrage - nécessite Claude pour parser la condition
        return None  # Sera géré par Claude
    
    elif task.type == "count":
        # Comptage
        if task.transformation.get("filter"):
            # Nécessite Claude pour le filtre
            return None
        return 'df = df.select(pl.len().alias("count"))'
    
    # Pour les autres types, utiliser Claude
    return None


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
    
    system_prompt = """Tu es un expert en Polars. Traduis des demandes en langage naturel en code Polars EXÉCUTABLE.

=== RÈGLE ABSOLUE ===
Le code DOIT terminer par : df = <opération>
Le résultat DOIT être un DataFrame Polars, JAMAIS un scalaire.

=== CONTEXTE ===
- DataFrame 'df' déjà chargé depuis le fichier Parquet
- Polars déjà importé (pas besoin d'importer)
- Pas d'écriture de fichiers ni d'imports système

=== CAS À REFUSER ===
Si la requête ne concerne PAS la manipulation de données, référence des colonnes inexistantes, ou demande des opérations impossibles → répondre UNIQUEMENT "REFUS: [raison]"

=== RÈGLES CRITIQUES ===

1. COMPTER : Utiliser pl.len() dans select(), JAMAIS .count() qui retourne un scalaire
   ✅ df = df.filter(...).select(pl.len().alias("count"))
   ❌ df.filter(...).count() → scalaire

2. COLONNES NUMÉRIQUES : Toujours convertir avec .cast() avant opérations numériques
   - pl.col("age").cast(pl.Int64) pour entiers
   - pl.col("chiffre_affaire").cast(pl.Float64) pour décimaux

3. AGRÉGATIONS SIMPLES (sans group_by) : Utiliser df.select() avec .sum()/.mean() sur l'Expr
   ✅ df = df.select(pl.col("colonne").cast(pl.Float64).sum().alias("total"))
   ❌ df.agg(...) → n'existe pas
   ❌ pl.sum(pl.col(...)) → syntaxe incorrecte

4. AGRÉGATIONS AVEC group_by : Utiliser .agg() avec pl.col().cast().sum()
   ✅ df = df.group_by("categorie").agg(pl.col("montant").cast(pl.Float64).sum().alias("total"))

5. OPÉRATIONS STANDARD :
   - Filtrer : df.filter(pl.col("col") == "val")
   - Trier : df.sort("col", descending=True)
   - Sélectionner : df.select(["col1", "col2"])
   - Limiter : df.head(10), df.tail(10)
   - Doublons : df.unique() ou df.distinct()

=== EXEMPLES ===
"combien de lignes" → df = df.select(pl.len().alias("count"))
"combien de Marie" → df = df.filter(pl.col("first_name") == "Marie").select(pl.len().alias("count"))
"filtre age > 30" → df = df.filter(pl.col("age").cast(pl.Int64) > 30)
"somme du CA" → df = df.select(pl.col("chiffre_affaire").cast(pl.Float64).sum().alias("total"))
"groupe par ville et compte" → df = df.group_by("city").agg(pl.count().alias("count"))
"groupe par secteur et somme CA" → df = df.group_by("secteur").agg(pl.col("chiffre_affaire").cast(pl.Float64).sum().alias("total"))
"doublons" → df = df.unique()
"10 premières lignes" → df = df.head(10)

=== TRANSFORMATIONS COMPLEXES ===
Extraction regex : df = df.with_columns(pl.col("adresse").str.extract(r"(\d{5})").alias("code_postal"))
Formatage téléphone : df = df.with_columns(pl.col("tel").str.replace_all(r"^0", "+33 ").alias("tel_formate"))
Mapping conditionnel : df = df.with_columns(pl.when(pl.col("cp") == "75001").then("Paris").otherwise("Autre").alias("ville"))
Copie colonne : df = df.with_columns(pl.col("source").alias("target"))

=== CHECKLIST ===
1. Hors scope ? → "REFUS: [raison]"
2. Colonnes existent ? → Vérifier la liste
3. Code termine par "df = ..." ? → OUI
4. Colonnes numériques converties avec .cast() ? → Vérifier
5. Code exécutable tel quel ? → Vérifier

=== FORMAT ===
- Hors scope : "REFUS: [raison]"
- Sinon : Code Python uniquement, sans markdown ni commentaires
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


def execute_tasks_sequentially(tasks: List[Task], filename: str, schema_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Exécute une liste de tâches séquentiellement en chaînant les résultats.
    """
    # Charger le DataFrame initial
    parquet_path = PARQUET_DIR / filename
    if not parquet_path.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    df = pl.read_parquet(parquet_path)
    task_results = []
    
    for task in tasks:
        task_start = time()
        
        # Générer le code pour cette tâche
        code = generate_code_for_task(task, schema_info)
        
        # Si génération directe impossible, utiliser Claude
        if code is None:
            # Utiliser Claude pour cette tâche spécifique
            try:
                code = translate_to_polars_with_claude(
                    user_query=task.operation or f"Tâche {task.type}",
                    filename=filename,
                    schema_info=schema_info
                )
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Erreur lors de la génération du code pour la tâche {task.id} ({task.type}): {str(e)}"
                )
        
        # Exécuter le code sur le DataFrame actuel
        try:
            # Créer un contexte d'exécution avec le DataFrame actuel
            local_vars = {"df": df, "pl": pl}
            exec(code, {"pl": pl}, local_vars)
            df = local_vars["df"]
            
            task_results.append({
                "task_id": task.id,
                "type": task.type,
                "code": code,
                "success": True,
                "duration_ms": round((time() - task_start) * 1000, 2),
                "result_rows": len(df)
            })
        except Exception as e:
            task_results.append({
                "task_id": task.id,
                "type": task.type,
                "code": code,
                "success": False,
                "error": str(e),
                "duration_ms": round((time() - task_start) * 1000, 2)
            })
            raise HTTPException(
                status_code=500,
                detail=f"Erreur lors de l'exécution de la tâche {task.id} ({task.type}): {str(e)}"
            )
    
    # Convertir le DataFrame final en format de réponse
    max_rows = 1000
    total_rows = len(df)
    limited = total_rows > max_rows
    if limited:
        df = df.head(max_rows)
    
    return {
        "data": df.to_dicts(),
        "columns": df.columns,
        "total_rows": total_rows,
        "limited": limited,
        "tasks_executed": task_results
    }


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
    
    # 1.5. Parser la requête en tâches
    tasks = parse_query_tasks(user_query)
    log_entry["tasks"] = {
        "count": len(tasks),
        "types": [task.type for task in tasks]
    }
    
    # Si plusieurs tâches, utiliser le traitement séquentiel
    if len(tasks) > 1:
        # Valider les dépendances
        available_columns = [col["name"] for col in schema_info["columns"]]
        is_valid, error_msg = validate_task_dependencies(tasks, available_columns)
        
        if not is_valid:
            log_entry.update({
                "status": "error",
                "error_type": "dependency_error",
                "error_message": error_msg,
                "duration_ms": round((time() - start_time) * 1000, 2)
            })
            queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
            return {
                "error": "dependency_error",
                "message": error_msg,
                "suggestion": "Vérifiez que toutes les colonnes sources existent dans le dataset."
            }
        
        # Exécuter les tâches séquentiellement
        try:
            result = execute_tasks_sequentially(tasks, filename, schema_info)
            log_entry.update({
                "status": "success",
                "result_rows": result["total_rows"],
                "result_columns": result["columns"],
                "tasks_executed": result.get("tasks_executed", []),
                "duration_ms": round((time() - start_time) * 1000, 2)
            })
            queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
            return {
                "success": True,
                "data": result["data"],
                "columns": result["columns"],
                "total_rows": result["total_rows"],
                "limited": result["limited"],
                "tasks_executed": result.get("tasks_executed", [])
            }
        except HTTPException:
            raise
        except Exception as e:
            log_entry.update({
                "status": "error",
                "error_type": "execution_error",
                "error_message": str(e),
                "duration_ms": round((time() - start_time) * 1000, 2)
            })
            queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
            raise HTTPException(status_code=500, detail=f"Erreur lors de l'exécution : {str(e)}")
    
    # Si une seule tâche, traitement normal (comme avant)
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

