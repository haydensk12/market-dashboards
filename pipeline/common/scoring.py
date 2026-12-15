"""Shared 0-100 scoring math (the same formulas as the Scoring sheet in Project Work.xlsx).

Step 1  deviation  = value - moving average                 (MA window, per indicator)
Step 2  std        = sample std dev of the deviation         (std window, 3 years by default;
                                                              starts once `std_min` deviations exist)
        z          = deviation / std
Step 3  Score from the indicator's OWN history of z (historical percentile, no look-ahead):
          F(z_t) = share of all z values up to and including day t that are <= z_t
          High = Fear        -> 100 * (1 - F(z))      (higher than usual = fear)
          High = Confidence  -> 100 * F(z)
          Two-sided          -> 100 * (1 - G(|z|))    G = same idea on |z|: unusual either way = fear
        Until an indicator has `pct_min` z values, the score falls back to the normal curve
        (100 * Phi(-z) etc., z capped at +/- cap) and is labeled "normal (warming up)".
"""
from __future__ import annotations

from bisect import bisect_right, insort
from math import erf, sqrt

import numpy as np
import pandas as pd

HIGH_FEAR = "High = Fear"
HIGH_CONF = "High = Confidence"
TWO_SIDED = "Two-sided"

RATING_BANDS = [(0, "Extreme Fear"), (25, "Fear"), (45, "Neutral"), (55, "Confidence"), (75, "Extreme Confidence")]

_phi = np.vectorize(lambda x: 0.5 * (1.0 + erf(x / sqrt(2.0))) if np.isfinite(x) else np.nan, otypes=[float])


def rolling_stats(series: pd.Series, ma_window: int, std_window: int | None = None, std_min: int | None = None) -> pd.DataFrame:
    """Moving average, deviation, std of deviation and z for every observation."""
    std_window = std_window or ma_window
    std_min = min(std_min or std_window, std_window)
    s = series.dropna().astype(float)
    ma = s.rolling(ma_window, min_periods=ma_window).mean()
    dev = s - ma
    std = dev.rolling(std_window, min_periods=std_min).std(ddof=1)
    z = dev / std
    return pd.DataFrame({"value": s, "ma": ma, "dev": dev, "std": std, "z": z})


def normal_score(z, direction: str, cap: float = 3.0):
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


# Backwards-compatible name
score_from_z = normal_score


TIE_TOL = 1e-9  # same tolerance as the workbook formulas, so float noise never shifts a rank


def expanding_percentile(x: pd.Series) -> tuple[pd.Series, pd.Series]:
    """F_t = share of x_1..x_t that are <= x_t (includes today), and the count n_t. No look-ahead."""
    vals = x.dropna()
    seen: list[float] = []
    F = np.empty(len(vals))
    n = np.empty(len(vals))
    for i, v in enumerate(vals.values):
        insort(seen, v)
        F[i] = bisect_right(seen, v + TIE_TOL) / len(seen)
        n[i] = len(seen)
    return pd.Series(F, index=vals.index), pd.Series(n, index=vals.index)


def percentile_scores(z: pd.Series, direction: str, cap: float = 3.0, pct_min: int = 252) -> pd.DataFrame:
    """Score history for one indicator. Columns: score, F (percentile used), n (history size), method."""
    z = z.dropna()
    basis = z.abs() if direction == TWO_SIDED else z
    F, n = expanding_percentile(basis)
    if direction == HIGH_CONF:
        pct = 100.0 * F
    else:  # High = Fear and Two-sided: higher (or more unusual) = lower score
        pct = 100.0 * (1.0 - F)
    fallback = normal_score(z, direction, cap)
    use_pct = n >= pct_min
    score = pct.where(use_pct, fallback)
    method = pd.Series(np.where(use_pct, "percentile", "normal (warming up)"), index=z.index)
    return pd.DataFrame({"score": score, "F": F, "n": n, "method": method})


def rating(score) -> str | None:
    if score is None or not np.isfinite(score):
        return None
    label = RATING_BANDS[0][1]
    for lower, name in RATING_BANDS:
        if score >= lower:
            label = name
    return label
