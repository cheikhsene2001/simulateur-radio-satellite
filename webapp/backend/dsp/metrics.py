"""Calcul des metriques de performance : BER et PER."""
from __future__ import annotations

import numpy as np


def compute_ber(tx_bits: np.ndarray, rx_bits: np.ndarray) -> dict:
    n = min(len(tx_bits), len(rx_bits))
    if n == 0:
        return {"ber": 1.0, "errors": 0, "bits_compared": 0}
    errors = int(np.count_nonzero(tx_bits[:n] != rx_bits[:n]))
    return {"ber": errors / n, "errors": errors, "bits_compared": n}
