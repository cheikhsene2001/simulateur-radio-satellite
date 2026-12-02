# Simulateur de Communication Radio Satellite

## Description
Simulateur complet de communication descendante (downlink) d'un satellite en orbite basse, avec trois modulations comparables (BPSK, GMSK, AFSK), basé sur GNU Radio et complété par une interface web interactive.
Projet développé dans le cadre d'un stage à SENSAT.

Le projet SENSAT marque une étape historique pour le Sénégal, qui rejoint ainsi le cercle restreint des nations spatiales avec le lancement de son premier satellite, GAINDESAT-1A. Initié par le Ministère de l'Enseignement Supérieur, de la Recherche et de l'Innovation (MESRI), ce projet ambitieux vise à concevoir et lancer des satellites innovants par des compétences sénégalaises, au service des enjeux environnementaux, économiques et technologiques du pays.

## Objectifs du stage
- Génération de trames AX.25 contenant des données de télémétrie
- Modulations AFSK, GFSK/GMSK et BPSK, sélectionnables en temps réel
- Simulation du canal spatial (bruit AWGN, Doppler, fading)
- Chaîne de réception complète
- Analyse BER vs SNR
- Interface web de simulation

État d'avancement détaillé : voir [PROGRESS.md](PROGRESS.md) et [CHANGELOG.md](CHANGELOG.md).

## Structure du projet
```
job/
├── captures/                          # Fichiers de capture et résultats de mesure
│   ├── bits_demod.bin                 # Bits démodulés
│   ├── bits_envoyes.bin               # Bits envoyés
│   ├── signal_emission.bin            # Signal IQ brut
│   └── ber_vs_snr.csv                 # Résultats de la campagne BER vs SNR
├── document/                          # Rapport technique et documentation
│   ├── document.tex / document.pdf    # Rapport technique complet (LaTeX)
│   ├── explication_flowgraphs.txt     # Explication détaillée des 2 flowgraphs
│   ├── explication_interface_web.txt  # Explication détaillée de l'interface web
│   └── img/                           # Captures d'écran et figures du rapport
├── gnu_radio/                         # Flowgraphs GNU Radio (référence technique)
│   ├── emission.grc                   # Flowgraph émission (sélecteur BPSK/GMSK/AFSK)
│   ├── reception.grc                  # Flowgraph réception (démodulateurs assortis)
│   ├── ax25_simulator.py              # Code Python généré (émission)
│   ├── ax25_reception.py              # Code Python généré (réception)
│   └── ax25_simulator_epy_block_0.py  # Bloc Python embarqué : génération des trames AX.25
├── python/                            # Scripts d'analyse et d'automatisation
│   ├── ax25_analyze.py                # Analyseur/décodeur de trames AX.25
│   ├── ax25_ber_snr.py                # Automatisation de la mesure BER vs SNR
│   ├── ax25_reception.py              # Récepteur autonome
│   ├── ax25_simulator.py              # Émetteur autonome
│   └── ax25_simulator_epy_block_0.py  # Bloc source AX.25 (variante autonome)
├── webapp/                            # Interface web interactive
│   ├── backend/                       # API FastAPI + moteur de simulation NumPy
│   │   ├── main.py                    # Routes de l'API REST
│   │   ├── schemas.py                 # Modèles de requête/réponse (Pydantic)
│   │   └── dsp/                       # Modulation, canal, démodulation, métriques (NumPy pur)
│   └── frontend/                      # Interface (HTML/CSS/JS natif, sans framework)
├── coordonnees_afrique.csv            # Coordonnées des pays (53 pays)
├── coordonnees_afrique.xlsx           # Version Excel
├── generate_africa_coords.py          # Générateur de coordonnées
├── generate_africa_coords_fixed.py
├── README.md
├── CHANGELOG.md
├── PROGRESS.md
└── requirements.txt
```

## Fonctionnalités

### Émission (GNU Radio)
- Génération de trames AX.25 encodant les coordonnées géographiques de 53 pays africains
- Sélecteur de modulation en temps réel : **BPSK**, **GMSK**, **AFSK** (basculement pendant l'exécution du flowgraph)
- Canal spatial simulé : bruit AWGN, effet Doppler, fading multi-trajets
- Préambule et synchronisation

### Réception et décodage
- Démodulation adaptée à chaque modulation : démodulateurs professionnels du module [gr-satellites](https://github.com/daniestevez/gr-satellites) pour BPSK/AFSK (FLL, AGC, boucle de Costas/Gardner), démodulation GMSK à rythme fixe développée sur mesure (voir ci-dessous)
- Décodage des trames AX.25, vérification CRC-16
- Extraction des coordonnées géographiques
- Comparaison bit à bit émission/réception avec alignement automatique (ordres big/little endian)

### Analyse
- Calcul du BER (Bit Error Rate) et du PER (Packet Error Rate)
- Campagne comparative BER vs SNR sur les trois modulations (0 à 16 dB)
- Script d'automatisation (`python/ax25_ber_snr.py`) pilotant les deux flowgraphs GNU Radio

### Interface web
- Backend FastAPI + moteur de simulation Python/NumPy indépendant de GNU Radio, pour une réponse interactive en moins d'une seconde
- Création et édition de trames AX.25, avec sélection directe d'un pays de la base de coordonnées
- Réglage du bruit, du décalage Doppler et du fading en direct
- Visualisation temps réel : constellation, spectre, signal temporel
- Calcul du BER/PER par balayage Monte-Carlo, comparaison simultanée des trois modulations
- Export du signal IQ, export/import de trames en hexadécimal ou binaire

### Anomalie identifiée et corrigée
Le démodulateur GMSK natif de GNU Radio décrochait totalement dès qu'un bruit était présent (quel que soit le SNR), à cause d'une boucle de récupération d'horloge conçue pour un décalage d'horloge qui n'existe pas dans ce simulateur (émetteur et récepteur partagent la même horloge logicielle). Remplacée par une démodulation à rythme fixe, sans boucle de poursuite. Détail complet dans `document/document.tex` et `document/explication_flowgraphs.txt`.

## Installation

### Prérequis
```bash
# Python 3.8+
sudo apt update
sudo apt install python3 python3-pip python3-numpy

# GNU Radio
sudo apt install gnuradio gr-osmosdr

# Module gr-satellites (démodulateurs BPSK/AFSK)
# voir https://github.com/daniestevez/gr-satellites pour l'installation complète

# Dépendances Python
pip3 install -r requirements.txt
pip3 install construct websocket-client   # dépendances transitives de gr-satellites
```

### Lancer les flowgraphs GNU Radio
```bash
gnuradio-companion gnu_radio/emission.grc
gnuradio-companion gnu_radio/reception.grc
```
Réglez `modulation_index` à la même valeur des deux côtés (0=BPSK, 1=GMSK, 2=AFSK) : le récepteur ne devine pas la modulation utilisée, il faut l'indiquer manuellement.

### Lancer l'interface web
```bash
cd webapp/backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Puis ouvrir `http://localhost:8000` dans un navigateur. Documentation API auto-générée sur `/docs`.

### Mesurer le BER vs SNR
```bash
python3 python/ax25_ber_snr.py           # campagne complète (3 modulations x 9 SNR)
python3 python/ax25_ber_snr.py --quick   # test rapide (GMSK seul, 2 points de SNR)
```
