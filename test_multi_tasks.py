#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests pour les requêtes multi-tâches
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.main import parse_query_tasks, Task, validate_task_dependencies, generate_code_for_task

def test_parse_simple_query():
    """Test parsing d'une requête simple"""
    query = "combien de lignes"
    tasks = parse_query_tasks(query)
    
    assert len(tasks) == 1, f"Attendu 1 tâche, obtenu {len(tasks)}"
    assert tasks[0].type == "count", f"Type attendu 'count', obtenu '{tasks[0].type}'"
    print("✅ Test requête simple : OK")

def test_parse_multi_column_query():
    """Test parsing d'une requête multi-colonnes"""
    query = """Colonne A : Importer depuis la colonne AX ou gmaps_businessName
Colonne B : Formater le numéro de téléphone pour qu'il soit appelable directement en forme +33 X XX XX XX XX
Colonne C : Extraire le code postal à 5 chiffres de l'adresse"""
    
    tasks = parse_query_tasks(query)
    
    assert len(tasks) == 3, f"Attendu 3 tâches, obtenu {len(tasks)}"
    assert tasks[0].type == "copy", f"Tâche 1 : type attendu 'copy', obtenu '{tasks[0].type}'"
    assert tasks[1].type == "format", f"Tâche 2 : type attendu 'format', obtenu '{tasks[1].type}'"
    assert tasks[2].type == "extract", f"Tâche 3 : type attendu 'extract', obtenu '{tasks[2].type}'"
    print("✅ Test requête multi-colonnes : OK")

def test_validate_dependencies():
    """Test validation des dépendances"""
    available_columns = ["gmaps_businessName", "gmaps_phoneNumber", "gmaps_address"]
    
    tasks = [
        Task(id=1, type="copy", target="Colonne_A", source="gmaps_businessName"),
        Task(id=2, type="format", target="Colonne_B", source="gmaps_phoneNumber"),
        Task(id=3, type="extract", target="Colonne_C", source="gmaps_address")
    ]
    
    is_valid, error = validate_task_dependencies(tasks, available_columns)
    assert is_valid, f"Dépendances valides mais validation échouée : {error}"
    print("✅ Test validation dépendances valides : OK")
    
    # Test avec colonne inexistante
    tasks_invalid = [
        Task(id=1, type="copy", target="Colonne_A", source="colonne_inexistante")
    ]
    is_valid, error = validate_task_dependencies(tasks_invalid, available_columns)
    assert not is_valid, "Dépendances invalides mais validation réussie"
    print("✅ Test validation dépendances invalides : OK")

def test_generate_code_copy():
    """Test génération de code pour copie"""
    task = Task(id=1, type="copy", target="Colonne_A", source="gmaps_businessName")
    schema_info = {"columns": []}
    
    code = generate_code_for_task(task, schema_info)
    assert code is not None, "Code non généré pour copie"
    assert "with_columns" in code, "Code doit contenir with_columns"
    assert "gmaps_businessName" in code, "Code doit contenir la colonne source"
    assert "Colonne_A" in code, "Code doit contenir la colonne cible"
    print("✅ Test génération code copie : OK")

def test_generate_code_extract():
    """Test génération de code pour extraction"""
    task = Task(
        id=1, 
        type="extract", 
        target="code_postal", 
        source="gmaps_address",
        transformation={"pattern": r"(\d{5})"}
    )
    schema_info = {"columns": []}
    
    code = generate_code_for_task(task, schema_info)
    assert code is not None, "Code non généré pour extraction"
    assert "str.extract" in code, "Code doit contenir str.extract"
    assert r"(\d{5})" in code, "Code doit contenir le pattern regex"
    print("✅ Test génération code extraction : OK")

def test_generate_code_format():
    """Test génération de code pour formatage"""
    task = Task(
        id=1,
        type="format",
        target="tel_formate",
        source="gmaps_phoneNumber",
        transformation={"format_type": "phone_fr"}
    )
    schema_info = {"columns": []}
    
    code = generate_code_for_task(task, schema_info)
    assert code is not None, "Code non généré pour formatage"
    assert "str.replace_all" in code, "Code doit contenir str.replace_all"
    assert "+33" in code, "Code doit contenir +33"
    print("✅ Test génération code formatage : OK")

def test_parse_filter_query():
    """Test parsing d'une requête de filtrage"""
    query = "Sélectionne uniquement les entreprises qui n'ont pas une cellule vide dans la colonne AT matching_method"
    tasks = parse_query_tasks(query)
    
    assert len(tasks) == 1, f"Attendu 1 tâche, obtenu {len(tasks)}"
    assert tasks[0].type == "filter", f"Type attendu 'filter', obtenu '{tasks[0].type}'"
    print("✅ Test requête filtrage : OK")

def test_parse_aggregate_query():
    """Test parsing d'une requête d'agrégation"""
    query = "somme du chiffre d'affaire"
    tasks = parse_query_tasks(query)
    
    assert len(tasks) == 1, f"Attendu 1 tâche, obtenu {len(tasks)}"
    assert tasks[0].type == "aggregate", f"Type attendu 'aggregate', obtenu '{tasks[0].type}'"
    print("✅ Test requête agrégation : OK")

if __name__ == "__main__":
    print("=" * 50)
    print("Tests des requêtes multi-tâches")
    print("=" * 50)
    
    try:
        test_parse_simple_query()
        test_parse_multi_column_query()
        test_validate_dependencies()
        test_generate_code_copy()
        test_generate_code_extract()
        test_generate_code_format()
        test_parse_filter_query()
        test_parse_aggregate_query()
        
        print("=" * 50)
        print("✅ Tous les tests sont passés !")
        print("=" * 50)
    except AssertionError as e:
        print(f"❌ Test échoué : {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur inattendue : {e}")
        sys.exit(1)

