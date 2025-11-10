#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur de datasets CSV réalistes pour tests de nettoyage
"""

import csv
import random
from datetime import datetime, timedelta

# Données de base pour génération
company_names = [
    "Techno Solutions", "Innovation Plus", "Services Pro", "Expert Conseil", 
    "Digital Agency", "Tech Corp", "Business Solutions", "Pro Services",
    "Expertise & Co", "Solutions Pro", "Tech Innovation", "Services Expert",
    "Conseil Pro", "Digital Solutions", "Expert Tech", "Business Pro",
    "Innovation Tech", "Services Digital", "Pro Expertise", "Tech Services"
]

first_names = ["Jean", "Marie", "Pierre", "Sophie", "Thomas", "Julie", "Nicolas", "Camille", 
               "Antoine", "Laura", "David", "Emma", "Julien", "Léa", "Maxime", "Chloé"]

last_names = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", 
              "Durand", "Leroy", "Moreau", "Simon", "Laurent", "Lefebvre", "Michel"]

cities = ["Paris", "Lyon", "Marseille", "Toulouse", "Nice", "Nantes", "Strasbourg", 
          "Montpellier", "Bordeaux", "Lille", "Rennes", "Reims", "Le Havre", "Saint-Étienne"]

secteurs = ["Informatique", "Conseil", "Commerce", "Industrie", "Services", "BTP", 
            "Transport", "Restauration", "Santé", "Éducation"]

formations = ["Formation Excel", "Formation Python", "Formation Management", 
              "Formation Marketing", "Formation Comptabilité", "Formation RH"]

status_list = ["actif", "Actif", "ACTIF", "inactif", "Inactif", "terminé", "Terminé", "TERMINÉ"]

# Fonction pour générer un email
def generate_email(first_name=None, last_name=None, company=None):
    if random.random() < 0.1:  # 10% d'emails invalides
        return random.choice([
            "invalid.email",
            "test@",
            "@domain.com",
            "no-at-sign.com",
            "spaces in@email.com"
        ])
    
    if first_name and last_name:
        base = f"{first_name.lower()}.{last_name.lower()}"
    elif company:
        base = company.lower().replace(" ", "").replace("&", "")
    else:
        base = f"user{random.randint(100, 999)}"
    
    domains = ["gmail.com", "outlook.com", "company.fr", "entreprise.com", "pro.fr"]
    return f"{base}@{random.choice(domains)}"

# Fonction pour générer un téléphone
def generate_phone():
    formats = [
        lambda: f"0{random.randint(1,9)}{random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)}",
        lambda: f"+33 {random.randint(1,9)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)}",
        lambda: f"0{random.randint(1,9)}.{random.randint(10,99)}.{random.randint(10,99)}.{random.randint(10,99)}.{random.randint(10,99)}",
        lambda: f"+33{random.randint(1,9)}{random.randint(10,99)}{random.randint(10,99)}{random.randint(10,99)}{random.randint(10,99)}",
        lambda: f"+1-{random.randint(200,999)}-{random.randint(200,999)}-{random.randint(1000,9999)}",  # US
        lambda: f"+44 {random.randint(20,99)} {random.randint(1000,9999)} {random.randint(1000,9999)}",  # UK
    ]
    return random.choice(formats)()

# Fonction pour générer un code NAF
def generate_naf():
    if random.random() < 0.15:  # 15% de codes incorrects
        return random.choice([
            "6201Z",  # Correct mais parfois
            "ABC123",
            "12345",
            "62.01Z",
            "",
            "6201",
        ])
    return f"{random.randint(10,99)}{random.randint(10,99)}{random.randint(1,9)}Z"

# Fonction pour générer un SIREN
def generate_siren():
    if random.random() < 0.1:
        return random.choice(["", "12345678", "1234567890", "ABC123456"])
    return f"{random.randint(100000000, 999999999)}"

# Fonction pour générer un SIRET
def generate_siret():
    if random.random() < 0.1:
        return random.choice(["", "12345678901234", "ABC12345678901"])
    return f"{random.randint(10000000000000, 99999999999999)}"

# Fonction pour générer une date
def generate_date(format_type="mixed"):
    base_date = datetime(2020, 1, 1)
    days = random.randint(0, 1500)
    date = base_date + timedelta(days=days)
    
    if format_type == "mixed":
        formats = [
            date.strftime("%d/%m/%Y"),
            date.strftime("%Y-%m-%d"),
            date.strftime("%d-%m-%Y"),
            date.strftime("%B %d, %Y"),
            date.strftime("%d/%m/%y"),
        ]
        return random.choice(formats)
    elif format_type == "ddmmyyyy":
        return date.strftime("%d/%m/%Y")
    elif format_type == "yyyymmdd":
        return date.strftime("%Y-%m-%d")
    return date.strftime("%d/%m/%Y")

# 1. import_selection.csv
def generate_import_selection():
    rows = []
    emails_used = set()
    
    for i in range(random.randint(80, 150)):
        company = random.choice(company_names)
        email = generate_email(company=company)
        
        # Créer des doublons d'emails (10% de chance)
        if random.random() < 0.1 and len(emails_used) > 0:
            email = random.choice(list(emails_used))
        emails_used.add(email)
        
        phone = generate_phone()
        naf = generate_naf()
        city = random.choice(cities)
        postal = random.randint(10000, 99999) if random.random() > 0.05 else random.choice(["", "1234", "ABCDE"])
        siren = generate_siren()
        siret = generate_siret()
        
        address = f"{random.randint(1, 200)} rue {random.choice(['de la République', 'Victor Hugo', 'Jean Jaurès', 'Gambetta', 'de Paris'])}"
        
        rows.append([company, email, phone, naf, address, city, postal, siren, siret])
    
    return rows

# 2. hubspot_export.csv
def generate_hubspot_export():
    rows = []
    emails_used = set()
    
    for i in range(random.randint(70, 180)):
        first_name = random.choice(first_names) if random.random() > 0.15 else ""
        last_name = random.choice(last_names) if random.random() > 0.15 else ""
        
        email = generate_email(first_name, last_name)
        if random.random() < 0.1 and len(emails_used) > 0:
            email = random.choice(list(emails_used))
        emails_used.add(email)
        
        phone = generate_phone() if random.random() > 0.1 else ""
        company = random.choice(company_names) if random.random() > 0.1 else ""
        stage = random.choice(["lead", "contact", "customer", "opportunity", "", "Lead", "LEAD"])
        
        rows.append([email, first_name, last_name, phone, company, stage])
    
    return rows

# 3. prospects_formations.csv
def generate_prospects_formations():
    rows = []
    
    for i in range(random.randint(60, 170)):
        entreprise = random.choice(company_names)
        # Mélange de casse
        if random.random() < 0.3:
            entreprise = entreprise.upper()
        elif random.random() < 0.3:
            entreprise = entreprise.lower()
        
        email = generate_email(company=entreprise)
        secteur = random.choice(secteurs)
        # Accents parfois manquants
        if random.random() < 0.2:
            secteur = secteur.replace("é", "e").replace("è", "e")
        
        postal = random.randint(10000, 99999) if random.random() > 0.05 else ""
        ville = random.choice(cities)
        if random.random() < 0.2:
            ville = ville.upper()
        
        date_contact = generate_date("mixed")
        
        rows.append([entreprise, email, secteur, postal, ville, date_contact])
    
    return rows

# 4. annuaires_gmaps.csv
def generate_annuaires_gmaps():
    rows = []
    
    for i in range(random.randint(50, 160)):
        business_name = random.choice(company_names)
        phone = generate_phone()
        
        # Adresses parfois tronquées
        if random.random() < 0.15:
            address = f"{random.randint(1, 200)} rue"
        else:
            address = f"{random.randint(1, 200)} rue {random.choice(['de la République', 'Victor Hugo', 'Jean Jaurès'])} {random.choice(cities)}"
        
        website = random.choice([
            f"https://www.{business_name.lower().replace(' ', '')}.fr",
            f"http://{business_name.lower().replace(' ', '')}.com",
            "NO_WEBSITE",
            "",
            "www.example.com"
        ])
        
        rows.append([business_name, phone, address, website])
    
    return rows

# 5. matching_import.csv
def generate_matching_import():
    rows = []
    
    for i in range(random.randint(55, 165)):
        siren = generate_siren()
        matching_method = random.choice(["tier1", "tier2", "tier3", "null", "", "TIER1", "Tier1"])
        score = random.randint(0, 100) if random.random() > 0.2 else random.choice(["", "N/A", "-"])
        
        rows.append([siren, matching_method, score])
    
    return rows

# 6. formation_clients.csv
def generate_formation_clients():
    rows = []
    emails_used = set()
    
    for i in range(random.randint(65, 175)):
        nom = f"{random.choice(first_names)} {random.choice(last_names)}"
        # Erreurs de casse
        if random.random() < 0.25:
            nom = nom.upper()
        elif random.random() < 0.25:
            nom = nom.lower()
        
        email = generate_email()
        if random.random() < 0.1 and len(emails_used) > 0:
            email = random.choice(list(emails_used))
        emails_used.add(email)
        
        formation = random.choice(formations)
        date_inscription = generate_date("mixed")
        status = random.choice(status_list)
        
        rows.append([nom, email, formation, date_inscription, status])
    
    return rows

# 7. export_comptes.csv
def generate_export_comptes():
    rows = []
    
    for i in range(random.randint(60, 170)):
        id_compte = random.randint(1000, 9999)
        nom = random.choice(company_names)
        postal = random.randint(10000, 99999) if random.random() > 0.05 else random.choice(["N/A", "-", ""])
        naf = generate_naf()
        
        # Effectif avec valeurs spéciales
        if random.random() < 0.15:
            effectif = random.choice(["N/A", "-", "", "0-9", "10-49"])
        else:
            effectif = random.randint(1, 500)
        
        # CA avec formats variés
        ca = random.randint(10000, 5000000)
        if random.random() < 0.3:
            ca_str = f"{ca:,}".replace(",", " ")
        elif random.random() < 0.2:
            ca_str = f"{ca:,}"
        elif random.random() < 0.1:
            ca_str = random.choice(["N/A", "-", ""])
        else:
            ca_str = str(ca)
        
        rows.append([id_compte, nom, postal, naf, effectif, ca_str])
    
    return rows

# 8. emails_raw.csv
def generate_emails_raw():
    rows = []
    emails_list = []
    
    for i in range(random.randint(80, 200)):
        email = generate_email()
        # Doublons (15% de chance)
        if random.random() < 0.15 and len(emails_list) > 0:
            email = random.choice(emails_list)
        emails_list.append(email)
        
        # Majuscules et espaces
        if random.random() < 0.2:
            email = email.upper()
        if random.random() < 0.1:
            email = f" {email} "
        
        rows.append([email])
    
    return rows

# 9. prospects_btp.csv
def generate_prospects_btp():
    rows = []
    
    btp_companies = [
        "BTP Construction", "Travaux Publics SA", "Maçonnerie Expert", 
        "Charpente Pro", "Électricité Services", "Plomberie & Co",
        "Isolation Plus", "Peinture Pro", "Carrelage Expert", "Menuiserie SA"
    ]
    
    for i in range(random.randint(55, 165)):
        nom = random.choice(btp_companies)
        naf = generate_naf()
        # Numéros sans indicatif parfois
        if random.random() < 0.2:
            phone = f"{random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)}"
        else:
            phone = generate_phone()
        
        ville = random.choice(cities)
        # CP à 4 chiffres parfois
        if random.random() < 0.15:
            postal = random.choice(["", str(random.randint(1000, 9999)), "N/A"])
        else:
            postal = random.randint(10000, 99999)
        
        rows.append([nom, naf, phone, ville, postal])
    
    return rows

# 10. insee_data.csv
def generate_insee_data():
    rows = []
    
    natures = ["5710", "5499", "5499", "5710", "5499"]
    tranches = ["00", "01", "03", "11", "12", "21", "22", "31", "32", "41", "52", "53"]
    
    for i in range(random.randint(60, 170)):
        siren = generate_siren()
        siret = generate_siret()
        nature = random.choice(natures) if random.random() > 0.1 else random.choice(["NULL", "", "ABC"])
        
        # Incohérences de type
        if random.random() < 0.15:
            tranche = random.choice(["NULL", "N/A", "petite", "moyenne", "grande", ""])
        else:
            tranche = random.choice(tranches)
        
        activite = generate_naf() if random.random() > 0.1 else random.choice(["NULL", "", "ABC123"])
        
        rows.append([siren, siret, nature, tranche, activite])
    
    return rows

# Génération de tous les fichiers
files_config = [
    ("import_selection.csv", ["company_name", "email", "phone", "code_naf", "address", "city", "postal_code", "insee_siren", "insee_siege_siret"], generate_import_selection),
    ("hubspot_export.csv", ["email", "first_name", "last_name", "phone", "company", "stage"], generate_hubspot_export),
    ("prospects_formations.csv", ["entreprise", "email", "secteur", "code_postal", "ville", "date_contact"], generate_prospects_formations),
    ("annuaires_gmaps.csv", ["gmaps_businessName", "gmaps_phoneNumber", "gmaps_address", "gmaps_website"], generate_annuaires_gmaps),
    ("matching_import.csv", ["insee_siren", "matching_method", "score"], generate_matching_import),
    ("formation_clients.csv", ["nom_client", "email", "formation_suivie", "date_inscription", "status"], generate_formation_clients),
    ("export_comptes.csv", ["id_compte", "nom", "code_postal", "naf", "effectif", "chiffre_affaire"], generate_export_comptes),
    ("emails_raw.csv", ["email"], generate_emails_raw),
    ("prospects_btp.csv", ["nom_entreprise", "code_naf", "telephone", "ville", "code_postal"], generate_prospects_btp),
    ("insee_data.csv", ["siren", "siege_siret", "nature_juridique", "tranche_effectif", "activite_principale"], generate_insee_data),
]

if __name__ == "__main__":
    for filename, headers, generator_func in files_config:
        rows = generator_func()
        with open(filename, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter=',', quoting=csv.QUOTE_MINIMAL)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"✓ Généré {filename} avec {len(rows)} lignes")

