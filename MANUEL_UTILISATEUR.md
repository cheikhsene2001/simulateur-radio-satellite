# Manuel utilisateur — Simulateur AX.25 multi-modulation

Guide pratique pour installer et utiliser le simulateur. Pour comprendre son
fonctionnement interne, voir `document/document.tex` (rapport technique) et
`document/explication_flowgraphs.txt` / `explication_interface_web.txt`.

## Sommaire

1. [Installation](#1-installation)
2. [Utiliser les flowgraphs GNU Radio](#2-utiliser-les-flowgraphs-gnu-radio)
3. [Utiliser l'interface web](#3-utiliser-linterface-web)
4. [Mesurer le BER vs SNR](#4-mesurer-le-ber-vs-snr)
5. [Problèmes fréquents](#5-problèmes-fréquents)
6. [Fichiers générés](#6-fichiers-générés)

---

## 1. Installation

### Prérequis système
```bash
sudo apt update
sudo apt install python3 python3-pip python3-numpy
sudo apt install gnuradio gr-osmosdr
```

### Dépendances Python
```bash
cd job/
pip3 install -r requirements.txt
```

### Module gr-satellites (démodulateurs BPSK/AFSK)
Nécessaire pour la réception. Voir
[github.com/daniestevez/gr-satellites](https://github.com/daniestevez/gr-satellites)
pour l'installation complète, puis :
```bash
pip3 install construct websocket-client
```
Ces deux paquets sont des dépendances transitives de gr-satellites, faciles
à oublier : sans eux, `reception.grc` plante au démarrage avec une erreur
`ModuleNotFoundError`.

### Vérifier l'installation
```bash
python3 -c "import gnuradio; import satellites; print('OK')"
```
> **Piège fréquent** : si votre système a un environnement virtuel Python
> actif (`.venv`), il n'a probablement pas GNU Radio installé (GNU Radio
> s'installe au niveau système, pas dans un venv). Si la commande ci-dessus
> échoue avec `ModuleNotFoundError: No module named 'gnuradio'`, essayez
> avec l'interpréteur système :
> ```bash
> /usr/bin/python3 -c "import gnuradio; print('OK')"
> ```
> et utilisez `/usr/bin/python3` à la place de `python3` dans toute la suite
> de ce manuel si c'est votre cas.

---

## 2. Utiliser les flowgraphs GNU Radio

Les flowgraphs sont la référence technique du projet (fidèles à une vraie
chaîne radio). Deux fichiers, à utiliser toujours ensemble.

### 2.1 Lancer l'émetteur
```bash
gnuradio-companion gnu_radio/emission.grc
```
Cliquez sur **Execute** (▶). Une fenêtre s'ouvre avec :
- Un sélecteur **Modulation** (BPSK / GMSK / AFSK) — cliquable en direct,
  sans redémarrer.
- Trois curseurs : **Amplitude du bruit**, **Décalage Doppler**, **Fading**.
- Des visualisations en direct : constellation, spectre, signal temporel.

Tant que la fenêtre reste ouverte, l'émetteur écrit en boucle dans
`captures/signal_emission.bin` (signal modulé) et
`captures/bits_envoyes.bin` (bits avant modulation, référence pour le BER).

### 2.2 Lancer le récepteur
```bash
gnuradio-companion gnu_radio/reception.grc
```
Cliquez sur **Execute**.

> ⚠️ **Étape obligatoire** : réglez le sélecteur **Modulation** de
> `reception.grc` sur **exactement la même valeur** que celui utilisé côté
> `emission.grc`. Le récepteur ne devine jamais la modulation utilisée — si
> les deux ne correspondent pas, le décodage échouera silencieusement (BER
> élevé, aucune trame valide).

Le récepteur écrit en boucle dans `captures/bits_demod.bin`.

### 2.3 Analyser le résultat
Une fois les deux flowgraphs exécutés quelques secondes, arrêtez-les (■) et
lancez :
```bash
/usr/bin/python3 python/ax25_analyze.py
```
Affiche : comparaison bits émis/reçus, BER, et le détail de chaque trame
AX.25 décodée (destination, source, message, validité du CRC).

---

## 3. Utiliser l'interface web

Version interactive et rapide (réponse en moins d'une seconde), pour tester
sans attendre l'exécution d'un flowgraph complet.

### 3.1 Lancer le serveur
```bash
cd webapp/backend
/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Ouvrir ensuite `http://localhost:8000` dans un navigateur.

### 3.2 Créer et tester une trame
1. Renseignez **Destination** / **Source**, ou choisissez un pays dans le
   menu déroulant (préremplit le message automatiquement).
2. Choisissez la **Modulation** (BPSK / GMSK / AFSK).
3. Réglez les curseurs **SNR**, **Doppler**, **Fading**.
4. Cliquez **Lancer la simulation** : la constellation, le spectre, le
   signal temporel et le résultat du décodage (avec CRC) s'affichent
   immédiatement.

### 3.3 Exporter / importer une trame
- **Export** : la trame construite est affichée en hexadécimal, avec
  boutons **Copier le hex** et **Télécharger .bin**.
- **Import** : collez un hexadécimal (ou chargez un fichier binaire) dans
  la zone dédiée, puis cliquez **Décoder la trame importée** — fonctionne
  indépendamment de toute simulation.
- **Exporter le signal IQ (.iq)** : télécharge le signal modulé complet au
  format complexe brut.

### 3.4 Comparer les trois modulations (balayage BER/PER)
Dans la section **BER / PER vs SNR**, réglez la plage de SNR (min/max/pas)
et le nombre d'essais par point, puis cliquez **Lancer le balayage**. Les
trois courbes (BPSK/GMSK/AFSK) se tracent en échelle logarithmique pour
comparaison directe.

---

## 4. Mesurer le BER vs SNR (flowgraphs GNU Radio)

Pour une campagne automatisée pilotant réellement les flowgraphs GNU Radio
(plus lent que l'interface web, mais fidèle à la référence technique) :

```bash
cd python
/usr/bin/python3 ax25_ber_snr.py --quick   # test rapide : GMSK seul, 2 points de SNR
/usr/bin/python3 ax25_ber_snr.py           # campagne complete : 3 modulations x 9 SNR (~20 min)
```

Résultats sauvegardés dans `captures/ber_vs_snr.csv` (une ligne par
combinaison modulation/SNR : BER, nombre de trames valides, contenu
décodé).

---

## 5. Problèmes fréquents

| Symptôme | Cause probable | Solution |
|---|---|---|
| `ModuleNotFoundError: No module named 'gnuradio'` | Un environnement virtuel Python (`.venv`) est actif et masque l'interpréteur système | Utiliser `/usr/bin/python3` explicitement |
| `reception.grc` plante au démarrage (`ModuleNotFoundError: construct` ou `websocket`) | Dépendances de gr-satellites manquantes | `pip3 install construct websocket-client` |
| Aucune trame décodée, BER élevé, quelle que soit la modulation | `modulation_index` différent entre émission et réception | Vérifier que les deux sélecteurs sont réglés sur la même modulation |
| GMSK ne décode rien dès qu'il y a du bruit | Ancien bug corrigé dans ce projet (voir CHANGELOG v2.0.0) | Vérifier que vous utilisez la version courante de `reception.grc` (démodulation GMSK à rythme fixe, pas le `GMSK Demod` natif seul) |
| `input_index must be < ninputs` en pilotant un flowgraph depuis un script Python | Le bloc `Selector` doit être configuré (`set_modulation_index`) **après** `tb.start()`, jamais avant | Voir `document/explication_flowgraphs.txt`, section sur le sélecteur |
| L'interface web dit "backend hors ligne" | Le serveur `uvicorn` n'est pas lancé, ou lancé sur un autre port | Vérifier la commande de la section 3.1 |
| `rtl_test` ou `iio_info` ne trouvent aucun périphérique (usage avec matériel SDR réel) | Passage USB non configuré dans VirtualBox | Activer le contrôleur USB 2.0/3.0 et ajouter un filtre pour l'appareil dans les paramètres de la VM |

---

## 6. Fichiers générés

| Fichier | Contenu |
|---|---|
| `captures/signal_emission.bin` | Signal modulé, format complexe (complex64) |
| `captures/bits_envoyes.bin` | Bits émis avant modulation (référence pour le BER) |
| `captures/bits_demod.bin` | Bits démodulés côté réception (un bit par octet, 0x00/0x01) |
| `captures/ber_vs_snr.csv` | Résultats d'une campagne de mesure BER vs SNR |

---

*Pour toute question sur l'architecture ou les choix de conception, consulter le rapport technique complet dans `document/document.tex` (ou `document.pdf`).*
