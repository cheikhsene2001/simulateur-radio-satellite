# Suivi d'avancement du projet

## Statistiques
- Date de début : juin 2026
- Dernière mise à jour : 10/08/2026
- Progression globale : ~75%

## Tâches réalisées

### ✅ Terminé
- [x] Étude de GNU Radio et AX.25
- [x] Installation de l'environnement
- [x] Module AX.25 pour GNU Radio
- [x] Générateur de trames avec coordonnées (54 pays)
- [x] Analyseur/décodeur de trames
- [x] Comparaison TX/RX avec alignement automatique
- [x] Intégration BPSK/GMSK/AFSK dans GNU Radio (sélecteur temps réel)
- [x] Canal spatial (AWGN, Doppler, fading)
- [x] Chaîne de réception complète (démodulateurs assortis par modulation)
- [x] Intégration du module gr-satellites (démodulateurs BPSK/AFSK)
- [x] Diagnostic et correction du décrochage GMSK sous bruit
- [x] Analyse BER vs SNR (campagne complète, 3 modulations)
- [x] Interface web de simulation (FastAPI + moteur NumPy)
- [x] Export/import de trames (hexadécimal, binaire)
- [x] Génération de fichiers IQ
- [x] Rapport technique détaillé (LaTeX)

### 🟡 En cours
- [ ] Campagne BER vs SNR avec plusieurs essais moyennés par point (Monte-Carlo)
- [ ] Filtre RRC pour la BPSK

### 🔴 À faire
- [ ] Intégration matérielle SDR (ADALM-PLUTO, RTL-SDR) -- non commencée
- [ ] AFSK authentique (tons audio Bell 202 sur porteuse FM)
- [ ] Déploiement sur Raspberry Pi (station sol autonome)
- [ ] Démonstration opérationnelle complète avec matériel réel
