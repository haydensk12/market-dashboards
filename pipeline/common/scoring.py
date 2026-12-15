"""Shared 0-100 scoring math (same formulas as the Scoring sheet in Project Work.xlsx).

    deviation = value - moving average            (window = N observations)
    std       = sample std dev of deviation over the same N observations
    z         = deviation / std, capped at +/- cap
    High = Fear        -> 100 * Phi(-z)
    High = Confidence  -> 100 * Phi(z)
    Two-sided          -> 200 * (1 - Phi(|z|))
"""
from __future__ import annotations

from math import erf, sqrt

import numpy as np
import pandas as pd

HIGH_FEAR = "High = Fear"
HIGH_CONF = "High = Confidence"
TWO_SIDED = "Two-sided"

RATING_BANDS = [(0, "Extreme Fear"), (25, "Fear"), (45, "Neutral"), (55, "Confidence"), (75, "Extreme Confidence")]

_phi = np.vectorize(lambda x: 0.5 * (1.0 + erf(x / sqrt(2.0))) if np.isfinite(x) else np.nan, otypes=[float])


def rolling_stats(series: pd.Series, window: int) -> pd.DataFrame:
    s = series.dropna().astype(float)
    ma = s.rolling(window, min_periods=window).mean()
    dev = s - ma
    std = dev.rolling(window, min_periods=window).std(ddof=1)
    return pd.DataFrame({"value": s, "ma": ma, "dev": dev, "std": std, "z": dev / std})


def score_from_z(z, direction: str, cap: float = 3.0):
    zc = np.clip(np.asarray(z, dtype=float), -cap, cap)
    if direction == HIGH_FEAR:
        out = 100.0 * _phi(-zc)
    elif direction == HIGH_CONF:
        out = 100.0 * _phi(zc)
    elif direction == TWO_SIDED:
        out = 200.0 * (1.0 - _phi(np.abs(zc)))
    else:
        raise ValueError(f"Unknown direction: {direction!r}")
    if isinstance(z, pd.Series):
        return pd.Series(out, index=z.index)
    return float(out) if np.ndim(out) == 0 else out


def rating(score) -> str | None:
    if score is None or not np.isfinite(score):
        return None
    label = RATING_BANDS[0][1]
    for lower, name in RATING_BANDS:
        if score >= lower:
            label = name
    return label
