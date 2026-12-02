"""Chargement de la base de coordonnees des pays africains
(coordonnees_afrique.csv, a la racine du projet) et mise en forme du
message AX.25 associe, au meme format que le bloc Python embarque dans
gnu_radio/emission.grc (PAYS:...|CAP:...|LAT:...|LON:...)."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent.parent.parent / "coordonnees_afrique.csv"


@dataclass
class Country:
    pays: str
    capitale: str
    lat: str
    lon: str

    @property
    def message(self) -> str:
        return f"PAYS:{self.pays}|CAP:{self.capitale}|LAT:{self.lat}|LON:{self.lon}"


def load_countries() -> list[Country]:
    if not CSV_PATH.exists():
        return []
    with CSV_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [
            Country(
                pays=row.get("Pays", ""),
                capitale=row.get("Capitale", ""),
                lat=row.get("Latitude", "0"),
                lon=row.get("Longitude", "0"),
            )
            for row in reader
        ]
