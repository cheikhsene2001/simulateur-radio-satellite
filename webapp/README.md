# Interface web — Simulateur AX.25 (SEN-ENVISAT)

Interface web autonome (FastAPI + JS vanilla, sans framework front) pour
créer/éditer des trames AX.25, choisir une modulation (BPSK/GMSK/AFSK),
régler le canal (SNR, Doppler, fading), visualiser constellation/spectre/
signal temporel, calculer BER/PER et exporter le signal IQ.

## Architecture

Contrairement aux flowgraphs `gnu_radio/*.grc` (GNU Radio réel, utilisés
comme référence), cette interface embarque son **propre moteur de
simulation** en Python/NumPy pur (`backend/dsp/`) — indispensable pour
répondre en moins d'une seconde à chaque requête web, ce qu'un flowgraph
GNU Radio (20-40s par test) ne permet pas.

```
webapp/
├── backend/
│   ├── main.py          # API FastAPI
│   ├── schemas.py        # Modeles de requete/reponse (Pydantic)
│   └── dsp/
│       ├── ax25.py        # Construction/decodage de trame AX.25
│       ├── modulation.py  # Modulateurs/demodulateurs BPSK/GMSK/AFSK
│       ├── channel.py     # Canal AWGN + Doppler + fading
│       ├── metrics.py     # BER
│       └── engine.py      # Assemble tout, + balayage Monte Carlo (BER/PER)
└── frontend/
    ├── index.html
    ├── style.css
    └── app.js             # Fetch API + rendu Canvas (constellation/spectre/waveform/courbes)
```

## Lancer en local

```bash
cd webapp/backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Puis ouvrir `http://<ip-de-la-machine>:8000` dans un navigateur.
Documentation API auto-générée disponible sur `/docs`.

Dépendances (déjà dans `requirements.txt` à la racine du projet) :
`fastapi`, `uvicorn`, `numpy`.

## Déploiement Raspberry Pi

`--host 0.0.0.0` rend le service accessible depuis le réseau local. Pour un
déploiement permanent, envisager un service systemd lançant `uvicorn`
(sans `--reload`) plutôt qu'un lancement manuel.
