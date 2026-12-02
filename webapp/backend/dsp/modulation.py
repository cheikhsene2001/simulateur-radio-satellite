"""Modulateurs/demodulateurs BPSK, GMSK et AFSK independants de GNU Radio,
en NumPy pur. Le canal etant simule sans decalage temporel fractionnaire,
la demodulation reste synchrone avec l'emission (pas de recouvrement
d'horloge necessaire) -- volontairement simplifie pour un outil web rapide
et previsible."""
from __future__ import annotations

import numpy as np

MODULATIONS = ("bpsk", "gmsk", "afsk")


def bytes_to_bits(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, dtype=np.uint8)
    return np.unpackbits(arr, bitorder="big")


def bits_to_bytes(bits: np.ndarray) -> bytes:
    n = len(bits)
    pad = (-n) % 8
    if pad:
        bits = np.concatenate([bits, np.zeros(pad, dtype=np.uint8)])
    return np.packbits(bits, bitorder="big").tobytes()


def preamble_bits(n_bytes: int = 8) -> np.ndarray:
    return bytes_to_bits(bytes([0x55]) * n_bytes)


def _gaussian_taps(bt: float, sps: int, span: int = 4) -> np.ndarray:
    n = span * sps
    t = (np.arange(n + 1) - n / 2) / sps
    sigma = np.sqrt(np.log(2)) / (2 * np.pi * bt)
    h = np.exp(-0.5 * (t / sigma) ** 2)
    return h / h.sum()


def modulate_bpsk(bits: np.ndarray, sps: int) -> np.ndarray:
    nrz = 2.0 * bits.astype(np.float64) - 1.0
    return np.repeat(nrz, sps).astype(np.complex128)


def demodulate_bpsk(iq: np.ndarray, sps: int) -> np.ndarray:
    n_symbols = len(iq) // sps
    trimmed = iq[: n_symbols * sps].reshape(n_symbols, sps)
    symbol_vals = trimmed.mean(axis=1).real
    return (symbol_vals > 0).astype(np.uint8)


def modulate_gmsk(bits: np.ndarray, sps: int, bt: float = 0.35, mod_index: float = 0.5) -> np.ndarray:
    nrz = 2.0 * bits.astype(np.float64) - 1.0
    upsampled = np.repeat(nrz, sps)
    taps = _gaussian_taps(bt, sps)
    shaped = np.convolve(upsampled, taps, mode="same")
    freq = shaped * (mod_index * np.pi / sps)
    phase = np.cumsum(freq)
    return np.exp(1j * phase)


def demodulate_gmsk(iq: np.ndarray, sps: int) -> np.ndarray:
    inst_freq = np.angle(iq[1:] * np.conj(iq[:-1]))
    n_symbols = len(inst_freq) // sps
    trimmed = inst_freq[: n_symbols * sps].reshape(n_symbols, sps)
    symbol_freq = trimmed.mean(axis=1)
    return (symbol_freq > 0).astype(np.uint8)


def modulate_afsk(bits: np.ndarray, sps: int, symbol_rate: float, deviation_hz: float = 2400.0) -> np.ndarray:
    sample_rate = sps * symbol_rate
    nrz = 2.0 * bits.astype(np.float64) - 1.0
    upsampled = np.repeat(nrz, sps)
    # legere Gaussienne (bt large) pour eviter des sauts de phase trop brutaux
    taps = _gaussian_taps(bt=0.6, sps=sps, span=2)
    shaped = np.convolve(upsampled, taps, mode="same")
    freq = shaped * (2 * np.pi * deviation_hz / sample_rate)
    phase = np.cumsum(freq)
    return np.exp(1j * phase)


def demodulate_afsk(iq: np.ndarray, sps: int) -> np.ndarray:
    return demodulate_gmsk(iq, sps)  # meme principe : discriminateur FM + integrate & dump


def modulate(kind: str, bits: np.ndarray, sps: int, symbol_rate: float) -> np.ndarray:
    if kind == "bpsk":
        return modulate_bpsk(bits, sps)
    if kind == "gmsk":
        return modulate_gmsk(bits, sps)
    if kind == "afsk":
        return modulate_afsk(bits, sps, symbol_rate)
    raise ValueError(f"Modulation inconnue: {kind}")


def demodulate(kind: str, iq: np.ndarray, sps: int) -> np.ndarray:
    if kind == "bpsk":
        return demodulate_bpsk(iq, sps)
    if kind == "gmsk":
        return demodulate_gmsk(iq, sps)
    if kind == "afsk":
        return demodulate_afsk(iq, sps)
    raise ValueError(f"Modulation inconnue: {kind}")
