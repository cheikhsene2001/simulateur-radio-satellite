#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import Qt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# IMPORTANT : on pointe vers les flowgraphs multi-modulation de gnu_radio/
# (et non plus vers les anciennes versions GMSK-seul / payload Excel de python/).
# L'insertion en position 0 garantit que ax25_simulator / ax25_reception
# résolvent vers gnu_radio/, même si des fichiers de même nom existent dans python/.
sys.path.insert(0, str(PROJECT_ROOT / "gnu_radio"))

import ax25_analyze as analyze  # noqa: E402  (reste celui de python/)
import ax25_reception  # noqa: E402  (résout vers gnu_radio/ax25_reception.py)
import ax25_simulator  # noqa: E402  (résout vers gnu_radio/ax25_simulator.py)


BASE = PROJECT_ROOT / "captures"
BASE.mkdir(parents=True, exist_ok=True)
TX_SIGNAL = BASE / "signal_emission.bin"
TX_BITS = BASE / "bits_envoyes.bin"
RX_BITS = BASE / "bits_demod.bin"
RESULTS_CSV = BASE / "ber_vs_snr.csv"

# Durée par test : le payload CSV (54 pays x 20 répétitions) prend ~100s pour
# boucler entièrement à 9600 bauds. 20s ne couvre donc qu'une fraction du
# buffer, mais reste largement suffisant pour la fenêtre d'alignement de
# align_and_ber (30000 bits ~= 3.1s de flux utile). Si les résultats restent
# incohérents (BER élevé même a fort SNR), augmenter ces valeurs en premier.
TX_DURATION_S = 20.0
RX_DURATION_S = 20.0

MODULATIONS = {0: "BPSK", 1: "GMSK", 2: "AFSK"}
SNR_VALUES = [0, 2, 4, 6, 8, 10, 12, 14, 16]


def noise_voltage_from_snr_db(snr_db: float) -> float:
    return 10.0 ** (-snr_db / 20.0)


def run_block(tb, duration_s: float, after_start=None) -> None:
    # blocks.selector a un nombre de ports dynamique (max_streams=-1) qui n'est
    # resolu qu'au demarrage reel du flowgraph : set_input_index() echoue avec
    # "input_index must be < ninputs" si on l'appelle avant start(). D'ou le
    # hook after_start, execute juste apres start() et avant le sleep.
    tb.start()
    if after_start is not None:
        after_start(tb)
    time.sleep(duration_s)
    tb.stop()
    tb.wait()


def ensure_files_removed() -> None:
    for p in (TX_SIGNAL, TX_BITS, RX_BITS):
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass


def load_bits() -> tuple[np.ndarray, np.ndarray]:
    max_attempts = 10
    for attempt in range(max_attempts):
        if TX_BITS.exists() and RX_BITS.exists():
            break
        print(f"  Attente des fichiers... ({attempt + 1}/{max_attempts})")
        time.sleep(1)

    if not TX_BITS.exists() or not RX_BITS.exists():
        raise RuntimeError(f"Fichiers manquants: TX={TX_BITS.exists()}, RX={RX_BITS.exists()}")

    tx_bytes = np.fromfile(TX_BITS, dtype=np.uint8)
    rx_bits = np.fromfile(RX_BITS, dtype=np.uint8) & 0x01

    if len(tx_bytes) == 0 or len(rx_bits) == 0:
        raise RuntimeError("Fichiers vides après exécution TX/RX.")

    return tx_bytes, rx_bits


def sanitize_info(text: str, max_len: int = 80) -> str:
    """Rend le champ 'info' sûr pour l'écriture CSV quel que soit son contenu
    (le décodage sur un canal très bruité peut produire des octets binaires
    bruts qui font planter csv.writer sans cette étape)."""
    text = text[:max_len]
    return "".join(c if c.isprintable() else "." for c in text)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--quick", action="store_true",
        help="Test rapide : GMSK uniquement, 2 valeurs de SNR (0 et 10 dB), "
             "pour vérifier que la chaîne fonctionne avant le balayage complet.",
    )
    args = parser.parse_args()

    modulations = {1: "GMSK"} if args.quick else MODULATIONS
    snr_values = [0, 10] if args.quick else SNR_VALUES

    app = Qt.QApplication([])

    rows = []

    print("=" * 60)
    print("  MESURE BER vs SNR - BPSK / GMSK / AFSK")
    if args.quick:
        print("  (mode --quick : GMSK seul, 2 points SNR)")
    print("=" * 60)

    for mod_idx, mod_name in modulations.items():
        for snr_db in snr_values:
            ensure_files_removed()

            print(f"\n[Test] Modulation={mod_name} | SNR = {snr_db} dB")

            tx = ax25_simulator.ax25_simulator()
            tx.set_am(noise_voltage_from_snr_db(snr_db))
            tx.set_doppler(0)
            tx.set_fading_gain(0)
            run_block(tx, TX_DURATION_S, after_start=lambda tb: tb.set_modulation_index(mod_idx))
            del tx

            rx = ax25_reception.ax25_reception()
            run_block(rx, RX_DURATION_S, after_start=lambda tb: tb.set_modulation_index(mod_idx))
            del rx

            try:
                tx_bytes, rx_bits = load_bits()
            except RuntimeError as e:
                print(f"  ❌ Erreur: {e}")
                continue

            tx_bits_big = np.unpackbits(tx_bytes, bitorder="big").astype(np.uint8)
            tx_bits_little = np.unpackbits(tx_bytes, bitorder="little").astype(np.uint8)

            res_big = analyze.align_and_ber(tx_bits_big, rx_bits)
            res_little = analyze.align_and_ber(tx_bits_little, rx_bits)
            order = "big" if res_big["ber"] <= res_little["ber"] else "little"
            best = res_big if order == "big" else res_little
            rx_aligned = analyze.apply_alignment(rx_bits, shift=best["shift"], invert=best["invert"])
            tx_bits = tx_bits_big if order == "big" else tx_bits_little
            n_full = min(len(tx_bits), len(rx_aligned))
            full_errors = int(np.count_nonzero(tx_bits[:n_full] ^ rx_aligned[:n_full]))
            full_ber = full_errors / n_full if n_full else 1.0

            decoded = analyze.decode_all_frames(rx_aligned)
            ok = len(decoded) > 0
            if decoded:
                info_counts = Counter(f.info for f in decoded)
                info = info_counts.most_common(1)[0][0]
            else:
                info = ""
            info_safe = sanitize_info(info)

            rows.append(
                {
                    "modulation": mod_name,
                    "snr_db": snr_db,
                    "noise_voltage": noise_voltage_from_snr_db(snr_db),
                    "bit_order": order,
                    "shift_bits": best["shift"],
                    "ber_window": best["ber"],
                    "ber_global": full_ber,
                    "frames_decoded": len(decoded),
                    "crc_ok": ok,
                    "info": info_safe,
                }
            )

            print(
                f"  {mod_name} SNR={snr_db:>2} dB | "
                f"BER={full_ber:.6f} | "
                f"Trames={len(decoded)} | "
                f"CRC={'✅ OK' if ok else '❌ NO'} | "
                f"info={info_safe!r}"
            )

    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "modulation",
                "snr_db",
                "noise_voltage",
                "bit_order",
                "shift_bits",
                "ber_window",
                "ber_global",
                "frames_decoded",
                "crc_ok",
                "info",
            ],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n" + "=" * 60)
    print(f"✅ Résultats sauvegardés dans: {RESULTS_CSV}")
    print("=" * 60)
    app.quit()


if __name__ == "__main__":
    main()
