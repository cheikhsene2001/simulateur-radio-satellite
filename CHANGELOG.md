# Changelog

## [2.0.0] - 2026-08-10

### Ajouté
- Support multi-modulation dans les flowgraphs GNU Radio : sélecteur temps réel
  BPSK / GMSK / AFSK (`modulation_index`), commutable pendant l'exécution, côté
  émission et réception.
- Voie BPSK construite à partir de blocs primitifs (Unpack K Bits → Chunks to
  Symbols → Repeat), impulsions rectangulaires, constellation à 2 points nets.
- Voie AFSK approximée par un modulateur/démodulateur GFSK en bande de base
  (limite documentée : pas de vrais tons audio Bell 202).
- Intégration du module [gr-satellites](https://github.com/daniestevez/gr-satellites)
  pour les démodulateurs BPSK et AFSK côté réception (FLL, AGC, boucle de
  Costas/Gardner).
- Campagne de mesure BER vs SNR complète et automatisée, comparant les trois
  modulations (`python/ax25_ber_snr.py`, `captures/ber_vs_snr.csv`).
- Interface web interactive (`webapp/`) : backend FastAPI + moteur de
  simulation Python/NumPy indépendant de GNU Radio (réponse < 1 s), création/
  édition de trames AX.25 avec sélection de pays, réglage du canal en direct,
  visualisation constellation/spectre/signal temporel, calcul BER/PER par
  balayage Monte-Carlo, export IQ, export/import de trames en hexadécimal ou
  binaire.
- Documents d'explication détaillée des flowgraphs et de l'interface web
  (`document/explication_flowgraphs.txt`, `document/explication_interface_web.txt`).
- Section pédagogique de vue d'ensemble dans le rapport technique
  (`document/document.tex`).

### Corrigé
- Décrochage total du démodulateur GMSK natif dès qu'un bruit AWGN était
  présent (BER ~40 % quel que soit le SNR, y compris à 16 dB) : la boucle de
  récupération d'horloge Mueller & Muller tentait de corriger un décalage
  d'horloge qui n'existe pas dans ce simulateur (émetteur et récepteur
  partagent la même horloge logicielle). Remplacée par une démodulation à
  rythme fixe (Quadrature Demod + Moving Average + Keep 1 in N), sans boucle
  de poursuite inutile.
- `ax25_ber_snr.py` appelait une fonction de décodage renommée
  (`decode_from_rx_bits` → `decode_all_frames`) sans mise à jour de l'appel,
  provoquant un plantage systématique.
- `ax25_ber_snr.py` importait les anciens flowgraphs GMSK-seul (`python/`) au
  lieu des flowgraphs multi-modulation (`gnu_radio/`).
- Erreur d'écriture CSV sur les résultats de mesure contenant des octets
  binaires bruts (décodage sur canal très bruité).

## [1.0.0] - 2024-01-15

### Ajouté
- Module AX.25 pour GNU Radio
- Analyseur de trames avec extraction des coordonnées
- Base de données des pays africains (54 pays)
- Calcul BER/SNR
- Comparaison TX/RX avec alignement automatique
- Flowgraphs GNU Radio émission/réception

### Modifié
- Optimisation du décodage des trames
- Amélioration de l'affichage

### Corrigé
- Problème d'affichage des pays en boucle
- Alignement des bits
