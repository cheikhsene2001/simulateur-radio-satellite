#!/usr/bin/env python3
"""
Décodeur AX.25 - Analyse des trames reçues
"""

import argparse
from dataclasses import dataclass
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TX_PATH = PROJECT_ROOT / "captures" / "bits_envoyes.bin"
DEFAULT_RX_PATH = PROJECT_ROOT / "captures" / "bits_demod.bin"


def crc_ccitt(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


def reverse_bits_per_byte(data):
    x = data.astype(np.uint8)
    x = ((x & 0xF0) >> 4) | ((x & 0x0F) << 4)
    x = ((x & 0xCC) >> 2) | ((x & 0x33) << 2)
    x = ((x & 0xAA) >> 1) | ((x & 0x55) << 1)
    return x


def unpack_tx_bits(tx_bytes, order):
    return np.unpackbits(tx_bytes, bitorder=order).astype(np.uint8)


def align_and_ber(tx_bits, rx_bits, max_shift=2000, sample_len=30000):
    n = min(sample_len, len(tx_bits), len(rx_bits))
    if n <= 0:
        raise ValueError("Streams vides")

    tx = tx_bits[:n]
    rx = rx_bits
    best = {"shift": 0, "invert": False, "errors": n + 1, "tested_len": n, "ber": 1.0}

    for invert in (False, True):
        rx_eval = rx ^ (1 if invert else 0)
        for shift in range(-max_shift, max_shift + 1):
            if shift >= 0:
                tx_seg = tx[:n - shift]
                rx_seg = rx_eval[shift:shift + len(tx_seg)]
            else:
                tx_seg = tx[-shift:n]
                rx_seg = rx_eval[:len(tx_seg)]
            if len(tx_seg) < 200:
                continue
            errors = int(np.count_nonzero(tx_seg ^ rx_seg))
            if errors < best["errors"]:
                best.update({"shift": shift, "invert": invert, "errors": errors,
                            "tested_len": len(tx_seg), "ber": errors / len(tx_seg)})
    return best


def apply_alignment(rx_bits, shift, invert):
    aligned = rx_bits ^ (1 if invert else 0)
    if shift > 0:
        return aligned[shift:]
    if shift < 0:
        return np.concatenate([np.zeros(-shift, dtype=np.uint8), aligned])
    return aligned


def bits_to_bytes(bits, order, offset):
    if offset > 0:
        bits = bits[offset:]
    usable = (len(bits) // 8) * 8
    if usable == 0:
        return np.array([], dtype=np.uint8)
    return np.packbits(bits[:usable], bitorder=order).astype(np.uint8)


def decode_addr(addr_field):
    if len(addr_field) < 2:
        return "", 0
    callsign = "".join(chr((b >> 1) & 0x7F) for b in addr_field[:-1]).strip()
    ssid = (addr_field[-1] >> 1) & 0x0F
    return callsign, ssid


@dataclass
class DecodedFrame:
    destination: str
    source: str
    control: int
    pid: int
    info: str
    fcs_rx: int
    fcs_calc: int
    crc_ok: bool
    details: str


def parse_ax25_frame(frame):
    if len(frame) < 18:
        return None
    
    dst = frame[:7]
    src = frame[7:14]
    ctrl = frame[14]
    pid = frame[15]
    info = frame[16:-2]
    fcs_rx = int.from_bytes(frame[-2:], "little")
    fcs_calc = crc_ccitt(frame[:-2])
    dst_cs, dst_ssid = decode_addr(dst)
    src_cs, src_ssid = decode_addr(src)
    
    return DecodedFrame(
        destination=dst_cs,
        source=src_cs,
        control=ctrl,
        pid=pid,
        info=info.decode("ascii", errors="replace"),
        fcs_rx=fcs_rx,
        fcs_calc=fcs_calc,
        crc_ok=(fcs_rx == fcs_calc),
        details=f"DST SSID={dst_ssid}, SRC SSID={src_ssid}",
    )


def extract_frames(stream_bytes):
    flags = np.flatnonzero(stream_bytes == 0x7E)
    frames = []
    for a, b in zip(flags[:-1], flags[1:]):
        if b - a > 1:
            frames.append(bytes(stream_bytes[a+1:b]))
    return frames


def parse_coordinates(info):
    parts = info.split("|")
    result = {}
    for part in parts:
        if ":" in part:
            key, value = part.split(":", 1)
            result[key] = value
    return result


def decode_all_frames(rx_aligned):
    all_frames = []
    
    for invert in (False, True):
        bits_i = rx_aligned ^ (1 if invert else 0)
        for order in ("big", "little"):
            for offset in range(8):
                packed = bits_to_bytes(bits_i, order, offset)
                for reverse in (False, True):
                    stream = reverse_bits_per_byte(packed) if reverse else packed
                    for fr in extract_frames(stream):
                        cand = parse_ax25_frame(fr)
                        if cand and cand.crc_ok:
                            all_frames.append(cand)
    
    return all_frames


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tx", default=str(DEFAULT_TX_PATH))
    parser.add_argument("--rx", default=str(DEFAULT_RX_PATH))
    args = parser.parse_args()

    tx_bytes = np.fromfile(args.tx, dtype=np.uint8)
    rx_bits = np.fromfile(args.rx, dtype=np.uint8) & 0x01

    if len(tx_bytes) == 0 or len(rx_bits) == 0:
        print("Fichiers vides")
        return

    # Alignement
    tx_bits_big = unpack_tx_bits(tx_bytes, "big")
    tx_bits_little = unpack_tx_bits(tx_bytes, "little")
    
    res_big = align_and_ber(tx_bits_big, rx_bits)
    res_little = align_and_ber(tx_bits_little, rx_bits)
    
    if res_big["ber"] <= res_little["ber"]:
        order = "big"
        best = res_big
    else:
        order = "little"
        best = res_little
    
    rx_aligned = apply_alignment(rx_bits, best["shift"], best["invert"])

    print("=== Comparaison bits TX/RX ===")
    print(f"TX bytes: {len(tx_bytes)}")
    print(f"RX bits : {len(rx_bits)}")
    print(f"BER (fenetre) : {best['ber']:.6f} ({best['errors']}/{best['tested_len']})")

    # Décodage
    all_frames = decode_all_frames(rx_aligned)
    print(f"\n=== {len(all_frames)} trames décodées ===")

    # Récupération des coordonnées
    coord_frames = []
    for frame in all_frames:
        coords = parse_coordinates(frame.info)
        if coords and 'PAYS' in coords:
            coord_frames.append((coords, frame))

    if not coord_frames:
        print("Aucune trame avec coordonnées")
        return

    # Suppression des doublons
    pays_vus = {}
    for coords, frame in coord_frames:
        pays = coords.get('PAYS', '')
        if pays and pays not in pays_vus:
            pays_vus[pays] = {
                'capitale': coords.get('CAP', ''),
                'lat': coords.get('LAT', ''),
                'lon': coords.get('LON', '')
            }

    print(f"\n=== Coordonnées des pays ({len(pays_vus)} pays) ===")
    print(f"{'Pays':<25} {'Capitale':<20} {'Latitude':<12} {'Longitude':<12}")
    print("-" * 70)
    
    for pays in sorted(pays_vus.keys()):
        info = pays_vus[pays]
        print(f"{pays:<25} {info['capitale']:<20} {info['lat']:<12} {info['lon']:<12}")

    # Petit résumé
    print(f"\nTotal trames reçues: {len(coord_frames)}")
    print(f"Pays différents: {len(pays_vus)}")


if __name__ == "__main__":
    main()
