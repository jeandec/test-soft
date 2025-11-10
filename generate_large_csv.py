#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur de CSV volumineux pour tests de performance
48 colonnes x 50 000 lignes
"""

import polars as pl
import random
from datetime import datetime, timedelta
from pathlib import Path

def generate_large_csv(filename: str = "large_dataset.csv", num_rows: int = 50000, num_cols: int = 48):
    """Génère un CSV volumineux avec des données variées"""
    
    print(f"Génération de {filename} avec {num_rows} lignes et {num_cols} colonnes...")
    
    # Données de base
    first_names = ["Jean", "Marie", "Pierre", "Sophie", "Thomas", "Julie", "Nicolas", "Camille", 
                   "Antoine", "Laura", "David", "Emma", "Julien", "Léa", "Maxime", "Chloé"]
    
    last_names = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", 
                  "Durand", "Leroy", "Moreau", "Simon", "Laurent", "Lefebvre", "Michel"]
    
    cities = ["Paris", "Lyon", "Marseille", "Toulouse", "Nice", "Nantes", "Strasbourg", 
              "Montpellier", "Bordeaux", "Lille", "Rennes", "Reims", "Le Havre", "Saint-Étienne"]
    
    sectors = ["Informatique", "Conseil", "Commerce", "Industrie", "Services", "BTP", 
               "Transport", "Restauration", "Santé", "Éducation", "Finance", "Immobilier"]
    
    statuses = ["actif", "inactif", "en_attente", "terminé", "annulé"]
    
    # Générer les données colonne par colonne avec Polars (plus efficace)
    data = {}
    
    # Colonnes 1-10: Identifiants et informations de base
    data["id"] = [str(i) for i in range(1, num_rows + 1)]
    data["siren"] = [f"{random.randint(100000000, 999999999)}" for _ in range(num_rows)]
    data["siret"] = [f"{random.randint(10000000000000, 99999999999999)}" for _ in range(num_rows)]
    data["company_name"] = [f"Entreprise {random.randint(1, 1000)}" for _ in range(num_rows)]
    data["first_name"] = [random.choice(first_names) for _ in range(num_rows)]
    data["last_name"] = [random.choice(last_names) for _ in range(num_rows)]
    data["email"] = [f"user{i}@example.com" for i in range(num_rows)]
    data["phone"] = [f"0{random.randint(1,9)}{random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)}" for _ in range(num_rows)]
    data["city"] = [random.choice(cities) for _ in range(num_rows)]
    data["postal_code"] = [str(random.randint(10000, 99999)) for _ in range(num_rows)]
    
    # Colonnes 11-20: Dates et timestamps
    base_date = datetime(2020, 1, 1)
    data["date_creation"] = [(base_date + timedelta(days=random.randint(0, 1500))).strftime("%Y-%m-%d") for _ in range(num_rows)]
    data["date_modification"] = [(base_date + timedelta(days=random.randint(0, 1500))).strftime("%Y-%m-%d") for _ in range(num_rows)]
    data["date_contact"] = [(base_date + timedelta(days=random.randint(0, 1500))).strftime("%d/%m/%Y") for _ in range(num_rows)]
    data["date_inscription"] = [(base_date + timedelta(days=random.randint(0, 1500))).strftime("%Y-%m-%d") for _ in range(num_rows)]
    data["date_expiration"] = [(base_date + timedelta(days=random.randint(1500, 2000))).strftime("%Y-%m-%d") for _ in range(num_rows)]
    data["timestamp_created"] = [(base_date + timedelta(days=random.randint(0, 1500), hours=random.randint(0, 23))).isoformat() for _ in range(num_rows)]
    data["timestamp_updated"] = [(base_date + timedelta(days=random.randint(0, 1500), hours=random.randint(0, 23))).isoformat() for _ in range(num_rows)]
    data["year"] = [str(random.randint(2020, 2024)) for _ in range(num_rows)]
    data["month"] = [str(random.randint(1, 12)) for _ in range(num_rows)]
    data["day"] = [str(random.randint(1, 28)) for _ in range(num_rows)]
    
    # Colonnes 21-30: Numériques et codes (tous en string pour préserver les incohérences)
    data["code_naf"] = [f"{random.randint(10,99)}{random.randint(10,99)}{random.randint(1,9)}Z" for _ in range(num_rows)]
    data["effectif"] = [str(random.randint(1, 500)) if random.random() > 0.1 else random.choice(["N/A", "-", ""]) for _ in range(num_rows)]
    data["chiffre_affaire"] = [str(random.randint(10000, 5000000)) for _ in range(num_rows)]
    data["score"] = [str(random.randint(0, 100)) if random.random() > 0.15 else random.choice(["", "N/A"]) for _ in range(num_rows)]
    data["age"] = [str(random.randint(18, 80)) for _ in range(num_rows)]
    data["salaire"] = [str(random.randint(25000, 150000)) for _ in range(num_rows)]
    data["montant_commande"] = [str(round(random.uniform(100.0, 10000.0), 2)) for _ in range(num_rows)]
    data["quantite"] = [str(random.randint(1, 1000)) for _ in range(num_rows)]
    data["prix_unitaire"] = [str(round(random.uniform(10.0, 500.0), 2)) for _ in range(num_rows)]
    data["taux_tva"] = [str(random.choice([5.5, 10, 20])) for _ in range(num_rows)]
    
    # Colonnes 31-40: Textes et catégories
    data["secteur"] = [random.choice(sectors) for _ in range(num_rows)]
    data["status"] = [random.choice(statuses) for _ in range(num_rows)]
    data["categorie"] = [f"Categorie_{random.randint(1, 20)}" for _ in range(num_rows)]
    data["type_client"] = [random.choice(["particulier", "entreprise", "association"]) for _ in range(num_rows)]
    data["origine"] = [random.choice(["web", "telephone", "email", "boutique", "partenaire"]) for _ in range(num_rows)]
    data["langue"] = [random.choice(["fr", "en", "es", "de"]) for _ in range(num_rows)]
    data["pays"] = [random.choice(["France", "Belgique", "Suisse", "Canada"]) for _ in range(num_rows)]
    data["region"] = [random.choice(["Île-de-France", "Auvergne-Rhône-Alpes", "Provence-Alpes-Côte d'Azur", "Nouvelle-Aquitaine"]) for _ in range(num_rows)]
    data["adresse"] = [f"{random.randint(1, 200)} rue {random.choice(['de la République', 'Victor Hugo', 'Jean Jaurès', 'Gambetta'])}" for _ in range(num_rows)]
    data["website"] = [f"https://www.example{i}.com" if random.random() > 0.2 else "NO_WEBSITE" for i in range(num_rows)]
    
    # Colonnes 41-48: Données supplémentaires
    data["commentaire"] = [f"Commentaire pour l'entrée {i}" if random.random() > 0.3 else "" for i in range(num_rows)]
    data["notes"] = [f"Note {random.randint(1, 5)}" for _ in range(num_rows)]
    data["reference"] = [f"REF-{random.randint(1000, 9999)}-{random.randint(100, 999)}" for _ in range(num_rows)]
    data["code_promo"] = [f"PROMO{random.randint(10, 99)}" if random.random() > 0.7 else "" for _ in range(num_rows)]
    data["matching_method"] = [random.choice(["tier1", "tier2", "tier3", "manual", ""]) for _ in range(num_rows)]
    data["source"] = [random.choice(["import", "api", "formulaire", "manuel"]) for _ in range(num_rows)]
    data["priorite"] = [random.choice(["basse", "moyenne", "haute", "urgente"]) for _ in range(num_rows)]
    data["tags"] = [f"tag{random.randint(1, 10)},tag{random.randint(11, 20)}" if random.random() > 0.5 else "" for _ in range(num_rows)]
    
    # Créer le DataFrame Polars
    df = pl.DataFrame(data)
    
    # S'assurer qu'on a exactement le bon nombre de colonnes
    if len(df.columns) < num_cols:
        # Ajouter des colonnes supplémentaires si nécessaire
        for i in range(len(df.columns), num_cols):
            df = df.with_columns([
                pl.Series(f"col_{i+1}", [f"value_{j}" for j in range(num_rows)])
            ])
    elif len(df.columns) > num_cols:
        # Prendre seulement les premières colonnes
        df = df.select(df.columns[:num_cols])
    
    # Écrire le CSV
    df.write_csv(filename, separator=",")
    
    file_size = Path(filename).stat().st_size / (1024 * 1024)  # Taille en MB
    print(f"✓ Fichier généré: {filename}")
    print(f"  - Lignes: {len(df):,}")
    print(f"  - Colonnes: {len(df.columns)}")
    print(f"  - Taille: {file_size:.2f} MB")
    
    return filename

if __name__ == "__main__":
    generate_large_csv("large_dataset_50k.csv", num_rows=50000, num_cols=48)

