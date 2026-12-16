"""Equity-implied credit risk (CreditGrades structural model).

Why this model: free bond prices for individual companies are not available, but every listed company has a
stock price and a balance sheet. Structural models turn those into a default probability and the credit spread
that risk implies. Plain Merton gives near-zero spreads for investment-grade firms; CreditGrades (RiskMetrics,
JP Morgan, Goldman Sachs and Deutsche Bank, 2002) adds uncertainty about where the default barrier sits, which
produces realistic short-dated spreads. It was calibrated to credit-default-swap spreads.

Reference: Finger, C. et al. (2002), "CreditGrades Technical Document", RiskMetrics Group.

Inputs (per company, per day)
  S      stock price (traded price, not total return)
  sigS   annualized equity volatility
  D      debt per share (financial debt plus lease liabilities, from SEC filings)
  r      risk-free rate (5-year Treasury), t horizon in years (5)
  Lbar   mean recovery on the default barrier (0.5), lam its uncertainty (0.3), R recovery on the debt (0.5)

Outputs
  spread_bp           model-implied credit spread over Treasuries for maturity t, in basis points
  distance_to_default number of asset-volatility units between asset value and the default barrier
"""
from __future__ import annotations

from math import erf, sqrt

import numpy as np

_erf = np.vectorize(erf, otypes=[float])


def _Phi(x):
    x = np.asarray(x, dtype=float)
    out = 0.5 * (1.0 + _erf(np.nan_to_num(x, nan=0.0) / sqrt(2.0)))
    return np.where(np.isfinite(x), out, np.nan)


DEFAULTS = {"Lbar": 0.5, "lam": 0.3, "R": 0.5, "t": 5.0}
MAX_SPREAD_BP = 5000.0


def creditgrades(S, sigS, D, r, t=5.0, Lbar=0.5, lam=0.3, R=0.5):
    """Vectorized CreditGrades spread (bp) and distance to default. Arrays broadcast together."""
    S, sigS, D, r = (np.asarray(a, dtype=float) for a in (S, sigS, D, r))
    D = np.maximum(D, 1e-6)                      # firms with ~no debt: spread goes to ~0
    r = np.maximum(r, 0.0005)                    # the formula needs r > 0
    LD = Lbar * D
    sig = sigS * S / (S + LD)                    # asset volatility
    lnd = np.log((S + LD) / LD) + lam ** 2       # ln d
    lnd = np.minimum(lnd, 60.0)

    def survival(u):
        A = np.sqrt(sig ** 2 * u + lam ** 2)
        return _Phi(-A / 2 + lnd / A) - np.exp(lnd) * _Phi(-A / 2 - lnd / A)

    xi = lam ** 2 / sig ** 2
    z = np.sqrt(0.25 + 2 * r / sig ** 2)

    def G(u):
        su = sig * np.sqrt(u)
        a = -lnd / su
        # d^(z+1/2) * Phi(a - z su) + d^(-z+1/2) * Phi(a + z su), computed in logs where the power is large
        t1 = np.exp(np.minimum((z + 0.5) * lnd, 700)) * _Phi(a - z * su)
        t2 = np.exp((-z + 0.5) * lnd) * _Phi(a + z * su)
        return t1 + t2

    P0, Pt = survival(0.0), survival(t)
    with np.errstate(over="ignore", invalid="ignore"):   # huge xi on near-riskless firms: den<=0 -> NaN -> handled below
        H = np.exp(np.minimum(r * xi, 700)) * (G(t + xi) - G(xi))
    num = 1 - P0 + H
    den = P0 - Pt * np.exp(-r * t) - H
    with np.errstate(divide="ignore", invalid="ignore"):
        spread = r * (1 - R) * num / den
    spread_bp = np.clip(np.where(den > 0, spread, np.nan) * 1e4, 0.0, MAX_SPREAD_BP)
    dd = (lnd - lam ** 2) / sig
    return spread_bp, dd
