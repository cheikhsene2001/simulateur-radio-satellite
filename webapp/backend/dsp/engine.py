"""Moteur de simulation bout-en-bout : trame AX.25 -> modulation -> canal ->
demodulation -> decodage. Utilise par l'API et par les scripts de mesure
BER/PER (Monte Carlo)."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import ax25, channel, modulation


@dataclass
class SimulationResult:
    tx_bits: np.ndarray
    rx_bits: np.ndarray
    tx_iq: np.ndarray
    rx_iq: np.ndarray
    tx_frame: bytes
    frames: list
    ber: float
    errors: int
    bits_compared: int
    crc_ok: bool
    sample_rate: float
    symbol_rate: float
    sps: int


def run_simulation(
    dest: str,
    src: str,
    message: str,
    modulation_kind: str,
    snr_db: float,
    doppler_hz: float = 0.0,
    fading_gain: float = 0.0,
    symbol_rate: float = 9600.0,
    sps: int = 8,
    preamble_bytes: int = 8,
    seed: int | None = 42,
) -> SimulationResult:
    sample_rate = symbol_rate * sps

    frame = ax25.build_frame(dest, src, message)
    frame_bits = modulation.bytes_to_bits(frame)
    tx_bits = np.concatenate([modulation.preamble_bits(preamble_bytes), frame_bits])

    tx_iq = modulation.modulate(modulation_kind, tx_bits, sps, symbol_rate)
    rx_iq = channel.apply_channel(
        tx_iq, sample_rate, snr_db=snr_db, doppler_hz=doppler_hz,
        fading_gain=fading_gain, seed=seed,
    )
    rx_bits = modulation.demodulate(modulation_kind, rx_iq, sps)

    metrics = _compute_ber(tx_bits, rx_bits)

    rx_bytes = modulation.bits_to_bytes(rx_bits[len(modulation.preamble_bits(preamble_bytes)):])
    frames = ax25.find_and_decode_frames(rx_bytes)
    crc_ok = any(f.crc_ok for f in frames)

    return SimulationResult(
        tx_bits=tx_bits, rx_bits=rx_bits, tx_iq=tx_iq, rx_iq=rx_iq,
        tx_frame=frame, frames=frames, ber=metrics["ber"], errors=metrics["errors"],
        bits_compared=metrics["bits_compared"], crc_ok=crc_ok,
        sample_rate=sample_rate, symbol_rate=symbol_rate, sps=sps,
    )


def _compute_ber(tx_bits: np.ndarray, rx_bits: np.ndarray) -> dict:
    from .metrics import compute_ber
    return compute_ber(tx_bits, rx_bits)


def run_monte_carlo(
    dest: str, src: str, message: str, modulation_kind: str,
    snr_values: list[float], trials: int = 20,
    doppler_hz: float = 0.0, fading_gain: float = 0.0,
    symbol_rate: float = 9600.0, sps: int = 8,
) -> list[dict]:
    """Balayage BER/PER vs SNR par repetitions independantes (seeds differentes)."""
    results = []
    for snr_db in snr_values:
        bers = []
        frame_errors = 0
        for trial in range(trials):
            res = run_simulation(
                dest, src, message, modulation_kind, snr_db,
                doppler_hz=doppler_hz, fading_gain=fading_gain,
                symbol_rate=symbol_rate, sps=sps, seed=trial,
            )
            bers.append(res.ber)
            if not res.crc_ok:
                frame_errors += 1
        results.append({
            "snr_db": snr_db,
            "ber_mean": float(np.mean(bers)),
            "per": frame_errors / trials,
            "trials": trials,
        })
    return results
