#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Génère un seed de 200 requêtes disparates d'apparence humaine pour tester le moteur
"""

import json
import random
from pathlib import Path

# Colonnes communes dans les datasets
COMMON_COLUMNS = {
    "names": ["first_name", "last_name", "nom", "nom_client", "nom_entreprise", "entreprise"],
    "cities": ["city", "ville", "gmaps_address"],
    "emails": ["email"],
    "phones": ["phone", "telephone", "gmaps_phoneNumber"],
    "ages": ["age"],
    "dates": ["date_creation", "date_modification", "date_contact", "date_inscription", "date_expiration"],
    "amounts": ["chiffre_affaire", "montant_commande", "salaire", "prix_unitaire"],
    "codes": ["code_postal", "postal_code", "code_naf", "code_promo"],
    "sectors": ["secteur"],
    "status": ["status", "stage"],
    "scores": ["score"],
    "companies": ["company_name", "company", "gmaps_businessName"]
}

# Valeurs d'exemple pour les filtres
SAMPLE_VALUES = {
    "names": ["Marie", "Jean", "Pierre", "Sophie", "Paul", "Julie", "Thomas", "Camille"],
    "cities": ["Paris", "Lyon", "Marseille", "Reims", "Toulouse", "Nice", "Bordeaux"],
    "status": ["terminé", "en cours", "actif", "inactif", "pending"],
    "sectors": ["Restauration", "BTP", "Commerce", "Services", "Industrie"]
}

def generate_count_queries():
    """Génère des requêtes de comptage"""
    queries = [
        "combien de lignes",
        "nombre total de lignes",
        "compte toutes les lignes",
        "combien d'enregistrements",
        "nombre d'entrées",
        "combien de lignes au total",
        "total de lignes",
        "compte le nombre de lignes",
        "combien de personnes",
        "nombre de personnes",
        "combien d'entreprises",
        "nombre d'entreprises",
        "combien de clients",
        "nombre de clients",
    ]
    
    # Comptage avec filtres
    for name in SAMPLE_VALUES["names"][:5]:
        queries.extend([
            f"combien de {name}",
            f"nombre de personnes qui s'appellent {name}",
            f"compte les {name}",
            f"combien de lignes avec first_name égal à {name}",
        ])
    
    for city in SAMPLE_VALUES["cities"][:5]:
        queries.extend([
            f"combien de lignes à {city}",
            f"nombre de lignes dans {city}",
            f"compte les lignes où la ville est {city}",
            f"combien de personnes à {city}",
            f"nombre d'entreprises à {city}",
        ])
    
    return queries

def generate_filter_queries():
    """Génère des requêtes de filtrage"""
    queries = []
    
    # Filtres simples
    queries.extend([
        "affiche les lignes où age est supérieur à 30",
        "filtre les personnes de plus de 25 ans",
        "montre les lignes avec age inférieur à 50",
        "filtre les lignes où age est entre 30 et 50",
        "affiche les personnes âgées de plus de 40 ans",
        "filtre les lignes avec age supérieur à 35",
    ])
    
    # Filtres par ville
    for city in SAMPLE_VALUES["cities"][:6]:
        queries.extend([
            f"filtre les lignes où la ville est {city}",
            f"affiche les personnes à {city}",
            f"montre les entreprises de {city}",
            f"filtre {city}",
            f"lignes avec city égal à {city}",
        ])
    
    # Filtres par nom
    for name in SAMPLE_VALUES["names"][:4]:
        queries.extend([
            f"filtre les lignes où first_name est {name}",
            f"affiche les {name}",
            f"montre les personnes qui s'appellent {name}",
        ])
    
    # Filtres par statut
    for status in SAMPLE_VALUES["status"][:3]:
        queries.extend([
            f"filtre les lignes avec status égal à {status}",
            f"affiche les lignes où le statut est {status}",
        ])
    
    # Filtres par montant
    queries.extend([
        "filtre les lignes où chiffre d'affaire est supérieur à 100000",
        "affiche les entreprises avec CA supérieur à 50000",
        "montre les lignes où montant_commande est supérieur à 1000",
        "filtre les commandes de plus de 500 euros",
    ])
    
    # Filtres combinés
    queries.extend([
        "filtre les personnes de plus de 30 ans à Paris",
        "affiche les lignes où age est supérieur à 25 et ville est Lyon",
        "montre les entreprises actives à Marseille",
        "filtre les clients avec status terminé et age supérieur à 40",
    ])
    
    return queries

def generate_sort_queries():
    """Génère des requêtes de tri"""
    queries = []
    
    # Tri simple
    queries.extend([
        "trie par age",
        "trie par date de création",
        "trie par chiffre d'affaire",
        "trie par nom",
        "trie par ville",
        "trie par date",
        "trie par montant",
        "trie par score",
    ])
    
    # Tri décroissant
    queries.extend([
        "trie par age décroissant",
        "trie par chiffre d'affaire décroissant",
        "trie par date de création décroissante",
        "trie par montant décroissant",
        "trie par score décroissant",
        "les plus anciens en premier",
        "les plus récents en premier",
    ])
    
    # Tri avec filtres
    queries.extend([
        "filtre Paris et trie par age",
        "filtre les personnes de plus de 30 ans et trie par salaire",
        "affiche les lignes à Lyon triées par date",
    ])
    
    return queries

def generate_head_tail_queries():
    """Génère des requêtes pour afficher les premières/dernières lignes"""
    queries = []
    
    for n in [5, 10, 20, 50, 100]:
        queries.extend([
            f"affiche les {n} premières lignes",
            f"montre les {n} premiers résultats",
            f"les {n} premières entrées",
            f"premières {n} lignes",
        ])
    
    queries.extend([
        "affiche les 10 dernières lignes",
        "montre les 5 derniers résultats",
        "dernières 20 lignes",
    ])
    
    # Head avec filtres
    queries.extend([
        "filtre Paris et affiche les 10 premières lignes",
        "affiche les 5 premières lignes où age est supérieur à 30",
    ])
    
    return queries

def generate_aggregation_queries():
    """Génère des requêtes d'agrégation"""
    queries = []
    
    # Moyennes
    queries.extend([
        "moyenne du chiffre d'affaire",
        "moyenne de l'age",
        "moyenne du salaire",
        "moyenne du montant de commande",
        "age moyen",
        "salaire moyen",
        "CA moyen",
    ])
    
    # Sommes
    queries.extend([
        "somme du chiffre d'affaire",
        "total du chiffre d'affaire",
        "somme des montants",
        "total des commandes",
    ])
    
    # Min/Max
    queries.extend([
        "age minimum",
        "age maximum",
        "plus jeune",
        "plus âgé",
        "chiffre d'affaire minimum",
        "chiffre d'affaire maximum",
        "CA le plus élevé",
    ])
    
    # Group by
    queries.extend([
        "groupe par ville et compte",
        "compte par ville",
        "nombre de lignes par ville",
        "groupe par secteur et compte",
        "compte par secteur",
        "groupe par statut et compte",
        "compte par statut",
        "groupe par ville et calcule la moyenne du CA",
        "moyenne du CA par ville",
        "somme du CA par secteur",
        "groupe par secteur et somme le chiffre d'affaire",
    ])
    
    return queries

def generate_select_queries():
    """Génère des requêtes de sélection de colonnes"""
    queries = []
    
    queries.extend([
        "affiche uniquement les colonnes nom et email",
        "montre seulement first_name et last_name",
        "sélectionne les colonnes ville et code postal",
        "affiche nom, email et téléphone",
        "montre les colonnes entreprise et secteur",
        "sélectionne age, ville et salaire",
    ])
    
    return queries

def generate_combined_queries():
    """Génère des requêtes combinées"""
    queries = []
    
    queries.extend([
        "filtre les personnes de plus de 30 ans, trie par age et affiche les 10 premières",
        "compte les lignes à Paris avec status actif",
        "filtre Lyon, groupe par secteur et compte",
        "affiche les 20 premières lignes triées par date décroissante",
        "filtre les entreprises avec CA supérieur à 50000 et trie par CA décroissant",
        "moyenne du salaire pour les personnes de plus de 40 ans",
        "compte par ville et trie par nombre décroissant",
        "filtre Paris, groupe par secteur et calcule la moyenne du CA",
    ])
    
    return queries

def generate_natural_queries():
    """Génère des requêtes en langage naturel plus libre"""
    queries = []
    
    queries.extend([
        "qui sont les personnes les plus âgées ?",
        "quelles sont les entreprises à Paris ?",
        "montre-moi les clients actifs",
        "donne-moi les 10 meilleurs scores",
        "quels sont les secteurs les plus représentés ?",
        "combien de personnes habitent à Lyon ?",
        "quelles entreprises ont le plus gros CA ?",
        "montre les dernières inscriptions",
        "qui a le salaire le plus élevé ?",
        "quelles sont les villes les plus représentées ?",
        "donne les personnes entre 30 et 50 ans",
        "montre les commandes récentes",
        "quels sont les statuts disponibles ?",
        "combien de clients par secteur ?",
        "montre les entreprises du BTP",
    ])
    
    return queries

def generate_edge_case_queries():
    """Génère des requêtes edge cases"""
    queries = []
    
    queries.extend([
        "lignes vides",
        "valeurs nulles",
        "doublons",
        "lignes avec email manquant",
        "filtre les lignes sans téléphone",
        "affiche les lignes où code postal est vide",
        "montre les lignes avec date invalide",
    ])
    
    return queries

def generate_all_queries():
    """Génère toutes les requêtes"""
    all_queries = []
    
    all_queries.extend(generate_count_queries())
    all_queries.extend(generate_filter_queries())
    all_queries.extend(generate_sort_queries())
    all_queries.extend(generate_head_tail_queries())
    all_queries.extend(generate_aggregation_queries())
    all_queries.extend(generate_select_queries())
    all_queries.extend(generate_combined_queries())
    all_queries.extend(generate_natural_queries())
    all_queries.extend(generate_edge_case_queries())
    
    # Mélanger pour plus de réalisme
    random.shuffle(all_queries)
    
    # Limiter à 200
    return all_queries[:200]

def main():
    """Génère le fichier de requêtes de test"""
    queries = generate_all_queries()
    
    # Créer la structure de données
    test_queries = {
        "total": len(queries),
        "description": "Seed de 200 requêtes disparates d'apparence humaine pour tester le moteur",
        "queries": [
            {
                "id": i + 1,
                "query": query,
                "filename": "large_dataset_50k.parquet"  # Fichier par défaut
            }
            for i, query in enumerate(queries)
        ]
    }
    
    # Sauvegarder en JSON
    output_file = Path("test_queries_seed.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(test_queries, f, ensure_ascii=False, indent=2)
    
    # Sauvegarder aussi en format simple (une requête par ligne)
    output_file_txt = Path("test_queries_seed.txt")
    with open(output_file_txt, "w", encoding="utf-8") as f:
        for query in queries:
            f.write(f"{query}\n")
    
    print(f"✅ Généré {len(queries)} requêtes de test")
    print(f"📄 JSON: {output_file}")
    print(f"📄 TXT: {output_file_txt}")
    print(f"\nExemples de requêtes générées:")
    for i, query in enumerate(queries[:10], 1):
        print(f"  {i}. {query}")

if __name__ == "__main__":
    main()

