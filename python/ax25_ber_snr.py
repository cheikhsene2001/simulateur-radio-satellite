#!/usr/bin/env python3
from __future__ import annotations

import csv
import math
import os
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import Qt  # noqa: E402

import ax25_analyze as analyze  # noqa: E402
import ax25_reception  # noqa: E402
import ax25_simulator  # noqa: E402


PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "captures"
BASE.mkdir(parents=True, exist_ok=True)
TX_SIGNAL = BASE / "signal_emission.bin"
TX_BITS = BASE / "bits_envoyes.bin"
RX_BITS = BASE / "bits_demod.bin"
RESULTS_CSV = BASE / "ber_vs_snr.csv"
TX_DURATION_S = 12.0
RX_DURATION_S = 12.0


def noise_voltage_from_snr_db(snr_db: float) -> float:
    return 10.0 ** (-snr_db / 20.0)


def run_block(tb, duration_s: float = 12.0) -> None:
    tb.start()
    time.sleep(duration_s)
    tb.stop()
    tb.wait()


def ensure_files_removed() -> None:
    # Supprime les fichiers seulement s'ils existent
    for p in (TX_SIGNAL, TX_BITS, RX_BITS):
        if p.exists():
            try:
                p.unlink()
                print(f"  Suppression de {p.name}")
            except:
                pass


def load_bits() -> tuple[np.ndarray, np.ndarray]:
    # Attendre que les fichiers soient créés
    max_attempts = 10
    for attempt in range(max_attempts):
        if TX_BITS.exists() and RX_BITS.exists():
            break
        print(f"  Attente des fichiers... ({attempt+1}/{max_attempts})")
        time.sleep(1)
    
    if not TX_BITS.exists() or not RX_BITS.exists():
        raise RuntimeError(f"Fichiers manquants: TX={TX_BITS.exists()}, RX={RX_BITS.exists()}")
    
    tx_bytes = np.fromfile(TX_BITS, dtype=np.uint8)
    rx_bits = np.fromfile(RX_BITS, dtype=np.uint8) & 0x01
    
    if len(tx_bytes) == 0 or len(rx_bits) == 0:
        raise RuntimeError("Fichiers vides après exécution TX/RX.")
    
    return tx_bytes, rx_bits


def main() -> None:
    snr_values = [0, 2, 4, 6, 8, 10, 12, 14, 16]
    app = Qt.QApplication([])

    rows = []

    print("=" * 60)
    print("  MESURE BER vs SNR - GMSK AX.25")
    print("=" * 60)

    for snr_db in snr_values:
        ensure_files_removed()
        
        print(f"\n[Test] SNR = {snr_db} dB")

        # Lancer l'émetteur
        tx = ax25_simulator.ax25_simulator()
        tx.set_am(noise_voltage_from_snr_db(snr_db))
        tx.set_doppler(0)
        tx.set_fading_gain(0)
        run_block(tx, TX_DURATION_S)

        # Lancer le récepteur
        rx = ax25_reception.ax25_reception()
        run_block(rx, RX_DURATION_S)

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

        decoded = analyze.decode_from_rx_bits(rx_aligned)
        ok = decoded is not None and decoded[0].crc_ok
        info = decoded[0].info if decoded else ""

        rows.append(
            {
                "snr_db": snr_db,
                "noise_voltage": noise_voltage_from_snr_db(snr_db),
                "bit_order": order,
                "shift_bits": best["shift"],
                "ber_window": best["ber"],
                "ber_global": full_ber,
                "crc_ok": ok,
                "info": info,
            }
        )

        print(
            f"  SNR={snr_db:>2} dB | "
            f"BER={full_ber:.6f} | "
            f"CRC={'✅ OK' if ok else '❌ NO'} | "
            f"info={info!r}"
        )

        del tx
        del rx

    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "snr_db",
                "noise_voltage",
                "bit_order",
                "shift_bits",
                "ber_window",
                "ber_global",
                "crc_ok",
                "info",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n" + "=" * 60)
    print(f"✅ Résultats sauvegardés dans: {RESULTS_CSV}")
    print("=" * 60)
    app.quit()


if __name__ == "__main__":
    main()
