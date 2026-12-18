"""Industry data from Aswath Damodaran's public datasets (NYU Stern), used by the Nasdaq-100 DCF.

    https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html

Damodaran updates the U.S. industry files every January (about 6,000 listed U.S. firms grouped into ~95
industries) and the implied equity risk premium every month. Files are cached under data/raw/damodaran/
and re-downloaded at most once a week; if the site cannot be reached, the cached copy is used.

What is used:
  betas.xls     unlevered beta corrected for cash, average D/E, effective tax rate (bottom-up beta)
  margin.xls    pre-tax unadjusted operating margin (EBIT / sales)
  histgr.xls    expected revenue growth next 2 and 5 years (industry consensus), 5-year revenue CAGR
  capex.xls     sales / invested capital (reinvestment efficiency)
  fundgrEB.xls  return on capital, reinvestment rate
  wacc.xls      industry cost of equity, cost of debt, cost of capital (for comparison)
  ERPbymonth.xlsx   implied equity risk premium for the S&P 500, monthly
  ratings.html  interest coverage -> synthetic rating -> default spread (large non-financial firms)
"""
from __future__ import annotations

import io
import re
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "raw" / "damodaran"
DIR.mkdir(parents=True, exist_ok=True)
BASE = "https://pages.stern.nyu.edu/~adamodar"
FILES = {
    "betas": f"{BASE}/pc/datasets/betas.xls",
    "margin": f"{BASE}/pc/datasets/margin.xls",
    "histgr": f"{BASE}/pc/datasets/histgr.xls",
    "capex": f"{BASE}/pc/datasets/capex.xls",
    "fundgrEB": f"{BASE}/pc/datasets/fundgrEB.xls",
    "wacc": f"{BASE}/pc/datasets/wacc.xls",
    "ERPbymonth": f"{BASE}/pc/implprem/ERPbymonth.xlsx",
    "ratings": f"{BASE}/New_Home_Page/datafile/ratings.html",
    "ctryprem": f"{BASE}/pc/datasets/ctryprem.xlsx",
}
MAX_AGE_DAYS = 7
HEADERS = {"User-Agent": "Mozilla/5.0 (educational dashboard data pipeline)"}

# Fallback synthetic-rating table (Damodaran, January 2026, large non-financial firms) if ratings.html is unreadable.
FALLBACK_RATINGS = [(-1e9, 0.2, "D2/D", 0.19), (0.2, 0.65, "C2/C", 0.16), (0.65, 0.8, "Ca2/CC", 0.1261),
                    (0.8, 1.25, "Caa/CCC", 0.0885), (1.25, 1.5, "B3/B-", 0.0509), (1.5, 1.75, "B2/B", 0.0321),
                    (1.75, 2.0, "B1/B+", 0.0275), (2.0, 2.25, "Ba2/BB", 0.0184), (2.25, 2.5, "Ba1/BB+", 0.0138),
                    (2.5, 3.0, "Baa2/BBB", 0.0111), (3.0, 4.25, "A3/A-", 0.0089), (4.25, 5.5, "A2/A", 0.0078),
                    (5.5, 6.5, "A1/A+", 0.0070), (6.5, 8.5, "Aa2/AA", 0.0055), (8.5, 1e9, "Aaa/AAA", 0.0040)]


def _log(msg: str) -> None:
    print(msg, flush=True)


def _fetch(name: str) -> Path:
    url = FILES[name]
    path = DIR / Path(url).name
    if path.exists() and (time.time() - path.stat().st_mtime) < MAX_AGE_DAYS * 86400:
        return path
    try:
        r = requests.get(url, headers=HEADERS, timeout=(10, 60))
        r.raise_for_status()
        if len(r.content) < 2000:
            raise RuntimeError("file too small")
        path.write_bytes(r.content)
        _log(f"  Damodaran {path.name}: downloaded")
    except Exception as e:
        if not path.exists():
            raise RuntimeError(f"Damodaran {name}: download failed ({e}) and no cached copy") from e
        _log(f"  Damodaran {path.name}: DOWNLOAD FAILED ({type(e).__name__}); using cached copy")
    return path


def _industry_sheet(name: str) -> pd.DataFrame:
    """'Industry Averages' sheet with the header row found automatically, indexed by industry name."""
    path = _fetch(name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = pd.read_excel(path, sheet_name="Industry Averages", header=None)
    hdr = next(i for i in range(40) if raw.iloc[i].astype(str).str.strip().eq("Industry Name").any())
    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    df = df[df["Industry Name"].notna()]
    df["Industry Name"] = df["Industry Name"].astype(str).str.strip()
    return df.set_index("Industry Name")


def _col(df: pd.DataFrame, pattern: str) -> pd.Series:
    cols = [c for c in df.columns if re.search(pattern, c, re.I)]
    if not cols:
        raise KeyError(f"no column matching {pattern!r}")
    return pd.to_numeric(df[cols[0]], errors="coerce")


def industries() -> pd.DataFrame:
    """One row per Damodaran industry with the fields the DCF uses (decimals, not percents)."""
    b, m, g, c, f, w = (_industry_sheet(n) for n in ("betas", "margin", "histgr", "capex", "fundgrEB", "wacc"))
    out = pd.DataFrame(index=b.index)
    out["n_firms"] = _col(b, r"^Number of firms")
    out["beta_levered"] = _col(b, r"^Beta")
    out["de_ratio"] = _col(b, r"^D/E")
    out["tax_rate"] = _col(b, r"^Effective Tax")
    out["beta_unlevered"] = _col(b, r"^Unlevered beta$")
    out["beta_unlevered_cash"] = _col(b, r"corrected for cash")
    out["op_margin"] = _col(m, r"^Pre-tax Unadjusted Operating Margin").reindex(out.index)
    out["gross_margin"] = _col(m, r"^Gross Margin").reindex(out.index)
    out["sbc_sales"] = _col(m, r"Stock-Based Compensation").reindex(out.index)
    out["rd_sales"] = _col(m, r"^R&D/Sales").reindex(out.index)
    out["rev_cagr_5y"] = _col(g, r"CAGR in Revenues").reindex(out.index)
    out["rev_growth_next2"] = _col(g, r"Expected Growth in Revenues - Next 2").reindex(out.index)
    out["rev_growth_next5"] = _col(g, r"Expected Growth in Revenues - Next 5").reindex(out.index)
    out["sales_to_capital"] = _col(c, r"Sales/ ?Invested Capital").reindex(out.index)
    out["roc"] = _col(f, r"^ROC").reindex(out.index)
    out["reinvestment_rate"] = _col(f, r"^Reinvestment Rate").reindex(out.index)
    out["cost_of_equity"] = _col(w, r"^Cost of Equity").reindex(out.index)
    out["cost_of_debt"] = _col(w, r"^Cost of Debt").reindex(out.index)
    out["cost_of_capital"] = _col(w, r"^Cost of Capital$").reindex(out.index)
    return out


def implied_erp() -> dict:
    """Latest implied ERP. Damodaran's headline measure (trailing-12-month cash yield with sustainable payout)."""
    path = _fetch("ERPbymonth")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = pd.read_excel(path, sheet_name="Historical ERP", header=0)
    raw.columns = [str(c).strip() for c in raw.columns]
    date_col = raw.columns[0]
    pref = [c for c in raw.columns if re.search(r"ERP \(T12 ?m with sustainable", c, re.I)]
    alt = [c for c in raw.columns if re.fullmatch(r"ERP \(T12m\)", c)]
    for col in pref + alt:
        s = pd.to_numeric(raw[col], errors="coerce")
        ok = s.notna() & pd.to_datetime(raw[date_col], errors="coerce").notna()
        if ok.any():
            i = s[ok].index[-1]
            return {"erp": float(s[i]), "as_of": pd.Timestamp(raw.at[i, date_col]).strftime("%Y-%m-%d"), "measure": col}
    raise RuntimeError("implied ERP not found")


def country_premiums() -> dict[str, float]:
    """Country risk premium (rating-based, scaled for equity volatility) by country, from Damodaran's ctryprem.xlsx.
    Returns {country: crp}; the U.S. value is included so callers can measure the extra premium over the U.S."""
    try:
        path = _fetch("ctryprem")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            d = pd.read_excel(path, sheet_name="ERPs by country", header=None)
        hdr = d.index[d[0].astype(str).str.strip().eq("Country")][0]
        cols = [str(c) for c in d.iloc[hdr]]
        j = next(i for i, c in enumerate(cols) if re.search(r"country risk premium", c, re.I))
        out = {}
        for _, r in d.iloc[hdr + 1:].iterrows():
            v = pd.to_numeric(r.iloc[j], errors="coerce")
            if isinstance(r.iloc[0], str) and pd.notna(v):
                out[r.iloc[0].strip()] = float(v)
        if "United States" not in out:
            raise RuntimeError("no U.S. row")
        return out
    except Exception as e:  # noqa: BLE001
        _log(f"  Damodaran country premiums unavailable ({type(e).__name__}: {e}); no country adjustment")
        return {"United States": 0.0}


def implied_erp_history() -> pd.Series:
    """Monthly implied ERP (same measure as implied_erp), indexed by date, for point-in-time valuations."""
    path = _fetch("ERPbymonth")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = pd.read_excel(path, sheet_name="Historical ERP", header=0)
    raw.columns = [str(c).strip() for c in raw.columns]
    dates = pd.to_datetime(raw[raw.columns[0]], errors="coerce")
    pref = [c for c in raw.columns if re.search(r"ERP \(T12 ?m with sustainable", c, re.I)]
    alt = [c for c in raw.columns if re.fullmatch(r"ERP \(T12m\)", c)]
    for col in pref + alt:
        s = pd.Series(pd.to_numeric(raw[col], errors="coerce").values, index=dates)
        s = s[s.index.notna() & s.notna()].sort_index()
        if len(s):
            return s
    return pd.Series(dtype=float)


def rating_table() -> list[tuple[float, float, str, float]]:
    """(coverage low, coverage high, rating, default spread) for large non-financial firms."""
    try:
        path = _fetch("ratings")
        t = pd.read_html(io.StringIO(path.read_text(encoding="utf-8", errors="ignore")))[0]
        rows = []
        for _, r in t.iterrows():
            lo, hi, rat, spr = r.iloc[0], r.iloc[1], r.iloc[2], r.iloc[3]
            try:
                lo, hi = float(lo), float(hi)
                spr = float(str(spr).replace("%", "")) / 100
            except (TypeError, ValueError):
                continue
            if isinstance(rat, str) and "/" in rat:
                rows.append((lo, hi, rat.strip(), spr))
            if len(rows) == 15:      # first block = large non-financial firms
                break
        if len(rows) >= 10:
            return rows
    except Exception as e:  # noqa: BLE001
        _log(f"  Damodaran ratings table unreadable ({type(e).__name__}); using built-in January 2026 table")
    return FALLBACK_RATINGS


def synthetic_rating(coverage: float, table) -> tuple[str, float]:
    if coverage is None or not np.isfinite(coverage):
        return table[-1][2], table[-1][3]
    for lo, hi, rat, spr in table:
        if lo < coverage <= hi or (coverage <= lo and lo == table[0][0]):
            return rat, spr
    return (table[-1][2], table[-1][3]) if coverage > table[-1][0] else (table[0][2], table[0][3])
