# Simulateur de Communication Radio Satellite

## Description
Simulateur complet de communication descendante (downlink) d'un satellite en orbite basse utilisant GNU Radio.  
Projet développé dans le cadre d'un stage à SENSAT.

Le projet SENSAT marque une étape historique pour le Sénégal, qui rejoint ainsi le cercle restreint des nations spatiales avec le lancement de son premier satellite, GAINDESAT-1A. Initié par le Ministère de l'Enseignement Supérieur, de la Recherche et de l'Innovation (MESRI), ce projet ambitieux vise à concevoir et lancer des satellites innovants par des compétences sénégalaises, au service des enjeux environnementaux, économiques et technologiques du pays.

## Objectifs du stage
- Génération de trames AX.25 contenant des données de télémétrie
- Modulations AFSK, GFSK et BPSK
- Simulation du canal spatial (bruit AWGN, Doppler, fading)
- Chaîne de réception complète
- Analyse BER vs SNR
- Interface web de simulation

## Structure du projet
job/
├── captures/ # Fichiers de captures
│ ├── bits_demod.bin # Bits démodulés
│ ├── bits_envoyes.bin # Bits envoyés
│ └── signal_emission.bin # Signal brut
├── gnu_radio/ # Flowgraphs GNU Radio
│ ├── emission.grc # Flowgraph émission
│ ├── reception.grc # Flowgraph réception
│ ├── ax25_simulator.py # Code généré émission
│ └── ax25_reception.py # Code généré réception
├── python/ # Modules Python
│ ├── ax25.py # Source AX.25 pour GNU Radio
│ ├── ax25_analyze.py # Analyseur/décodeur
│ ├── ax25_ber_snr.py # Calcul BER/SNR
│ └── ax25_reception.py # Récepteur autonome
├── coordonnees_afrique.csv # Coordonnées des pays (54 pays)
├── coordonnees_afrique.xlsx # Version Excel
├── generate_africa_coords.py # Générateur de coordonnées
├── generate_africa_coords_fixed.py
├── README.md
├── CHANGELOG.md
├── PROGRESS.md
└── requirements.txt

## Fonctionnalités

### Émission (GNU Radio)
- Génération de trames AX.25
- Encodage des coordonnées géographiques
- Modulation AFSK/GFSK/BPSK
- Préambule et synchronisation

### Réception et décodage
- Démodulation du signal
- Décodage des trames AX.25
- Extraction des coordonnées
- Vérification CRC
- Affichage des pays uniques
- Statistiques de réception

### Analyse
- Calcul du BER (Bit Error Rate)
- Comparaison TX/RX
- Alignement automatique des bits
- Support des ordres big/little endian

## Installation

### Prérequis
```bash
# Python 3.8+
sudo apt update
sudo apt install python3 python3-pip python3-numpy

# GNU Radio
sudo apt install gnuradio gr-osmosdr

# Dépendances Python
pip3 install numpy pandas openpyxl matplotlib
