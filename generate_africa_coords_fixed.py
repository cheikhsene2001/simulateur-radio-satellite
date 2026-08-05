#!/usr/bin/env python3
"""
Génère le fichier Excel des pays africains (corrigé : ajout du Burundi)
"""
import pandas as pd

# Données des 54 pays africains (ajout du Burundi)
data = [
    # Afrique du Nord
    {"Pays": "Algérie", "Capitale": "Alger", "Latitude": 36.7538, "Longitude": 3.0588},
    {"Pays": "Égypte", "Capitale": "Le Caire", "Latitude": 30.0444, "Longitude": 31.2357},
    {"Pays": "Libye", "Capitale": "Tripoli", "Latitude": 32.8872, "Longitude": 13.1913},
    {"Pays": "Maroc", "Capitale": "Rabat", "Latitude": 34.0209, "Longitude": -6.8416},
    {"Pays": "Soudan", "Capitale": "Khartoum", "Latitude": 15.5007, "Longitude": 32.5599},
    {"Pays": "Tunisie", "Capitale": "Tunis", "Latitude": 36.8065, "Longitude": 10.1815},
    
    # Afrique de l'Ouest
    {"Pays": "Bénin", "Capitale": "Porto-Novo", "Latitude": 6.4969, "Longitude": 2.6289},
    {"Pays": "Burkina Faso", "Capitale": "Ouagadougou", "Latitude": 12.3714, "Longitude": -1.5197},
    {"Pays": "Cabo Verde", "Capitale": "Praia", "Latitude": 14.9315, "Longitude": -23.5125},
    {"Pays": "Côte d'Ivoire", "Capitale": "Yamoussoukro", "Latitude": 6.8276, "Longitude": -5.2893},
    {"Pays": "Gambie", "Capitale": "Banjul", "Latitude": 13.4549, "Longitude": -16.5914},
    {"Pays": "Ghana", "Capitale": "Accra", "Latitude": 5.6037, "Longitude": -0.1870},
    {"Pays": "Guinée", "Capitale": "Conakry", "Latitude": 9.6412, "Longitude": -13.5784},
    {"Pays": "Guinée-Bissau", "Capitale": "Bissau", "Latitude": 11.8636, "Longitude": -15.5977},
    {"Pays": "Liberia", "Capitale": "Monrovia", "Latitude": 6.3156, "Longitude": -10.8074},
    {"Pays": "Mali", "Capitale": "Bamako", "Latitude": 12.6392, "Longitude": -8.0029},
    {"Pays": "Mauritanie", "Capitale": "Nouakchott", "Latitude": 18.0735, "Longitude": -15.9582},
    {"Pays": "Niger", "Capitale": "Niamey", "Latitude": 13.5127, "Longitude": 2.1126},
    {"Pays": "Nigeria", "Capitale": "Abuja", "Latitude": 9.0579, "Longitude": 7.4951},
    {"Pays": "Sénégal", "Capitale": "Dakar", "Latitude": 14.7167, "Longitude": -17.4677},
    {"Pays": "Sierra Leone", "Capitale": "Freetown", "Latitude": 8.4840, "Longitude": -13.2349},
    {"Pays": "Togo", "Capitale": "Lomé", "Latitude": 6.1725, "Longitude": 1.2314},

    # Afrique centrale
    {"Pays": "Angola", "Capitale": "Luanda", "Latitude": -8.8390, "Longitude": 13.2894},
    {"Pays": "Cameroun", "Capitale": "Yaoundé", "Latitude": 3.8480, "Longitude": 11.5021},
    {"Pays": "République centrafricaine", "Capitale": "Bangui", "Latitude": 4.3947, "Longitude": 18.5582},
    {"Pays": "Tchad", "Capitale": "N'Djaména", "Latitude": 12.1348, "Longitude": 15.0557},
    {"Pays": "Congo", "Capitale": "Brazzaville", "Latitude": -4.2634, "Longitude": 15.2429},
    {"Pays": "RDC", "Capitale": "Kinshasa", "Latitude": -4.4419, "Longitude": 15.2663},
    {"Pays": "Guinée équatoriale", "Capitale": "Malabo", "Latitude": 3.7504, "Longitude": 8.7371},
    {"Pays": "Gabon", "Capitale": "Libreville", "Latitude": 0.4162, "Longitude": 9.4673},
    {"Pays": "Sao Tomé-et-Principe", "Capitale": "São Tomé", "Latitude": 0.3302, "Longitude": 6.7333},

    # Afrique de l'Est
    {"Pays": "Comores", "Capitale": "Moroni", "Latitude": -11.7172, "Longitude": 43.2473},
    {"Pays": "Djibouti", "Capitale": "Djibouti", "Latitude": 11.5806, "Longitude": 43.1425},
    {"Pays": "Érythrée", "Capitale": "Asmara", "Latitude": 15.3229, "Longitude": 38.9251},
    {"Pays": "Éthiopie", "Capitale": "Addis-Abeba", "Latitude": 9.0320, "Longitude": 38.7469},
    {"Pays": "Kenya", "Capitale": "Nairobi", "Latitude": -1.2921, "Longitude": 36.8219},
    {"Pays": "Madagascar", "Capitale": "Antananarivo", "Latitude": -18.8792, "Longitude": 47.5079},
    {"Pays": "Maurice", "Capitale": "Port-Louis", "Latitude": -20.1609, "Longitude": 57.5012},
    {"Pays": "Ouganda", "Capitale": "Kampala", "Latitude": 0.3476, "Longitude": 32.5825},
    {"Pays": "Rwanda", "Capitale": "Kigali", "Latitude": -1.9441, "Longitude": 30.0619},
    {"Pays": "Seychelles", "Capitale": "Victoria", "Latitude": -4.6191, "Longitude": 55.4513},
    {"Pays": "Somalie", "Capitale": "Mogadiscio", "Latitude": 2.0469, "Longitude": 45.3182},
    {"Pays": "Soudan du Sud", "Capitale": "Juba", "Latitude": 4.8594, "Longitude": 31.5712},
    {"Pays": "Tanzanie", "Capitale": "Dodoma", "Latitude": -6.1629, "Longitude": 35.7516},

    # Afrique australe
    {"Pays": "Afrique du Sud", "Capitale": "Pretoria", "Latitude": -25.7479, "Longitude": 28.2293},
    {"Pays": "Botswana", "Capitale": "Gaborone", "Latitude": -24.6282, "Longitude": 25.9231},
    {"Pays": "Eswatini", "Capitale": "Mbabane", "Latitude": -26.3186, "Longitude": 31.1412},
    {"Pays": "Lesotho", "Capitale": "Maseru", "Latitude": -29.3158, "Longitude": 27.4850},
    {"Pays": "Malawi", "Capitale": "Lilongwe", "Latitude": -13.9626, "Longitude": 33.7741},
    {"Pays": "Mozambique", "Capitale": "Maputo", "Latitude": -25.9692, "Longitude": 32.5732},
    {"Pays": "Namibie", "Capitale": "Windhoek", "Latitude": -22.5609, "Longitude": 17.0658},
    {"Pays": "Zambie", "Capitale": "Lusaka", "Latitude": -15.3875, "Longitude": 28.3228},
    {"Pays": "Zimbabwe", "Capitale": "Harare", "Latitude": -17.8252, "Longitude": 31.0335},
    {"Pays": "Burundi", "Capitale": "Gitega", "Latitude": -3.4264, "Longitude": 29.93}
]

# Créer le DataFrame
df = pd.DataFrame(data)

# Sauvegarder en Excel
df.to_excel('coordonnees_afrique.xlsx', index=False, engine='openpyxl')
print(f"✅ Fichier créé : {len(df)} pays")
print(df.head())
