#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour exécuter les requêtes de test et analyser les résultats
"""

import json
import requests
import time
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict

API_BASE_URL = "http://localhost:8000"

def run_query(query: str, filename: str) -> Dict[str, Any]:
    """Exécute une requête et retourne le résultat"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/query",
            json={"query": query, "filename": filename},
            timeout=30
        )
        return {
            "success": response.status_code == 200,
            "status_code": response.status_code,
            "data": response.json() if response.status_code == 200 else response.text,
            "query": query,
            "filename": filename
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "query": query,
            "filename": filename
        }

def analyze_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyse les résultats des requêtes"""
    stats = {
        "total": len(results),
        "success": 0,
        "errors": 0,
        "error_types": defaultdict(int),
        "queries_with_errors": []
    }
    
    for result in results:
        if result["success"]:
            stats["success"] += 1
            if "error" in result.get("data", {}):
                stats["errors"] += 1
                error_type = result["data"].get("error", "unknown")
                stats["error_types"][error_type] += 1
                stats["queries_with_errors"].append({
                    "query": result["query"],
                    "error": error_type,
                    "message": result["data"].get("message", "")
                })
        else:
            stats["errors"] += 1
            stats["error_types"]["http_error"] += 1
            stats["queries_with_errors"].append({
                "query": result["query"],
                "error": "http_error",
                "message": result.get("error", "Unknown error")
            })
    
    stats["success_rate"] = (stats["success"] / stats["total"]) * 100 if stats["total"] > 0 else 0
    return stats

def main():
    """Exécute toutes les requêtes de test"""
    # Charger les requêtes
    queries_file = Path("test_queries_seed.json")
    if not queries_file.exists():
        print(f"❌ Fichier {queries_file} non trouvé")
        print("   Exécutez d'abord: python generate_test_queries.py")
        return
    
    with open(queries_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    queries = data["queries"]
    print(f"📋 {len(queries)} requêtes à exécuter\n")
    
    # Vérifier que l'API est accessible
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=5)
        if response.status_code != 200:
            print(f"❌ L'API n'est pas accessible sur {API_BASE_URL}")
            return
    except Exception as e:
        print(f"❌ Impossible de se connecter à l'API: {e}")
        print(f"   Assurez-vous que le serveur backend est démarré sur {API_BASE_URL}")
        return
    
    # Exécuter les requêtes
    results = []
    start_time = time.time()
    
    for i, query_data in enumerate(queries, 1):
        query = query_data["query"]
        filename = query_data["filename"]
        
        print(f"[{i}/{len(queries)}] {query[:60]}...", end=" ", flush=True)
        
        result = run_query(query, filename)
        results.append(result)
        
        if result["success"] and "error" not in result.get("data", {}):
            print("✅")
        else:
            error_type = result.get("data", {}).get("error", "unknown") if result["success"] else "http_error"
            print(f"❌ ({error_type})")
        
        # Petit délai pour ne pas surcharger l'API
        time.sleep(0.1)
    
    duration = time.time() - start_time
    
    # Analyser les résultats
    print(f"\n{'='*60}")
    print("📊 ANALYSE DES RÉSULTATS")
    print(f"{'='*60}\n")
    
    stats = analyze_results(results)
    
    print(f"Total de requêtes: {stats['total']}")
    print(f"Succès: {stats['success']} ({stats['success_rate']:.1f}%)")
    print(f"Erreurs: {stats['errors']}")
    print(f"Durée totale: {duration:.1f}s")
    print(f"Temps moyen par requête: {duration/stats['total']:.2f}s\n")
    
    if stats["error_types"]:
        print("Types d'erreurs:")
        for error_type, count in sorted(stats["error_types"].items(), key=lambda x: x[1], reverse=True):
            print(f"  - {error_type}: {count}")
        print()
    
    # Sauvegarder les résultats
    output_file = Path("test_results.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "stats": stats,
            "results": results,
            "duration_seconds": duration
        }, f, ensure_ascii=False, indent=2)
    
    print(f"📄 Résultats sauvegardés dans: {output_file}")
    
    # Afficher quelques exemples d'erreurs
    if stats["queries_with_errors"]:
        print(f"\n🔍 Exemples d'erreurs (premières 10):")
        for error in stats["queries_with_errors"][:10]:
            print(f"  - {error['query'][:50]}...")
            print(f"    → {error['error']}: {error['message'][:80]}")

if __name__ == "__main__":
    main()

