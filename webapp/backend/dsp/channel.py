"""Simulation du canal spatial : bruit AWGN, effet Doppler, fading multi-trajets."""
from __future__ import annotations

import numpy as np


def add_awgn(iq: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    if snr_db >= 60:
        return iq
    signal_power = float(np.mean(np.abs(iq) ** 2)) or 1.0
    noise_power = signal_power / (10 ** (snr_db / 10))
    noise = (rng.standard_normal(len(iq)) + 1j * rng.standard_normal(len(iq)))
    noise *= np.sqrt(noise_power / 2)
    return iq + noise


def add_doppler(iq: np.ndarray, freq_offset_hz: float, sample_rate: float) -> np.ndarray:
    if freq_offset_hz == 0:
        return iq
    n = np.arange(len(iq))
    return iq * np.exp(1j * 2 * np.pi * freq_offset_hz * n / sample_rate)


def add_fading(iq: np.ndarray, fading_gain: float, delay_samples: int = 3) -> np.ndarray:
    if fading_gain <= 0:
        return iq
    delayed = np.concatenate([np.zeros(delay_samples, dtype=iq.dtype), iq[:-delay_samples]])
    out = iq + fading_gain * delayed
    # renormalise pour eviter de changer la puissance moyenne du signal
    return out / np.sqrt(1 + fading_gain ** 2)


def apply_channel(
    iq: np.ndarray,
    sample_rate: float,
    snr_db: float,
    doppler_hz: float = 0.0,
    fading_gain: float = 0.0,
    seed: int | None = 42,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = add_doppler(iq, doppler_hz, sample_rate)
    out = add_fading(out, fading_gain)
    out = add_awgn(out, snr_db, rng)
    return out
