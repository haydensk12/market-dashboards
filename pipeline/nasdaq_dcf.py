"""Nasdaq-100 DCF valuations: daily pipeline.

    py pipeline/nasdaq_dcf.py              (skips weekends)
    py pipeline/nasdaq_dcf.py --force
    py pipeline/nasdaq_dcf.py --no-excel   (GitHub Actions: read the workbook, don't write it)
    py pipeline/nasdaq_dcf.py --only AAPL,MSFT   (quick test on a few companies)

For every Nasdaq-100 company, a two-stage free-cash-flow-to-the-firm (FCFF) DCF in the style of Aswath Damodaran:

  1. Base year: trailing-12-month revenue, operating income (EBIT), taxes, reinvestment from SEC filings (XBRL).
  2. Revenue grows at a blended rate for 5 years (recent growth, 3-year history, industry consensus), then fades
     linearly to the terminal growth rate by year 10. Operating margin moves from today's level to a target
     (company history blended with its industry). Reinvestment = new revenue / sales-to-capital ratio.
  3. Cost of capital: risk-free rate (10-year Treasury) + bottom-up beta (industry unlevered beta relevered at the
     company's market debt/equity) x implied equity risk premium; pre-tax cost of debt = risk-free + default spread
     from a synthetic rating (interest coverage); weights at market value of equity and book debt.
     In years 6-10 the cost of capital drifts to a stable-company level (beta pulled toward 1).
  4. Terminal value = FCFF in year 11 / (WACC - g), where FCFF = NOPAT x (1 - g / ROIC); ROIC capped near the
     industry's return on capital.
  5. Equity = enterprise value - debt (incl. finance leases) - minority interests + cash and short-term investments,
     divided by diluted shares (converted to the traded share for ADRs).

Inputs and overrides live in Project Work.xlsx (sheets DCF Inputs and DCF Universe). Outputs: DCF Results and
DCF Model sheets, site/data/nasdaq_dcf.js (summary) and site/data/dcf/<TICKER>.json (full model per company).
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import damodaran, sec  # noqa: E402
from common import sec_fin as sf  # noqa: E402
from common import sources as src  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "Project Work.xlsx"
RAW = ROOT / "data" / "raw"
OUT_JS = ROOT / "site" / "data" / "nasdaq_dcf.js"
OUT_JSON = ROOT / "site" / "data" / "nasdaq_dcf.json"
DETAIL_DIR = ROOT / "site" / "data" / "dcf"
DETAIL_DIR.mkdir(parents=True, exist_ok=True)
WIKI_LIST = "https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies"
UA = {"User-Agent": "Mozilla/5.0 (educational dashboard data pipeline)"}

# ----------------------------------------------------------------------------- defaults
DEFAULT_PARAMS = [  # label, key, value, note
    ("Terminal growth cap", "g_cap", 0.03, "Terminal growth = min(10-year Treasury yield, this cap). No company outgrows the economy forever."),
    ("Equity risk premium override", "erp_override", None, "Blank = Damodaran's implied ERP for the S&P 500 (updated monthly)."),
    ("Risk-free rate override", "rf_override", None, "Blank = latest 10-year Treasury yield (FRED DGS10)."),
    ("Marginal tax rate", "tax_marginal", 0.25, "U.S. federal 21% + average state tax. Used for the terminal years, debt tax shield and relevering beta."),
    ("High-growth years", "high_years", 5, "Years at the starting growth rate before it fades."),
    ("Forecast years", "years", 10, "Growth fades linearly to the terminal rate by the last forecast year."),
    ("Growth weight: last 12 months", "w_recent", 0.4, "Weights for the starting revenue growth rate (re-normalised if one is missing)."),
    ("Growth weight: 3-year history", "w_hist", 0.3, ""),
    ("Growth weight: industry consensus", "w_ind", 0.3, "Damodaran: expected industry revenue growth, next 5 years (analyst consensus)."),
    ("Industry growth cap", "g_ind_cap", 0.15, "Damodaran's industry consensus is an average of analyst estimates and can be skewed by a few firms (biotech shows 51%); kept between 0% and this cap."),
    ("Starting growth floor", "g_floor", -0.05, ""),
    ("Starting growth cap", "g_ceiling", 0.30, "Caps very fast recent growth; few companies sustain >30% for five years."),
    ("Target margin weight on company", "w_margin", 0.75, "Year-10 operating margin = this x company margin (average of the last 12 months and the median of the last 3 fiscal years) + rest x industry margin."),
    ("Sales-to-capital weight on company", "w_s2c", 0.5, "Blend of the company's 3-year ratio and its industry's."),
    ("Stable beta cap", "beta_st_hi", 1.0, "In years 6-10 beta drifts down to this cap if it is above it (mature companies look more like the market); low betas are kept."),
    ("Terminal ROIC cap", "roic_cap", 0.30, "Terminal return on new capital = industry return on capital, floored at the stable WACC and capped here."),
    ("Regression beta weight", "w_regbeta", 0.0, "0 = pure bottom-up (industry) beta. 1 = 2-year weekly regression beta vs the S&P 500."),
]
P_KEYS = [p[1] for p in DEFAULT_PARAMS]

# Damodaran industry (default) and ordinary shares per traded share (ADRs). Editable in the DCF Universe sheet.
INDUSTRY = {
    "ADBE": "Software (System & Application)", "AMD": "Semiconductor", "ABNB": "Software (Internet)",
    "ALNY": "Drugs (Biotechnology)", "GOOGL": "Software (System & Application)", "GOOG": "Software (System & Application)",
    "AMZN": "Retail (General)", "AEP": "Utility (General)", "AMGN": "Drugs (Biotechnology)", "ADI": "Semiconductor",
    "AAPL": "Computers/Peripherals", "AMAT": "Semiconductor Equip", "APP": "Software (System & Application)",
    "ARM": "Semiconductor", "ASML": "Semiconductor Equip", "ALAB": "Semiconductor",
    "ADSK": "Software (System & Application)", "ADP": "Business & Consumer Services", "AXON": "Aerospace/Defense",
    "BKR": "Oilfield Svcs/Equip.", "BKNG": "Software (Internet)", "AVGO": "Semiconductor",
    "CDNS": "Software (System & Application)", "CTAS": "Business & Consumer Services", "CSCO": "Telecom. Equipment",
    "CCEP": "Beverage (Soft)", "CMCSA": "Cable TV", "CEG": "Power", "CPRT": "Business & Consumer Services",
    "CRWV": "Computer Services", "COST": "Retail (General)", "CRWD": "Software (System & Application)",
    "CSX": "Transportation (Railroads)", "DDOG": "Software (System & Application)", "DXCM": "Healthcare Products",
    "FANG": "Oil/Gas (Production and Exploration)", "DASH": "Software (Internet)", "EXC": "Utility (General)",
    "FAST": "Retail (Distributors)", "FER": "Engineering/Construction", "FTNT": "Software (System & Application)",
    "GEHC": "Healthcare Products", "GILD": "Drugs (Biotechnology)", "HONA": "Aerospace/Defense",
    "HON": "Electrical Equipment", "IDXX": "Healthcare Products", "INTC": "Semiconductor",
    "INTU": "Software (System & Application)", "ISRG": "Healthcare Products", "KDP": "Beverage (Soft)",
    "KLAC": "Semiconductor Equip", "LRCX": "Semiconductor Equip", "LIN": "Chemical (Basic)",
    "LITE": "Telecom. Equipment", "MAR": "Hotel/Gaming", "MRVL": "Semiconductor", "MELI": "Retail (General)",
    "META": "Software (System & Application)", "MCHP": "Semiconductor", "MU": "Semiconductor",
    "MSFT": "Software (System & Application)", "MSTR": "Software (System & Application)",
    "MRNA": "Drugs (Biotechnology)", "MDLZ": "Food Processing", "MPWR": "Semiconductor", "MNST": "Beverage (Soft)",
    "NBIS": "Computer Services", "NFLX": "Entertainment", "NVDA": "Semiconductor", "NXPI": "Semiconductor",
    "ORLY": "Retail (Automotive)", "ODFL": "Trucking", "PCAR": "Auto & Truck",
    "PLTR": "Software (System & Application)", "PANW": "Software (System & Application)",
    "PAYX": "Business & Consumer Services", "PYPL": "Information Services", "PDD": "Retail (General)",
    "PEP": "Beverage (Soft)", "QCOM": "Semiconductor", "REGN": "Drugs (Biotechnology)", "RKLB": "Aerospace/Defense",
    "ROP": "Software (System & Application)", "ROST": "Retail (Special Lines)", "SNDK": "Computers/Peripherals",
    "STX": "Computers/Peripherals", "SHOP": "Software (System & Application)", "SPCX": "Aerospace/Defense",
    "SBUX": "Restaurant/Dining", "SNPS": "Software (System & Application)", "TMUS": "Telecom (Wireless)",
    "TTWO": "Software (Entertainment)", "TER": "Semiconductor Equip", "TSLA": "Auto & Truck",
    "TXN": "Semiconductor", "TRI": "Information Services", "VRTX": "Drugs (Biotechnology)",
    "WMT": "Retail (General)", "WDC": "Computers/Peripherals", "WDAY": "Software (System & Application)",
    "XEL": "Utility (General)",
}
ADR = {"PDD": 4.0}
COUNTRY = {"PDD": "China", "MELI": "Brazil", "CCEP": "United Kingdom", "FER": "Spain"}   # where most operations are
NOTES = {"GOOGL": "Mapped to Software (System & Application): Damodaran's Software (Internet) group is 29 smaller, mostly loss-making firms (3.7% margin)",
         "META": "Mapped to Software (System & Application): Damodaran's Software (Internet) group is 29 smaller, mostly loss-making firms (3.7% margin)",
         "SHOP": "Mapped to Software (System & Application): commerce software; Damodaran's Software (Internet) group is mostly loss-making",
         "AMZN": "Retail (General) understates AWS (cloud) margins and growth; consider a target-margin override",
         "PDD": "One ADS = 4 Class A ordinary shares; China country risk premium added",
         "MSTR": "Bitcoin treasury company: model value excludes the bitcoin holdings' market value"}
EXCLUDE = {"MSTR": "Value is mostly bitcoin holdings, which an operating-cash-flow DCF does not capture.",
           "FER": "Much of its value is in equity-accounted stakes (407 ETR toll road, airports) that are not in consolidated operating income."}
ALIAS = {"GOOG": "GOOGL"}          # same company, second share class: one model
SPECIAL_INDUSTRY = {"Utility (General)", "Utility (Water)", "Power", "Bank (Money Center)", "Banks (Regional)",
                    "Insurance (General)", "Insurance (Life)", "Insurance (Prop/Cas.)", "Reinsurance",
                    "Brokerage & Investment Banking", "Investments & Asset Management", "R.E.I.T."}
FX_SERIES = {"EUR": ("DEXUSEU", False), "GBP": ("DEXUSUK", False), "AUD": ("DEXUSAL", False), "NZD": ("DEXUSNZ", False),
             "CNY": ("DEXCHUS", True), "CAD": ("DEXCAUS", True), "JPY": ("DEXJPUS", True), "CHF": ("DEXSZUS", True),
             "DKK": ("DEXDNUS", True), "SEK": ("DEXSDUS", True), "INR": ("DEXINUS", True), "BRL": ("DEXBZUS", True),
             "KRW": ("DEXKOUS", True), "TWD": ("DEXTAUS", True), "HKD": ("DEXHKUS", True), "MXN": ("DEXMXUS", True)}


def _log(msg: str) -> None:
    print(msg, flush=True)


def _f(x, nd=4):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, nd) if math.isfinite(x) else None


def _bn(x):
    return _f(x / 1e9, 3) if x is not None and np.isfinite(x) else None


# ----------------------------------------------------------------------------- universe
def nasdaq100() -> pd.DataFrame:
    """Current constituents from Wikipedia (ticker, company, ICB industry/subsector, Wikipedia page)."""
    cache = RAW / "ndx_constituents.csv"
    try:
        from lxml import html as lh
        r = requests.get(WIKI_LIST, headers=UA, timeout=(10, 45))
        r.raise_for_status()
        doc = lh.fromstring(r.content)
        table = None
        for t in doc.xpath("//table[contains(@class,'wikitable')]"):
            head = [th.text_content().strip() for th in t.xpath(".//tr[1]/th")]
            if head and head[0].startswith("Ticker") and len(t.xpath(".//tr")) > 80:
                table = t
                break
        if table is None:
            raise RuntimeError("constituent table not found")
        rows = []
        for tr in table.xpath(".//tr")[1:]:
            tds = tr.xpath("./td")
            if len(tds) < 3:
                continue
            link = tds[1].xpath(".//a/@href")
            rows.append({"ticker": tds[0].text_content().strip().upper().replace(".", "-"),
                         "company": re.sub(r"\[.*?\]", "", tds[1].text_content()).strip(),
                         "icb_industry": re.sub(r"\[.*?\]", "", tds[3].text_content()).strip() if len(tds) > 3 else "",
                         "icb_subsector": re.sub(r"\[.*?\]", "", tds[4].text_content()).strip() if len(tds) > 4 else "",
                         "wiki": link[0].split("/wiki/")[-1] if link else ""})
        df = pd.DataFrame(rows)
        if len(df) < 90:
            raise RuntimeError(f"only {len(df)} rows")
        df.to_csv(cache, index=False, lineterminator="\n")
        _log(f"  Nasdaq-100 list: {len(df)} tickers (Wikipedia)")
        return df
    except Exception as e:  # noqa: BLE001
        if not cache.exists():
            raise
        _log(f"  Nasdaq-100 list: download failed ({type(e).__name__}); using cached list")
        return pd.read_csv(cache).fillna("")


def wiki_summaries(df: pd.DataFrame) -> dict:
    """Short company descriptions from Wikipedia's page-summary API, refreshed every 30 days."""
    path = RAW / "dcf_wiki_summaries.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    now = time.time()
    for _, r in df.iterrows():
        t, title = r["ticker"], r.get("wiki") or ""
        c = cache.get(t)
        if not title or (c and now - c.get("ts", 0) < 30 * 86400 and c.get("title") == title):
            continue
        try:
            j = requests.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}", headers=UA, timeout=(10, 30)).json()
            cache[t] = {"title": title, "extract": j.get("extract", ""), "description": j.get("description", ""),
                        "url": (j.get("content_urls") or {}).get("desktop", {}).get("page", f"https://en.wikipedia.org/wiki/{title}"),
                        "ts": now}
        except Exception as e:  # noqa: BLE001
            _log(f"  Wikipedia summary {t}: failed ({type(e).__name__})")
    path.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    return cache


# ----------------------------------------------------------------------------- workbook
def ensure_sheets(wb, ndx: pd.DataFrame) -> None:
    """Create the DCF Inputs / DCF Universe sheets on first run; add new index members, mark ones that left."""
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    title = Font(name="Arial", size=14, bold=True)
    hdr = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    hfill = PatternFill("solid", fgColor="1F3864")
    blue = Font(name="Arial", size=10, color="0000FF")
    base = Font(name="Arial", size=10)
    grey = Font(name="Arial", size=9, italic=True, color="595959")
    if "DCF Inputs" not in wb.sheetnames:
        s = wb.create_sheet("DCF Inputs")
        s["A1"] = "Nasdaq-100 DCF: Global Assumptions"; s["A1"].font = title
        s["A2"] = "Inputs in blue. The pipeline reads these every run; leave an override blank to use the live data source."
        s["A2"].font = grey
        for c, h in enumerate(["Assumption", "Value", "Notes"], 1):
            x = s.cell(row=4, column=c, value=h); x.font = hdr; x.fill = hfill
        for i, (label, key, val, note) in enumerate(DEFAULT_PARAMS):
            r = 5 + i
            s.cell(row=r, column=1, value=label).font = base
            v = s.cell(row=r, column=2, value=val); v.font = blue
            if isinstance(val, float) and abs(val) < 1.5 or key in ("erp_override", "rf_override"):
                v.number_format = "0.00%"
            s.cell(row=r, column=3, value=note).font = grey
        r0 = 5 + len(DEFAULT_PARAMS) + 2
        s.cell(row=r0, column=1, value="Live values used in the last run (written by the pipeline)").font = Font(name="Arial", size=10, bold=True)
        s.column_dimensions["A"].width = 36; s.column_dimensions["B"].width = 14; s.column_dimensions["C"].width = 100
    if "DCF Universe" not in wb.sheetnames:
        s = wb.create_sheet("DCF Universe")
        s["A1"] = "Nasdaq-100 DCF: Company Universe and Overrides"; s["A1"].font = title
        s["A2"] = ("Synced with the Nasdaq-100 every run (new members added, departures marked N). Blue cells are inputs: "
                   "leave an override blank to use the model's own estimate. Industries are Damodaran's (see the Industry list sheet).")
        s["A2"].font = grey
        cols = ["Include", "Ticker", "Company", "Damodaran industry", "ADR ratio (ordinary per traded share)",
                "Operating country (blank = United States)", "Growth yrs 1-5 override", "Target margin override", "Sales/capital override", "Unlevered beta override",
                "Exclude from top/bottom 3 (reason)", "Notes", "Status"]
        for c, h in enumerate(cols, 1):
            x = s.cell(row=4, column=c, value=h); x.font = hdr; x.fill = hfill
            x.alignment = Alignment(wrap_text=True, vertical="center")
        widths = [8, 9, 30, 32, 14, 16, 12, 12, 12, 12, 44, 60, 22]
        for i, w in enumerate(widths):
            s.column_dimensions[chr(65 + i)].width = w
        s.row_dimensions[4].height = 42
    u = wb["DCF Universe"]
    have = {}
    for r in range(5, u.max_row + 1):
        t = u.cell(row=r, column=2).value
        if t:
            have[str(t).strip().upper()] = r
    nxt = max(list(have.values()) + [4]) + 1
    members = set(ndx["ticker"])
    for _, m in ndx.iterrows():
        t = m["ticker"]
        if t in have:
            if t in EXCLUDE and not u.cell(row=have[t], column=11).value:
                u.cell(row=have[t], column=11, value=EXCLUDE[t]).font = blue
            if u.cell(row=have[t], column=13).value == "Left the index":
                u.cell(row=have[t], column=13, value="In the index")
            continue
        vals = ["Y", t, m["company"], INDUSTRY.get(t, "Total Market (without financials)"), ADR.get(t, 1.0), COUNTRY.get(t),
                None, None, None, None, EXCLUDE.get(t),
                ("Second share class: same model as GOOGL" if t in ALIAS else NOTES.get(t)), "In the index"]
        for c, v in enumerate(vals, 1):
            x = u.cell(row=nxt, column=c, value=v)
            x.font = blue if c in (1, 4, 5, 6, 7, 8, 9, 10, 11, 12) else base
            if c in (7, 8):
                x.number_format = "0.0%"
        have[t] = nxt
        nxt += 1
    for t, r in have.items():
        if t not in members and u.cell(row=r, column=13).value != "Left the index":
            u.cell(row=r, column=1, value="N"); u.cell(row=r, column=13, value="Left the index")
    # industry list for the dropdown
    if "DCF Industries" not in wb.sheetnames:
        wb.create_sheet("DCF Industries")
    dv = DataValidation(type="list", formula1=f"='DCF Industries'!$A$5:$A$120", allow_blank=True)
    u.data_validations.dataValidation = [x for x in u.data_validations.dataValidation if "D" not in str(x.sqref)[:1]]
    u.add_data_validation(dv)
    dv.add(f"D5:D{max(nxt, 6) + 40}")


def read_sheets(wb) -> tuple[dict, list[dict]]:
    s = wb["DCF Inputs"]
    params = {}
    for r in range(5, 5 + len(DEFAULT_PARAMS) + 1):
        label = s.cell(row=r, column=1).value
        for lab, key, val, _ in DEFAULT_PARAMS:
            if label == lab:
                v = s.cell(row=r, column=2).value
                params[key] = (float(v) if isinstance(v, (int, float)) else None) if key.endswith("override") else \
                    (float(v) if isinstance(v, (int, float)) else val)
    for lab, key, val, _ in DEFAULT_PARAMS:
        params.setdefault(key, val)
    params["high_years"] = int(params["high_years"]); params["years"] = int(params["years"])
    u = wb["DCF Universe"]
    rows = []
    num = lambda v: float(v) if isinstance(v, (int, float)) else None  # noqa: E731
    for r in range(5, u.max_row + 1):
        t = u.cell(row=r, column=2).value
        if not t:
            continue
        g = lambda c: u.cell(row=r, column=c).value  # noqa: E731
        rows.append({"include": str(g(1) or "").strip().upper() == "Y", "ticker": str(t).strip().upper(), "company": g(3),
                     "industry": (g(4) or "").strip(), "adr": num(g(5)) or 1.0, "country": (g(6) or "United States").strip(),
                     "o_growth": num(g(7)), "o_margin": num(g(8)), "o_s2c": num(g(9)), "o_beta": num(g(10)),
                     "exclude": g(11), "notes": g(12), "status": g(13)})
    return params, rows


# ----------------------------------------------------------------------------- market data
def prices(tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """6 years of daily closes (traded price) and adjusted closes, one bulk download; cached."""
    import yfinance as yf
    p_path, a_path = RAW / "dcf_close.csv", RAW / "dcf_adjclose.csv"
    try:
        d = yf.download(tickers + ["SPY"], period="6y", auto_adjust=False, actions=True, progress=False, threads=True, timeout=60)
        close, adj = d["Close"], d["Adj Close"]
        if "Stock Splits" in d:   # split history: SEC share counts filed before a split are in pre-split shares
            spl = d["Stock Splits"].replace(0, np.nan).dropna(how="all")
            sp_path = RAW / "dcf_splits.csv"
            if sp_path.exists():
                spl = spl.combine_first(pd.read_csv(sp_path, index_col=0, parse_dates=True))
            spl.sort_index().to_csv(sp_path, lineterminator="\n")
        now_ny = pd.Timestamp.now(tz="America/New_York")
        if now_ny.hour * 60 + now_ny.minute < 16 * 60 + 30:
            today = now_ny.tz_localize(None).normalize()
            close, adj = close[close.index < today], adj[adj.index < today]
        if close.empty:
            raise RuntimeError("empty download")
        for path, new in ((p_path, close), (a_path, adj)):
            if path.exists():
                old = pd.read_csv(path, index_col=0, parse_dates=True)
                new = new.combine_first(old)
            new.sort_index().to_csv(path, lineterminator="\n")
        close, adj = pd.read_csv(p_path, index_col=0, parse_dates=True), pd.read_csv(a_path, index_col=0, parse_dates=True)
        _log(f"  Prices: {close.shape[1]} tickers, latest {close.index.max():%Y-%m-%d}")
    except Exception as e:  # noqa: BLE001
        if not p_path.exists():
            raise
        _log(f"  Prices: download failed ({type(e).__name__}); using cache")
        close, adj = pd.read_csv(p_path, index_col=0, parse_dates=True), pd.read_csv(a_path, index_col=0, parse_dates=True)
    return close, adj


def splits() -> pd.DataFrame:
    sp_path = RAW / "dcf_splits.csv"
    return pd.read_csv(sp_path, index_col=0, parse_dates=True) if sp_path.exists() else pd.DataFrame()


def regression_beta(adj: pd.DataFrame, t: str) -> float | None:
    if t not in adj or "SPY" not in adj:
        return None
    w = adj[[t, "SPY"]].dropna().resample("W-FRI").last().pct_change().dropna().tail(104)
    if len(w) < 52:
        return None
    return float(np.cov(w[t], w["SPY"])[0, 1] / np.var(w["SPY"], ddof=1))


# ----------------------------------------------------------------------------- the DCF
def dcf(a: dict) -> dict:
    """Two-stage FCFF model. `a` holds every input; returns the year-by-year table and the valuation."""
    N, H = a["years"], a["high_years"]
    rev, rows, df_ = a["rev0"], [], 1.0
    for t in range(1, N + 1):
        k = (t - H) / (N - H) if t > H else 0.0
        g = a["g1"] - (a["g1"] - a["gT"]) * k
        prev, rev = rev, rev * (1 + g)
        m = a["m0"] + (a["mT"] - a["m0"]) * t / N
        ebit = rev * m
        tax = a["tax_eff"] + (a["tax_marg"] - a["tax_eff"]) * k
        nopat = ebit * (1 - tax) if ebit > 0 else ebit
        reinv = (rev - prev) / a["s2c"]
        fcff = nopat - reinv
        w = a["wacc"] + (a["wacc_st"] - a["wacc"]) * k
        df_ /= (1 + w)
        rows.append({"year": t, "growth": g, "revenue": rev, "margin": m, "ebit": ebit, "tax_rate": tax, "nopat": nopat,
                     "reinvestment": reinv, "fcff": fcff, "wacc": w, "discount": df_, "pv": fcff * df_})
    rev_t = rev * (1 + a["gT"])
    ebit_t = rev_t * a["mT"]
    nopat_t = ebit_t * (1 - a["tax_marg"]) if ebit_t > 0 else ebit_t
    rr_t = a["gT"] / a["roic_T"] if a["roic_T"] > 0 else 0.0
    fcff_t = nopat_t * (1 - rr_t)
    tv = fcff_t / (a["wacc_st"] - a["gT"])
    pv_tv = tv * df_
    pv_sum = sum(r["pv"] for r in rows)
    ev = pv_sum + pv_tv
    equity = ev - a["debt"] - a["minority"] + a["cash"]
    vps = equity / a["shares"] if a["shares"] else float("nan")
    return {"rows": rows, "terminal": {"revenue": rev_t, "ebit": ebit_t, "nopat": nopat_t, "reinvestment_rate": rr_t, "fcff": fcff_t,
                                        "tv": tv, "pv_tv": pv_tv},
            "pv_sum": pv_sum, "ev": ev, "equity": equity, "value": vps}


def implied_growth(a: dict, price: float) -> float | None:
    """Starting growth rate (years 1-5) at which the model value equals today's price (reverse DCF)."""
    def f(g):
        return dcf({**a, "g1": g})["value"] - price
    lo, hi = -0.30, 1.20
    flo, fhi = f(lo), f(hi)
    if not (np.isfinite(flo) and np.isfinite(fhi)) or flo * fhi > 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = f(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def value_history(f, st, ttm, inst, at, nwc, I, P, u, mkt, px, end, value_now, g_ind, m_ind, s2c_ind, tax_marg) -> list[dict]:
    """DCF value per share at each past quarterly (or annual) report over ~5 years.

    For every period end, the model is rebuilt from the financials for that period, effective from the date the report
    was first filed, with that day's 10-year Treasury yield, Damodaran's implied ERP for that month and that day's share
    price (for the debt/equity weights). Industry data and global assumptions are today's; workbook overrides are not
    applied to past dates. The newest report uses today's full model (value_now)."""
    from common.fundamentals import quarterly_table
    start = px.index.max() - pd.Timedelta(days=int(5.3 * 365))
    ends = [e for e in ttm[["Revenue", "OperatingIncome"]].dropna().index if start - pd.Timedelta(days=120) <= e < end]
    filed = f[f["item"] == "Revenue"].groupby("end")["filed"].min()
    q = quarterly_table(f)
    sh = f[(f["item"] == "Shares") & f["start"].notna()].copy()
    sh["days"] = (sh["end"] - sh["start"]).dt.days
    sh_first = sh.sort_values(["end", "rank", "days", "filed"], ascending=[True, True, True, False]).groupby("end").first()
    shares_by_end, shares_filed = sh_first["val"], sh_first["filed"]
    # fallback: cover-page shares outstanding (summed across classes), dated a few weeks after the period end
    so = f[f["item"] == "SharesOutstanding"].sort_values("filed").drop_duplicates(["end", "concept", "val"], keep="last")
    so_by_end = so.groupby("end").agg(val=("val", lambda v: float(v.drop_duplicates().sum())), filed=("filed", "max"))
    spl = mkt["splits"][u["ticker"]].dropna() if u["ticker"] in mkt["splits"] else pd.Series(dtype=float)
    if len(shares_by_end) and shares_by_end.index[-1] >= end - pd.Timedelta(days=200):
        shares_now = shares_by_end.iloc[-1] * float(np.prod([x for d_, x in spl.items() if d_ > shares_filed.iloc[-1]] or [1.0]))
    elif len(so_by_end):
        shares_now = so_by_end["val"].iloc[-1] * float(np.prod([x for d_, x in spl.items() if d_ > so_by_end["filed"].iloc[-1]] or [1.0]))
    else:
        shares_now = np.nan
    rf_s, erp_s = mkt["rf_hist"], mkt["erp_hist"]
    bu = float(I["beta_unlevered_cash"]) if np.isfinite(I["beta_unlevered_cash"]) else 1.0
    if u["o_beta"] is not None:
        bu = u["o_beta"]
    crp_all = mkt["crp"]
    crp = max(crp_all.get(u["country"], crp_all["United States"]) - crp_all["United States"], 0.0)
    roic_ind = float(I["roc"]) if np.isfinite(I["roc"]) else None
    out = []

    def asof(series, d):
        s_ = series[series.index <= d]
        return float(s_.iloc[-1]) if len(s_) else np.nan

    for e in ends:
        avail = filed.get(e)
        if avail is None or pd.isna(avail):
            continue
        avail = pd.Timestamp(avail)
        try:
            row = ttm.loc[e]
            rev0, ebit0 = float(row["Revenue"]), float(row["OperatingIncome"])
            if not (rev0 > 0):
                continue
            r1, r3 = at(ttm["Revenue"], e - pd.Timedelta(days=365)), at(ttm["Revenue"], e - pd.Timedelta(days=3 * 365))
            g_recent = rev0 / r1 - 1 if np.isfinite(r1) and r1 > 0 else np.nan
            g_hist = (rev0 / r3) ** (1 / 3) - 1 if np.isfinite(r3) and r3 > 0 else np.nan
            parts = [(wt, g) for wt, g in ((P["w_recent"], g_recent), (P["w_hist"], g_hist), (P["w_ind"], g_ind)) if np.isfinite(g) and wt > 0]
            g1 = float(np.clip(sum(wt * g for wt, g in parts) / sum(wt for wt, _ in parts), P["g_floor"], P["g_ceiling"])) if parts else 0.04
            m0 = ebit0 / rev0
            fy = [x for x in st["fy_ends"] if x <= e][-3:]
            ok = [(at(ttm["Revenue"], x, 5), at(ttm["OperatingIncome"], x, 5)) for x in fy]
            ok = [(r_, e_) for r_, e_ in ok if np.isfinite(r_) and np.isfinite(e_) and r_ > 0]
            m_hist = float(np.median([e_ / r_ for r_, e_ in ok])) if ok else m0
            m_start = m_hist if (m_hist > 0.05 and m0 < 0.5 * m_hist) else m0
            m_co = 0.5 * m_start + 0.5 * m_hist if m_start > 0 else m_hist
            mT = P["w_margin"] * m_co + (1 - P["w_margin"]) * m_ind if (m_hist > 0 and m_co > 0) else max(m_ind, 0.05)
            pt = [(at(ttm["PretaxIncome"], x, 5), at(ttm["IncomeTax"], x, 5)) for x in fy]
            pt = [(p_, x_) for p_, x_ in pt if np.isfinite(p_) and np.isfinite(x_)]
            tax_eff = float(np.clip(sum(x_ for _, x_ in pt) / sum(p_ for p_, _ in pt), 0, 0.40)) if pt and sum(p_ for p_, _ in pt) > 0 else tax_marg
            s2c_co = np.nan
            if len(fy) >= 2:
                flows = [x for x in st["fy_ends"] if fy[0] < x <= e]
                reinv = sum(np.nan_to_num(at(ttm[k], x, 5)) * (-1 if k == "DandA" else 1) for x in flows for k in ("Capex", "DandA", "Acquisitions"))
                n0, n1 = nwc(fy[0]), nwc(e)
                reinv += (n1 - n0) if np.isfinite(n0) and np.isfinite(n1) else 0.0
                drev = rev0 - at(ttm["Revenue"], fy[0], 5)
                if reinv > 0 and drev > 0:
                    s2c_co = float(np.clip(drev / reinv, 0.3, 10.0))
            s2c = P["w_s2c"] * s2c_co + (1 - P["w_s2c"]) * s2c_ind if np.isfinite(s2c_co) else s2c_ind
            qq = q[q.index <= e + pd.Timedelta(days=5)]
            debt_fin = float(qq["debt_fin"].iloc[-1]) if len(qq) and np.isfinite(qq["debt_fin"].iloc[-1]) else 0.0
            fl = at(inst["FinanceLease"], e, 5)
            fl = fl if np.isfinite(fl) else np.nansum([at(inst["FinanceLeaseNoncurrent"], e, 5), at(inst["FinanceLeaseCurrent"], e, 5)])
            il = at(inst["IfrsLease"], e, 5)
            il = il if np.isfinite(il) else np.nansum([at(inst["IfrsLeaseNoncurrent"], e, 5), at(inst["IfrsLeaseCurrent"], e, 5)])
            debt = debt_fin + np.nan_to_num(fl) + np.nan_to_num(il)
            cash = np.nansum([at(inst["Cash"], e, 5), at(inst["ShortTermInvestments"], e, 5)])
            minority = np.nan_to_num(at(inst["MinorityInterest"], e, 5))
            shs = shares_by_end[(shares_by_end.index <= e + pd.Timedelta(days=5)) & (shares_by_end.index >= e - pd.Timedelta(days=200))]
            if len(shs):
                sh_val, fd = float(shs.iloc[-1]), shares_filed.get(shs.index[-1])
            else:
                cov = so_by_end[(so_by_end.index > e) & (so_by_end.index <= e + pd.Timedelta(days=120))]
                if cov.empty:
                    continue
                sh_val, fd = float(cov["val"].iloc[0]), cov["filed"].iloc[0]
            # convert to today's share basis: multiply by every split after the filing that reported the count
            factor = float(np.prod([x for d_, x in spl.items() if d_ > fd] or [1.0]))
            sh_adj = sh_val * factor
            if not (np.isfinite(shares_now) and 0.5 <= sh_adj / shares_now <= 2.0):   # bad tag or untracked split: skip
                continue
            shares = sh_adj / (u["adr"] or 1.0)
            price = asof(px, avail)
            rf = asof(rf_s, avail) / 100
            erp = asof(erp_s, avail)
            if not (np.isfinite(price) and np.isfinite(rf) and np.isfinite(erp)) or shares <= 0:
                continue
            mcap = price * shares
            de = debt / mcap if mcap > 0 else 0.0
            beta = bu * (1 + (1 - tax_marg) * de)
            ke = rf + beta * erp + crp
            interest = abs(float(row["InterestExpense"])) if np.isfinite(row["InterestExpense"]) else 0.0
            cov = ebit0 / interest if interest > 0 else 1e6
            _, spread = damodaran.synthetic_rating(cov, mkt["ratings"])
            kd_at = (rf + spread) * (1 - tax_marg)
            wd = debt / (debt + mcap) if debt + mcap > 0 else 0.0
            wacc = (1 - wd) * ke + wd * kd_at
            wacc_st = (1 - wd) * (rf + min(beta, P["beta_st_hi"]) * erp + crp) + wd * kd_at
            gT = min(rf, P["g_cap"], wacc_st - 0.01)
            roic_T = float(np.clip(roic_ind if roic_ind is not None else wacc_st, wacc_st, P["roic_cap"]))
            a = {"years": P["years"], "high_years": P["high_years"], "rev0": rev0, "g1": g1, "gT": gT, "m0": m_start, "mT": mT,
                 "tax_eff": tax_eff, "tax_marg": tax_marg, "s2c": s2c, "wacc": wacc, "wacc_st": wacc_st, "roic_T": roic_T,
                 "debt": debt, "cash": cash, "minority": minority, "shares": shares}
            v = dcf(a)["value"]
            if np.isfinite(v):
                out.append({"period": e.strftime("%Y-%m-%d"), "from": avail.strftime("%Y-%m-%d"), "value": _f(v, 2),
                            "price": _f(price, 2), "g1": _f(g1), "wacc": _f(wacc), "rf": _f(rf), "erp": _f(erp)})
        except Exception:  # noqa: BLE001  (one bad period must not lose the company)
            continue
    lf = filed.get(end)
    out.append({"period": end.strftime("%Y-%m-%d"), "from": (pd.Timestamp(lf) if lf is not None and not pd.isna(lf) else px.index.max()).strftime("%Y-%m-%d"),
                "value": _f(value_now, 2), "price": _f(float(px.iloc[-1]), 2), "current": True})
    out.sort(key=lambda r: r["from"])
    return out


def company(u: dict, P: dict, ind: pd.DataFrame, mkt: dict, close: pd.DataFrame, adj: pd.DataFrame,
            ciks: dict, fx: dict, wiki: dict, ndx_row: dict) -> dict:
    t = u["ticker"]
    flags = []
    out = {"ticker": t, "company": ndx_row.get("company") or u["company"], "industry": u["industry"],
           "icb": ndx_row.get("icb_subsector", ""), "flags": flags}
    prof, facts = u["_prof"], u["_facts"]
    out["profile"] = {k: prof.get(k) for k in ("cik", "name", "sic", "sic_desc", "state_inc", "fiscal_year_end", "city",
                                               "region", "website", "exchanges")}
    out["reports"] = prof.get("reports", [])[:6]
    w = wiki.get(t) or {}
    out["about"] = {"text": w.get("extract", ""), "short": w.get("description", ""), "url": w.get("url")}
    if facts.empty:
        flags.append("No XBRL financial data on SEC EDGAR")
        out["confidence"] = "none"
        return out
    try:
        f, cur = sf.to_usd(facts, fx)
    except ValueError as e:
        flags.append(str(e)); out["confidence"] = "none"
        return out
    out["currency"] = cur
    f = f[f["end"] >= f["end"].max() - pd.Timedelta(days=int(8.5 * 365))]   # 8 years is plenty, and much faster
    if cur != "USD":
        flags.append(f"Reports in {cur}; converted to USD at today's exchange rate ({fx[cur]:.4f} USD per {cur})")
    st = sf.statements(f)
    ttm, inst = st["ttm"].astype(float), st["inst"].astype(float)
    # some companies never tag an operating-income line (ADP, KLA, PACCAR...): use pre-tax income + interest expense
    proxy = ttm["OperatingIncome"].isna() & ttm["PretaxIncome"].notna() & ttm["Revenue"].notna()
    if proxy.any():
        ttm.loc[proxy, "OperatingIncome"] = ttm.loc[proxy, "PretaxIncome"] + ttm.loc[proxy, "InterestExpense"].abs().fillna(0.0)
    ebit_proxy = bool(proxy.iloc[-1]) if len(proxy) else False
    # add back amortisation of acquired intangibles: it is non-cash, and acquisitions are counted as reinvestment instead
    amort = ttm["AmortIntangibles"].where(ttm["AmortIntangibles"] > 0)
    ttm["OperatingIncomeReported"] = ttm["OperatingIncome"]
    ttm["OperatingIncome"] = ttm["OperatingIncome"] + amort.fillna(0.0)
    if st["annual_only"]:
        flags.append("Annual figures only (foreign filer: quarterly reports are not filed in XBRL), so 'TTM' = last fiscal year")
    need = ttm[["Revenue", "OperatingIncome"]].dropna()
    ann = st.get("annualized") or {}
    annualized = False
    if need.empty or (ann.get("end") is not None and ann["end"] > need.index[-1] + pd.Timedelta(days=200)):
        if "Revenue" in ann and "OperatingIncome" in ann:
            annualized = True
            end = pd.Timestamp(ann["end"])
            ttm.loc[end] = pd.Series({k: ann.get(k, np.nan) for k in ttm.columns})
            ttm = ttm.sort_index()
            flags.append(f"Less than a year of reports: the latest {round(ann['days'] / 30.4)}-month period is annualised, "
                         "so seasonality and one-offs are not smoothed out")
        else:
            flags.append("Revenue or operating income missing in SEC data")
            out["confidence"] = "none"
            return out
    else:
        end = need.index[-1]
    row = ttm.loc[end].copy()
    if not np.isfinite(row["AmortIntangibles"]):    # tagged only annually: use the latest 12-month figure within a year
        s_ = ttm["AmortIntangibles"].dropna()
        s_ = s_[(s_.index <= end) & (s_.index >= end - pd.Timedelta(days=370))]
        if len(s_) and s_.iloc[-1] > 0:
            row["AmortIntangibles"] = float(s_.iloc[-1])
            row["OperatingIncome"] = row["OperatingIncomeReported"] + row["AmortIntangibles"]
    amort0 = float(row["AmortIntangibles"]) if np.isfinite(row["AmortIntangibles"]) and row["AmortIntangibles"] > 0 else 0.0
    if ebit_proxy and bool(proxy.get(end, False)):
        flags.append("No operating-income line in the filings: operating income = pre-tax income + interest expense "
                     "(includes other income such as interest earned on cash)")
    # cash-flow items are sometimes tagged only in annual reports: use the latest 12-month figure within a year
    for k in ("DandA", "Capex", "InterestExpense", "OperatingCashFlow", "SBC", "RandD", "Acquisitions"):
        if not np.isfinite(row[k]):
            s_ = ttm[k].dropna()
            s_ = s_[(s_.index <= end) & (s_.index >= end - pd.Timedelta(days=370))]
            if len(s_):
                row[k] = float(s_.iloc[-1])
    out["base_period"] = end.strftime("%Y-%m-%d")
    if end < pd.Timestamp.now() - pd.Timedelta(days=200):
        flags.append(f"Latest financials are from {end:%b %Y}")

    def at(series: pd.Series, when, tol=40):
        s = series.dropna()
        s = s[(s.index >= when - pd.Timedelta(days=tol)) & (s.index <= when + pd.Timedelta(days=tol))]
        return float(s.iloc[-1]) if len(s) else np.nan

    rev0, ebit0 = float(row["Revenue"]), float(row["OperatingIncome"])
    if amort0 > 0.02 * rev0:
        flags.append(f"Operating income excludes ${amort0 / 1e9:.1f}bn of amortisation of acquired intangibles (non-cash; "
                     "acquisitions are counted as reinvestment instead)")
    rev_1y = at(ttm["Revenue"], end - pd.Timedelta(days=365))
    rev_3y = at(ttm["Revenue"], end - pd.Timedelta(days=3 * 365))
    g_recent = rev0 / rev_1y - 1 if np.isfinite(rev_1y) and rev_1y > 0 else np.nan
    years_back = 3
    if not np.isfinite(rev_3y):
        rev_2y = at(ttm["Revenue"], end - pd.Timedelta(days=730))
        rev_3y, years_back = (rev_2y, 2) if np.isfinite(rev_2y) else (np.nan, 3)
    g_hist = (rev0 / rev_3y) ** (1 / years_back) - 1 if np.isfinite(rev_3y) and rev_3y > 0 else np.nan

    I = ind.loc[u["industry"]] if u["industry"] in ind.index else None
    if I is None:
        flags.append(f"Industry '{u['industry']}' not found in Damodaran data; using the total-market averages")
        I = ind.loc["Total Market (without financials)"]
    g_ind_raw = float(I["rev_growth_next5"]) if np.isfinite(I["rev_growth_next5"]) else np.nan
    g_ind = float(np.clip(g_ind_raw, 0.0, P["g_ind_cap"])) if np.isfinite(g_ind_raw) else np.nan

    parts = [(P["w_recent"], g_recent), (P["w_hist"], g_hist), (P["w_ind"], g_ind)]
    parts = [(wt, g) for wt, g in parts if np.isfinite(g) and wt > 0]
    g_blend = sum(wt * g for wt, g in parts) / sum(wt for wt, _ in parts) if parts else 0.04
    g1 = float(np.clip(g_blend, P["g_floor"], P["g_ceiling"]))
    if u["o_growth"] is not None:
        g1 = u["o_growth"]; flags.append("Growth override from the workbook")

    # margins
    m0 = ebit0 / rev0
    fy = [e for e in st["fy_ends"] if e <= end][-3:]
    revs = [at(ttm["Revenue"], e, 5) for e in fy]
    ebits = [at(ttm["OperatingIncome"], e, 5) for e in fy]
    ok = [(r_, e_) for r_, e_ in zip(revs, ebits) if np.isfinite(r_) and np.isfinite(e_)]
    # median of the last 3 fiscal-year margins: one year with a big write-off (e.g. acquired R&D) doesn't dominate
    m_hist = float(np.median([e_ / r_ for r_, e_ in ok if r_ > 0])) if any(r_ > 0 for r_, _ in ok) else m0
    m_ind = float(I["op_margin"]) if np.isfinite(I["op_margin"]) else 0.10
    m_start = m0
    if m_hist > 0.05 and m0 < 0.5 * m_hist:   # a collapse inside a profitable history: one-off charge or cyclical trough
        m_start = m_hist
        flags.append(f"Last-12-month operating margin ({m0 * 100:.1f}%) is less than half the 3-year median ({m_hist * 100:.1f}%), "
                     "likely a one-off charge (e.g. acquired R&D written off) or a cyclical trough: the projection starts from the 3-year median")
    m_co = 0.5 * m_start + 0.5 * m_hist if m_start > 0 else m_hist      # company anchor: today's margin and its 3-year median
    if m_hist > 0 and m_co > 0:
        mT = P["w_margin"] * m_co + (1 - P["w_margin"]) * m_ind
    else:
        mT = max(m_ind, 0.05)
        flags.append("Operating losses: target margin set to the industry average, so the value depends on reaching it")
    if u["o_margin"] is not None:
        mT = u["o_margin"]; flags.append("Target-margin override from the workbook")

    # taxes (3 fiscal years, clamped)
    pre = [at(ttm["PretaxIncome"], e, 5) for e in fy]
    tx = [at(ttm["IncomeTax"], e, 5) for e in fy]
    pt = [(p_, x_) for p_, x_ in zip(pre, tx) if np.isfinite(p_) and np.isfinite(x_)]
    if pt and sum(p_ for p_, _ in pt) > 0:
        tax_eff = float(np.clip(sum(x_ for _, x_ in pt) / sum(p_ for p_, _ in pt), 0.0, 0.40))
    else:
        tax_eff = P["tax_marginal"]
    tax_marg = P["tax_marginal"]

    # reinvestment: sales-to-capital over ~3 years
    def nwc(e):
        ca, cl = at(inst["AssetsCurrent"], e, 5), at(inst["LiabilitiesCurrent"], e, 5)
        if not (np.isfinite(ca) and np.isfinite(cl)):
            return np.nan
        cash_ = np.nansum([at(inst["Cash"], e, 5), at(inst["ShortTermInvestments"], e, 5)])
        sd = np.nansum([at(inst[k], e, 5) for k in ("LongTermDebtCurrent", "ShortTermBorrowings", "CommercialPaper", "NotesCurrent")])
        return (ca - cash_) - (cl - sd)
    s2c_co, reinv_hist = np.nan, None
    if len(fy) >= 2:
        e0, e1 = fy[0], end
        flows = [e for e in st["fy_ends"] if e0 < e <= end]
        capex = sum(np.nan_to_num(at(ttm["Capex"], e, 5)) for e in flows)
        da = sum(np.nan_to_num(at(ttm["DandA"], e, 5)) for e in flows)
        acq = sum(np.nan_to_num(at(ttm["Acquisitions"], e, 5)) for e in flows)
        dnwc = nwc(e1) - nwc(e0) if np.isfinite(nwc(e1)) and np.isfinite(nwc(e0)) else 0.0
        reinv_hist = capex - da + acq + dnwc
        drev = rev0 - at(ttm["Revenue"], e0, 5)
        if reinv_hist > 0 and drev > 0:
            s2c_co = float(np.clip(drev / reinv_hist, 0.3, 10.0))
    s2c_ind = float(I["sales_to_capital"]) if np.isfinite(I["sales_to_capital"]) and I["sales_to_capital"] > 0 else 1.5
    s2c = P["w_s2c"] * s2c_co + (1 - P["w_s2c"]) * s2c_ind if np.isfinite(s2c_co) else s2c_ind
    if u["o_s2c"] is not None:
        s2c = u["o_s2c"]; flags.append("Sales-to-capital override from the workbook")

    # balance sheet
    bal_end = inst["Cash"].dropna().index.max() if inst["Cash"].notna().any() else end
    d = sf.debt_at(f, bal_end)
    debt_fin = d["debt_fin"] if np.isfinite(d["debt_fin"]) else 0.0
    fl = at(inst["FinanceLease"], bal_end, 5)
    if not np.isfinite(fl):
        fl = np.nansum([at(inst["FinanceLeaseNoncurrent"], bal_end, 5), at(inst["FinanceLeaseCurrent"], bal_end, 5)])
    il = at(inst["IfrsLease"], bal_end, 5)
    if not np.isfinite(il):
        il = np.nansum([at(inst["IfrsLeaseNoncurrent"], bal_end, 5), at(inst["IfrsLeaseCurrent"], bal_end, 5)])
    debt = debt_fin + np.nan_to_num(fl) + np.nan_to_num(il)
    cash = np.nansum([at(inst["Cash"], bal_end, 5), at(inst["ShortTermInvestments"], bal_end, 5)])
    minority = np.nan_to_num(at(inst["MinorityInterest"], bal_end, 5))
    oplease = at(inst["OperatingLease"], bal_end, 5)
    if not np.isfinite(oplease):
        oplease = np.nansum([at(inst["OperatingLeaseNoncurrent"], bal_end, 5), at(inst["OperatingLeaseCurrent"], bal_end, 5)])

    # shares and price
    sd_, so_ = st["shares_diluted"], st["shares_outstanding"]
    shares, shares_src = None, None
    if sd_ and sd_[0] >= end - pd.Timedelta(days=200):
        shares, shares_src = sd_[1], "Diluted weighted-average shares, latest quarter"
    elif so_:
        shares, shares_src = so_[1], "Shares outstanding (cover page)"
    elif sd_:
        shares, shares_src = sd_[1], "Diluted weighted-average shares (older period)"
    if not shares:
        flags.append("Share count missing in SEC data"); out["confidence"] = "none"
        return out
    spl_t = mkt.get("splits", pd.DataFrame())
    spl_t = spl_t[t].dropna() if t in spl_t else pd.Series(dtype=float)
    last_filed = pd.Timestamp(prof["reports"][0]["filed"]) if prof.get("reports") else None
    split_after = [x for d_, x in spl_t.items() if last_filed is not None and d_ > last_filed]
    if split_after:      # the stock split after the latest filing: restate the share count in post-split shares
        shares *= float(np.prod(split_after))
        flags.append(f"Share count adjusted for a {float(np.prod(split_after)):g}-for-1 stock split after the latest filing")
    shares_traded = shares / (u["adr"] or 1.0)
    if (u["adr"] or 1.0) != 1.0:
        flags.append(f"ADR: one traded share = {u['adr']:g} ordinary shares")
    px = close[t].dropna() if t in close else pd.Series(dtype=float)
    if px.empty:
        flags.append("No price data"); out["confidence"] = "none"
        return out
    price = float(px.iloc[-1])
    mcap = price * shares_traded

    # cost of capital
    rf, erp = mkt["rf"], mkt["erp"]
    bu = float(I["beta_unlevered_cash"]) if np.isfinite(I["beta_unlevered_cash"]) else 1.0
    if u["o_beta"] is not None:
        bu = u["o_beta"]; flags.append("Unlevered-beta override from the workbook")
    de = debt / mcap if mcap > 0 else 0.0
    beta_bu = bu * (1 + (1 - tax_marg) * de)
    beta_reg = regression_beta(adj, t)
    beta = beta_bu if beta_reg is None else (1 - P["w_regbeta"]) * beta_bu + P["w_regbeta"] * beta_reg
    crp_all = mkt["crp"]
    crp = max(crp_all.get(u["country"], crp_all["United States"]) - crp_all["United States"], 0.0)
    if u["country"] not in crp_all:
        flags.append(f"Country '{u['country']}' not in Damodaran's country risk table; no country premium added")
    elif crp > 0:
        flags.append(f"Country risk premium for {u['country']} added to the cost of equity (+{crp * 100:.2f} pts over the U.S.)")
    ke = rf + beta * erp + crp
    interest = float(row["InterestExpense"]) if np.isfinite(row["InterestExpense"]) else 0.0
    interest = abs(interest)
    coverage = ebit0 / interest if interest > 0 else float("inf")
    rating, spread = damodaran.synthetic_rating(coverage if np.isfinite(coverage) else 1e6, mkt["ratings"])
    kd = rf + spread
    kd_at = kd * (1 - tax_marg)
    wd = debt / (debt + mcap) if debt + mcap > 0 else 0.0
    wacc = (1 - wd) * ke + wd * kd_at
    beta_st = float(min(beta, P["beta_st_hi"]))
    ke_st = rf + beta_st * erp + crp
    wacc_st = (1 - wd) * ke_st + wd * kd_at
    gT = min(rf, P["g_cap"])
    gT = min(gT, wacc_st - 0.01)
    roic_ind = float(I["roc"]) if np.isfinite(I["roc"]) else wacc_st
    roic_T = float(np.clip(roic_ind, wacc_st, P["roic_cap"]))

    # current returns (for context)
    equity_bv = at(inst["Equity"], bal_end, 5)
    ic = (equity_bv if np.isfinite(equity_bv) else 0) + debt - cash
    roic_now = ebit0 * (1 - tax_eff) / ic if ic > 0 else np.nan

    a = {"years": P["years"], "high_years": P["high_years"], "rev0": rev0, "g1": g1, "gT": gT, "m0": m_start, "mT": mT,
         "tax_eff": tax_eff, "tax_marg": tax_marg, "s2c": s2c, "wacc": wacc, "wacc_st": wacc_st, "roic_T": roic_T,
         "debt": debt, "cash": cash, "minority": minority, "shares": shares_traded}
    res = dcf(a)
    value = res["value"]
    upside = value / price - 1 if price > 0 else np.nan
    g_impl = implied_growth(a, price)
    # sensitivity: WACC shifts x terminal growth shifts
    sens_w, sens_g = [-0.01, -0.005, 0.0, 0.005, 0.01], [-0.005, -0.0025, 0.0, 0.0025, 0.005]
    grid = []
    for dw in sens_w:
        line = []
        for dg in sens_g:
            g_ = gT + dg
            w_, ws_ = wacc + dw, wacc_st + dw
            line.append(_f(dcf({**a, "wacc": w_, "wacc_st": ws_, "gT": g_})["value"], 2) if ws_ - g_ > 0.005 else None)
        grid.append(line)
    scen = {}
    for name, dg1, dm in (("bear", -0.5, -0.2), ("bull", 0.5, 0.2)):   # +/-50% of starting growth, +/-20% of target margin
        scen[name] = _f(dcf({**a, "g1": g1 * (1 + dg1) if g1 > 0 else g1 + dg1 * 0.1,
                             "mT": mT * (1 + dm) if mT > 0 else mT + dm * 0.1})["value"], 2)

    # history (fiscal years + TTM)
    hist = []
    for e in st["fy_ends"][-6:] + ([end] if end not in st["fy_ends"] else []):
        r_ = lambda k: at(ttm[k], e, 5)  # noqa: E731
        rv = r_("Revenue")
        hist.append({"period": ("TTM " if e == end and e not in st["fy_ends"] else "FY ") + e.strftime("%Y-%m"),
                     "end": e.strftime("%Y-%m-%d"), "revenue": _bn(rv), "gross_profit": _bn(r_("GrossProfit")),
                     "ebit": _bn(r_("OperatingIncome")), "amort": _bn(r_("AmortIntangibles")), "net_income": _bn(r_("NetIncome")), "rnd": _bn(r_("RandD")),
                     "sbc": _bn(r_("SBC")), "da": _bn(r_("DandA")), "ocf": _bn(r_("OperatingCashFlow")),
                     "capex": _bn(r_("Capex")), "fcf": _bn(r_("OperatingCashFlow") - np.nan_to_num(r_("Capex")))
                     if np.isfinite(r_("OperatingCashFlow")) else None,
                     "buybacks": _bn(r_("Buybacks")), "dividends": _bn(r_("Dividends"))})
    for i in range(1, len(hist)):
        a0, a1 = hist[i - 1]["revenue"], hist[i]["revenue"]
        hist[i]["growth"] = _f(a1 / a0 - 1) if a0 and a1 and a0 > 0 and hist[i]["period"].startswith("FY") else None
    for h in hist:
        h["margin"] = _f(h["ebit"] / h["revenue"]) if h["ebit"] is not None and h["revenue"] else None

    # confidence
    n_fy = len(st["fy_ends"])
    if ebit0 <= 0:
        flags.append("Operating loss in the last 12 months")
    if n_fy < 3:
        flags.append(f"Short reporting history ({n_fy} fiscal year{'s' if n_fy != 1 else ''} in XBRL): recent IPO or spin-off")
    if u["industry"] in SPECIAL_INDUSTRY:
        flags.append("Regulated utility / power company: a DCF works, but dividend or regulated-asset models are the usual tool, "
                     "so it is left out of the top/bottom 3")
    if not np.isfinite(row["DandA"]) or not np.isfinite(row["Capex"]):
        flags.append("Depreciation or capex missing in SEC data; reinvestment leans on industry averages")
    if value <= 0:
        flags.append("Model equity value is negative (debt exceeds the value of operations)")
    if np.isfinite(upside) and (upside > 1.5 or upside < -0.75):
        flags.append("Extreme result: check the inputs before relying on it")
    if u["exclude"]:
        flags.append(f"Excluded from the top/bottom 3: {u['exclude']}")
    low = (annualized or ebit0 <= 0 or n_fy < 3 or value <= 0 or bool(u["exclude"]) or
           (np.isfinite(upside) and (upside > 1.5 or upside < -0.75)))
    med = st["annual_only"] or m_start != m0 or u["industry"] in SPECIAL_INDUSTRY or cur != "USD" or \
        not np.isfinite(row["DandA"]) or not np.isfinite(row["Capex"]) or (u["adr"] or 1) != 1 or \
        end < pd.Timestamp.now() - pd.Timedelta(days=200)
    out["confidence"] = "low" if low else ("medium" if med else "high")

    # ---- 5-year history of the DCF value: the same model re-run at each past report, with what was known then
    dcf_hist = value_history(f, st, ttm, inst, at, nwc, I, P, u, mkt, px, end, value, g_ind, m_ind, s2c_ind, tax_marg)

    # price history (weekly, 5 years)
    wk = px.resample("W-FRI").last().dropna()
    wk = wk[wk.index >= wk.index.max() - pd.Timedelta(days=int(5 * 365.25))]
    out.update({
        "price": _f(price, 2), "price_date": px.index[-1].strftime("%Y-%m-%d"), "value": _f(value, 2), "upside": _f(upside),
        "market_cap_bn": _bn(mcap), "ev_bn": _bn(res["ev"]), "equity_bn": _bn(res["equity"]),
        "implied_growth": _f(g_impl), "scenarios": scen,
        "inputs": {
            "rev0_bn": _bn(rev0), "ebit0_bn": _bn(ebit0), "amort_bn": _bn(amort0), "m0": _f(m0), "m_hist": _f(m_hist), "m_co": _f(m_co), "m_ind": _f(m_ind), "mT": _f(mT),
            "g_recent": _f(g_recent), "g_hist": _f(g_hist), "g_hist_years": years_back, "g_ind": _f(g_ind), "g_ind_raw": _f(g_ind_raw), "m_start": _f(m_start),
            "g_blend": _f(g_blend), "g1": _f(g1), "gT": _f(gT),
            "tax_eff": _f(tax_eff), "tax_marg": _f(tax_marg), "s2c_co": _f(s2c_co), "s2c_ind": _f(s2c_ind), "s2c": _f(s2c),
            "reinv_hist_bn": _bn(reinv_hist) if reinv_hist is not None else None,
            "rf": _f(rf), "erp": _f(erp), "crp": _f(crp), "country": u["country"], "beta_u": _f(bu), "de": _f(de), "beta_bu": _f(beta_bu), "beta_reg": _f(beta_reg),
            "beta": _f(beta), "ke": _f(ke), "interest_bn": _bn(interest), "coverage": _f(coverage if np.isfinite(coverage) else None, 2),
            "rating": rating, "spread": _f(spread), "kd": _f(kd), "kd_at": _f(kd_at), "wd": _f(wd), "we": _f(1 - wd),
            "wacc": _f(wacc), "beta_st": _f(beta_st), "ke_st": _f(ke_st), "wacc_st": _f(wacc_st),
            "roic_ind": _f(roic_ind), "roic_T": _f(roic_T), "roic_now": _f(roic_now),
            "debt_bn": _bn(debt), "debt_fin_bn": _bn(debt_fin), "fin_lease_bn": _bn(np.nan_to_num(fl) + np.nan_to_num(il)),
            "op_lease_bn": _bn(oplease) if np.isfinite(oplease) else None, "cash_bn": _bn(cash), "minority_bn": _bn(minority),
            "shares_m": _f(shares_traded / 1e6, 2), "shares_src": shares_src, "adr": u["adr"], "balance_date": bal_end.strftime("%Y-%m-%d"),
            "years": P["years"], "high_years": P["high_years"],
        },
        "industry_data": {k: _f(I[k]) for k in ("n_firms", "beta_unlevered_cash", "de_ratio", "op_margin", "gross_margin",
                                                  "rev_cagr_5y", "rev_growth_next2", "rev_growth_next5", "sales_to_capital",
                                                  "roc", "cost_of_capital", "sbc_sales", "rd_sales")},
        "projection": [{k: (_f(v / 1e9, 3) if k in ("revenue", "ebit", "nopat", "reinvestment", "fcff", "pv") else _f(v))
                        for k, v in r.items()} for r in res["rows"]],
        "terminal": {k: (_f(v / 1e9, 3) if k != "reinvestment_rate" else _f(v)) for k, v in res["terminal"].items()},
        "pv_sum_bn": _bn(res["pv_sum"]),
        "sensitivity": {"wacc_shift": sens_w, "g_shift": sens_g, "values": grid},
        "history": hist,
        "price_history": {"dates": [d.strftime("%Y-%m-%d") for d in wk.index], "close": [_f(v, 2) for v in wk.values]},
        "value_history": dcf_hist,
        "ttm_extra": {"sbc_pct": _f(row["SBC"] / rev0) if np.isfinite(row["SBC"]) else None,
                      "rnd_pct": _f(row["RandD"] / rev0) if np.isfinite(row["RandD"]) else None,
                      "fcf_bn": _bn(row["OperatingCashFlow"] - np.nan_to_num(row["Capex"])) if np.isfinite(row["OperatingCashFlow"]) else None},
    })
    out["_a"] = a
    return out


def outlook(c: dict) -> list[str]:
    """Plain-English outlook built from the model and the data (no forward guidance is available in XBRL)."""
    i = c["inputs"]
    pct = lambda x: f"{x * 100:.1f}%" if x is not None else "n/a"  # noqa: E731
    lines = []
    lines.append(f"Revenue: the model starts at {pct(i['g1'])} a year for {i['high_years']} years "
                 f"(last 12 months {pct(i['g_recent'])}, {i['g_hist_years']}-year average {pct(i['g_hist'])}, "
                 f"industry consensus for the next 5 years {pct(i['g_ind'])}), then slows to {pct(i['gT'])} by year {i['years']}.")
    trend = "expand" if (i["mT"] or 0) > (i["m0"] or 0) + 0.005 else "compress" if (i["mT"] or 0) < (i["m0"] or 0) - 0.005 else "hold steady"
    lines.append(f"Profitability: operating margin is {pct(i['m0'])} today and is modeled to {trend} to {pct(i['mT'])} "
                 f"(company 3-year median {pct(i['m_hist'])}, industry {pct(i['m_ind'])}).")
    ig = c.get("implied_growth")
    if ig is not None:
        if ig > (i["g1"] or 0) + 0.02:
            lines.append(f"Market expectations: today's price implies about {pct(ig)} growth for five years, above the model's "
                         f"{pct(i['g1'])}. Investors are pricing in faster growth (or higher margins) than the filings alone support.")
        elif ig < (i["g1"] or 0) - 0.02:
            lines.append(f"Market expectations: today's price implies only about {pct(ig)} growth for five years, below the model's "
                         f"{pct(i['g1'])}. The market is more cautious than the historical trend and industry outlook suggest.")
        else:
            lines.append(f"Market expectations: today's price implies about {pct(ig)} growth, close to the model's {pct(i['g1'])}.")
    lines.append(f"Reinvestment: each $1 of new capital is assumed to add ${i['s2c']:.2f} of revenue; the business currently earns "
                 f"about {pct(i['roic_now'])} after tax on invested capital vs a cost of capital of {pct(i['wacc'])}." if i["roic_now"] is not None
                 else f"Reinvestment: each $1 of new capital is assumed to add ${i['s2c']:.2f} of revenue.")
    cov = "no meaningful interest expense" if i["coverage"] is None else f"{i['coverage']:.1f}x"
    net = (i["debt_bn"] or 0) - (i["cash_bn"] or 0)
    lines.append(f"Balance sheet: synthetic rating {i['rating']} (interest coverage {cov}); debt ${i['debt_bn']:.1f}bn vs cash "
                 f"${i['cash_bn']:.1f}bn, so {'net debt' if net > 0 else 'net cash'} of ${abs(net):.1f}bn.")
    tv_share = c["terminal"]["pv_tv"] / (c["pv_sum_bn"] + c["terminal"]["pv_tv"]) if c["pv_sum_bn"] is not None else None
    if tv_share is not None and tv_share > 0.75:
        lines.append(f"Long-term dependence: {tv_share * 100:.0f}% of the value comes from cash flows after year {i['years']}, "
                     "so the result rests mostly on how profitable and durable the business is a decade from now.")
    sbc = (c.get("ttm_extra") or {}).get("sbc_pct")
    if sbc is not None and sbc > 0.05:
        lines.append(f"Dilution: stock-based pay is {pct(sbc)} of revenue. It is treated as a real expense (it is inside operating income), "
                     f"but future share issuance can still dilute today's holders.")
    return lines


# ----------------------------------------------------------------------------- workbook outputs
def write_workbook(wb, results: list[dict], P: dict, mkt: dict, ind: pd.DataFrame) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill
    base = Font(name="Arial", size=10)
    bold = Font(name="Arial", size=10, bold=True)
    hdr = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    hfill = PatternFill("solid", fgColor="1F3864")
    green = Font(name="Arial", size=10, color="008000")
    title = Font(name="Arial", size=14, bold=True)
    # live values on DCF Inputs
    s = wb["DCF Inputs"]
    r0 = 5 + len(DEFAULT_PARAMS) + 3
    live = [("Risk-free rate (10-year Treasury)", mkt["rf"], mkt["rf_date"]), ("Equity risk premium", mkt["erp"], mkt["erp_src"]),
            ("Run date", mkt["as_of"], "Prices as of this close")]
    for i, (lab, v, note) in enumerate(live):
        s.cell(row=r0 + i, column=1, value=lab).font = base
        c = s.cell(row=r0 + i, column=2, value=v); c.font = base
        if isinstance(v, float):
            c.number_format = "0.00%"
        s.cell(row=r0 + i, column=3, value=note).font = base
    # industry list
    s = wb["DCF Industries"]
    for row in s.iter_rows(min_row=1, max_row=s.max_row):
        for c in row:
            c.value = None
    s["A1"] = "Damodaran U.S. industry data (January update), used for betas, margins, growth and reinvestment"; s["A1"].font = title
    s["A2"] = "Source: pages.stern.nyu.edu/~adamodar (betas, margin, histgr, capex, fundgrEB, wacc datasets). Written by the pipeline."
    cols = [("Industry", None), ("Firms", "n_firms"), ("Unlevered beta (cash-adj.)", "beta_unlevered_cash"), ("D/E", "de_ratio"),
            ("Operating margin", "op_margin"), ("Revenue growth next 5y", "rev_growth_next5"), ("Revenue growth next 2y", "rev_growth_next2"),
            ("Sales / invested capital", "sales_to_capital"), ("Return on capital", "roc"), ("Cost of capital", "cost_of_capital")]
    for c, (h, _) in enumerate(cols, 1):
        x = s.cell(row=4, column=c, value=h); x.font = hdr; x.fill = hfill; x.alignment = Alignment(wrap_text=True)
    for r, (name, rw) in enumerate(ind.iterrows(), 5):
        s.cell(row=r, column=1, value=name).font = base
        for c, (_, k) in enumerate(cols[1:], 2):
            v = rw[k]
            x = s.cell(row=r, column=c, value=float(v) if np.isfinite(v) else None); x.font = base
            x.number_format = "0" if k == "n_firms" else "0.00" if k in ("beta_unlevered_cash", "de_ratio", "sales_to_capital") else "0.0%"
    s.column_dimensions["A"].width = 38
    # results
    if "DCF Results" in wb.sheetnames:
        del wb["DCF Results"]
    s = wb.create_sheet("DCF Results")
    s["A1"] = "Nasdaq-100 DCF: Results (written by the pipeline)"; s["A1"].font = title
    s["A2"] = f"Prices as of {mkt['as_of']}. Money in USD billions except per-share values. Change assumptions in DCF Inputs / DCF Universe."
    heads = [("Ticker", "ticker"), ("Company", "company"), ("Industry", "industry"), ("Confidence", "confidence"),
             ("Price", "price"), ("DCF value / share", "value"), ("Upside", "upside"), ("Implied growth", "implied_growth"),
             ("Market cap ($bn)", "market_cap_bn"),
             ("Revenue TTM ($bn)", "i:rev0_bn"), ("Starting op margin", "i:m_start"), ("Target margin", "i:mT"), ("Growth yrs 1-5", "i:g1"),
             ("Terminal growth", "i:gT"), ("Effective tax", "i:tax_eff"), ("Marginal tax", "i:tax_marg"), ("Sales/capital", "i:s2c"),
             ("Risk-free", "i:rf"), ("ERP", "i:erp"), ("Country risk premium", "i:crp"), ("Unlevered beta", "i:beta_u"), ("D/E", "i:de"), ("Levered beta", "i:beta"),
             ("Cost of equity", "i:ke"), ("Synthetic rating", "i:rating"), ("Pre-tax cost of debt", "i:kd"),
             ("Debt weight", "i:wd"), ("WACC", "i:wacc"), ("Stable WACC", "i:wacc_st"), ("Terminal ROIC", "i:roic_T"),
             ("Debt ($bn)", "i:debt_bn"), ("Cash ($bn)", "i:cash_bn"), ("Minority ($bn)", "i:minority_bn"),
             ("Shares (m)", "i:shares_m"), ("High-growth years", "i:high_years"), ("Forecast years", "i:years"),
             ("EV ($bn)", "ev_bn"), ("Flags", "flags")]
    for c, (h, _) in enumerate(heads, 1):
        x = s.cell(row=4, column=c, value=h); x.font = hdr; x.fill = hfill; x.alignment = Alignment(wrap_text=True, vertical="center")
    pct_keys = {"upside", "implied_growth", "i:m_start", "i:mT", "i:g1", "i:gT", "i:tax_eff", "i:tax_marg", "i:rf", "i:erp", "i:ke",
                "i:kd", "i:wd", "i:wacc", "i:wacc_st", "i:roic_T", "i:crp"}
    rows = sorted([r for r in results if r.get("value") is not None], key=lambda r: r["ticker"])
    for ri, r in enumerate(rows, 5):
        for c, (_, k) in enumerate(heads, 1):
            v = (r.get("inputs") or {}).get(k[2:]) if k.startswith("i:") else r.get(k)
            if k == "flags":
                v = "; ".join(v or [])
            x = s.cell(row=ri, column=c, value=v); x.font = base
            if k in pct_keys:
                x.number_format = "0.0%"
            elif isinstance(v, float):
                x.number_format = "#,##0.00"
    s.freeze_panes = "C5"
    s.column_dimensions["B"].width = 28; s.column_dimensions["C"].width = 28
    s.row_dimensions[4].height = 42
    write_model_sheet(wb, rows, len(heads))


def write_model_sheet(wb, rows: list[dict], ncols: int) -> None:
    """A live Excel DCF for one company: pick a ticker in B4; formulas pull inputs from DCF Results and rebuild the model."""
    from openpyxl.styles import Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    if "DCF Model" in wb.sheetnames:
        del wb["DCF Model"]
    s = wb.create_sheet("DCF Model")
    base, bold = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
    blue, green = Font(name="Arial", size=10, color="0000FF"), Font(name="Arial", size=10, color="008000")
    title = Font(name="Arial", size=14, bold=True)
    yfill = PatternFill("solid", fgColor="FFFF00")
    n = len(rows) + 4
    s["A1"] = "Nasdaq-100 DCF: live model for one company"; s["A1"].font = title
    s["A2"] = ("Pick a ticker in B4. Green cells pull the pipeline's inputs from DCF Results; every other number is an Excel formula, "
               "so you can type over a green cell to test your own assumption (it reverts when you re-pick the ticker).")
    s["A4"] = "Ticker"; s["A4"].font = bold
    s["B4"] = rows[0]["ticker"] if rows else "AAPL"; s["B4"].font = blue; s["B4"].fill = yfill
    dv = DataValidation(type="list", formula1=f"='DCF Results'!$A$5:$A${n}")
    s.add_data_validation(dv); dv.add("B4")
    cols = {h: i + 1 for i, h in enumerate(c.value for c in wb["DCF Results"][4][:ncols])}

    def pull(header):
        col = cols[header]
        letter = wb["DCF Results"].cell(row=4, column=col).column_letter
        return f"=INDEX('DCF Results'!${letter}$5:${letter}${n},MATCH($B$4,'DCF Results'!$A$5:$A${n},0))"
    inputs = [("Company", "Company", None), ("Price", "Price", "#,##0.00"), ("Revenue TTM ($bn)", "Revenue TTM ($bn)", "#,##0.00"),
              ("Operating margin now", "Starting op margin", "0.0%"), ("Target margin (year 10)", "Target margin", "0.0%"),
              ("Growth years 1-5", "Growth yrs 1-5", "0.0%"), ("Terminal growth", "Terminal growth", "0.0%"),
              ("Effective tax rate", "Effective tax", "0.0%"), ("Marginal tax rate", "Marginal tax", "0.0%"),
              ("Sales / capital", "Sales/capital", "0.00"), ("Risk-free rate", "Risk-free", "0.00%"), ("Equity risk premium", "ERP", "0.00%"),
              ("Country risk premium", "Country risk premium", "0.00%"),
              ("Unlevered beta", "Unlevered beta", "0.00"), ("Debt / equity (market)", "D/E", "0.00"),
              ("Pre-tax cost of debt", "Pre-tax cost of debt", "0.00%"), ("Debt weight", "Debt weight", "0.0%"),
              ("Stable WACC", "Stable WACC", "0.00%"), ("Terminal ROIC", "Terminal ROIC", "0.0%"), ("Debt ($bn)", "Debt ($bn)", "#,##0.00"),
              ("Cash ($bn)", "Cash ($bn)", "#,##0.00"), ("Minority interests ($bn)", "Minority ($bn)", "#,##0.00"),
              ("Shares (m)", "Shares (m)", "#,##0.0"), ("High-growth years", "High-growth years", "0"), ("Forecast years", "Forecast years", "0")]
    ref = {}
    for i, (lab, head, fmt) in enumerate(inputs):
        r = 6 + i
        s.cell(row=r, column=1, value=lab).font = base
        c = s.cell(row=r, column=2, value=pull(head)); c.font = green
        if fmt:
            c.number_format = fmt
        ref[lab] = f"$B${r}"
    r = 6 + len(inputs) + 1
    s.cell(row=r, column=1, value="Cost of capital").font = bold
    calc = [("Levered beta", f"={ref['Unlevered beta']}*(1+(1-{ref['Marginal tax rate']})*{ref['Debt / equity (market)']})", "0.00"),
            ("Cost of equity", None, "0.00%"), ("After-tax cost of debt", f"={ref['Pre-tax cost of debt']}*(1-{ref['Marginal tax rate']})", "0.00%"),
            ("WACC (years 1-5)", None, "0.00%")]
    for i, (lab, fml, fmt) in enumerate(calc):
        rr = r + 1 + i
        s.cell(row=rr, column=1, value=lab).font = base
        ref[lab] = f"$B${rr}"
        if lab == "Cost of equity":
            fml = f"={ref['Risk-free rate']}+{ref['Levered beta']}*{ref['Equity risk premium']}+{ref['Country risk premium']}"
        if lab == "WACC (years 1-5)":
            fml = f"=(1-{ref['Debt weight']})*{ref['Cost of equity']}+{ref['Debt weight']}*{ref['After-tax cost of debt']}"
        c = s.cell(row=rr, column=2, value=fml); c.font = base; c.number_format = fmt
    # projection table
    top = r + len(calc) + 3
    s.cell(row=top - 1, column=1, value="Projection ($bn)").font = bold
    labels = ["Year", "Growth", "Revenue", "Operating margin", "EBIT", "Tax rate", "NOPAT", "Reinvestment", "FCFF", "WACC",
              "Discount factor", "PV of FCFF"]
    for i, lab in enumerate(labels):
        s.cell(row=top + i, column=1, value=lab).font = bold if i == 0 else base
    H, N = ref["High-growth years"], ref["Forecast years"]
    for k in range(0, 11):
        col = 2 + k
        L = s.cell(row=1, column=col).column_letter
        P_ = s.cell(row=1, column=col - 1).column_letter
        yr = f"{L}${top}"
        s.cell(row=top, column=col, value=k).font = bold
        fade = f"IF({yr}>{H},({yr}-{H})/({N}-{H}),0)"
        if k == 0:
            s.cell(row=top + 2, column=col, value=f"={ref['Revenue TTM ($bn)']}")
            s.cell(row=top + 3, column=col, value=f"={ref['Operating margin now']}")
            s.cell(row=top + 4, column=col, value=f"={L}{top + 2}*{L}{top + 3}")
            s.cell(row=top + 10, column=col, value=1)
        else:
            s.cell(row=top + 1, column=col, value=f"={ref['Growth years 1-5']}-({ref['Growth years 1-5']}-{ref['Terminal growth']})*{fade}")
            s.cell(row=top + 2, column=col, value=f"={P_}{top + 2}*(1+{L}{top + 1})")
            s.cell(row=top + 3, column=col, value=f"={ref['Operating margin now']}+({ref['Target margin (year 10)']}-{ref['Operating margin now']})*{yr}/{N}")
            s.cell(row=top + 4, column=col, value=f"={L}{top + 2}*{L}{top + 3}")
            s.cell(row=top + 5, column=col, value=f"={ref['Effective tax rate']}+({ref['Marginal tax rate']}-{ref['Effective tax rate']})*{fade}")
            s.cell(row=top + 6, column=col, value=f"=IF({L}{top + 4}>0,{L}{top + 4}*(1-{L}{top + 5}),{L}{top + 4})")
            s.cell(row=top + 7, column=col, value=f"=({L}{top + 2}-{P_}{top + 2})/{ref['Sales / capital']}")
            s.cell(row=top + 8, column=col, value=f"={L}{top + 6}-{L}{top + 7}")
            s.cell(row=top + 9, column=col, value=f"={ref['WACC (years 1-5)']}+({ref['Stable WACC']}-{ref['WACC (years 1-5)']})*{fade}")
            s.cell(row=top + 10, column=col, value=f"={P_}{top + 10}/(1+{L}{top + 9})")
            s.cell(row=top + 11, column=col, value=f"={L}{top + 8}*{L}{top + 10}")
        for i, fmt in zip(range(1, 12), ["0.0%", "#,##0.00", "0.0%", "#,##0.00", "0.0%", "#,##0.00", "#,##0.00", "#,##0.00", "0.00%", "0.0000", "#,##0.00"]):
            c = s.cell(row=top + i, column=col); c.number_format = fmt; c.font = base
    last = s.cell(row=1, column=12).column_letter     # year 10 column (L)
    v = top + 14
    s.cell(row=v - 1, column=1, value="Valuation ($bn unless noted)").font = bold
    val = [("Revenue year 11", f"={last}{top + 2}*(1+{ref['Terminal growth']})", "#,##0.00"),
           ("EBIT year 11", None, "#,##0.00"), ("NOPAT year 11", None, "#,##0.00"),
           ("Terminal reinvestment rate (g / ROIC)", f"={ref['Terminal growth']}/{ref['Terminal ROIC']}", "0.0%"),
           ("FCFF year 11", None, "#,##0.00"), ("Terminal value (year 10)", None, "#,##0.00"),
           ("PV of terminal value", None, "#,##0.00"), ("PV of FCFF years 1-10", f"=SUM(C{top + 11}:{last}{top + 11})", "#,##0.00"),
           ("Enterprise value", None, "#,##0.00"), ("Less debt", f"={ref['Debt ($bn)']}", "#,##0.00"),
           ("Less minority interests", f"={ref['Minority interests ($bn)']}", "#,##0.00"), ("Plus cash", f"={ref['Cash ($bn)']}", "#,##0.00"),
           ("Equity value", None, "#,##0.00"), ("Value per share ($)", None, "#,##0.00"), ("Price ($)", f"={ref['Price']}", "#,##0.00"),
           ("Upside / (downside)", None, "0.0%"), ("Pipeline value per share (check)", pull("DCF value / share"), "#,##0.00")]
    for i, (lab, fml, fmt) in enumerate(val):
        rr = v + i
        ref[lab] = f"$B${rr}"
        s.cell(row=rr, column=1, value=lab).font = bold if lab in ("Enterprise value", "Equity value", "Value per share ($)") else base
        if lab == "EBIT year 11":
            fml = f"={ref['Revenue year 11']}*{ref['Target margin (year 10)']}"
        elif lab == "NOPAT year 11":
            fml = f"=IF({ref['EBIT year 11']}>0,{ref['EBIT year 11']}*(1-{ref['Marginal tax rate']}),{ref['EBIT year 11']})"
        elif lab == "FCFF year 11":
            fml = f"={ref['NOPAT year 11']}*(1-{ref['Terminal reinvestment rate (g / ROIC)']})"
        elif lab == "Terminal value (year 10)":
            fml = f"={ref['FCFF year 11']}/({ref['Stable WACC']}-{ref['Terminal growth']})"
        elif lab == "PV of terminal value":
            fml = f"={ref['Terminal value (year 10)']}*{last}{top + 10}"
        elif lab == "Enterprise value":
            fml = f"={ref['PV of FCFF years 1-10']}+{ref['PV of terminal value']}"
        elif lab == "Equity value":
            fml = f"={ref['Enterprise value']}-{ref['Less debt']}-{ref['Less minority interests']}+{ref['Plus cash']}"
        elif lab == "Value per share ($)":
            fml = f"={ref['Equity value']}*1000/{ref['Shares (m)']}"
        elif lab == "Upside / (downside)":
            fml = f"={ref['Value per share ($)']}/{ref['Price ($)']}-1"
        c = s.cell(row=rr, column=2, value=fml); c.number_format = fmt
        c.font = green if lab.startswith("Pipeline") else base
    s.column_dimensions["A"].width = 38
    for k in range(2, 13):
        s.column_dimensions[s.cell(row=1, column=k).column_letter].width = 12


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-excel", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    now_ny = pd.Timestamp.now(tz="America/New_York")
    if now_ny.weekday() >= 5 and not args.force:
        print(f"{now_ny:%A}: no weekend updates. Use --force to run anyway.")
        return 0

    ndx = nasdaq100()
    wb = load_workbook(WORKBOOK)
    ensure_sheets(wb, ndx)
    P, uni = read_sheets(wb)
    uni = [u for u in uni if u["include"]]
    if args.only:
        keep = {x.strip().upper() for x in args.only.split(",")}
        uni = [u for u in uni if u["ticker"] in keep]
    ndx_rows = {r["ticker"]: r for r in ndx.to_dict("records")}

    _log("Industry data (Damodaran) ...")
    ind = damodaran.industries()
    erp = damodaran.implied_erp()
    ratings = damodaran.rating_table()
    dgs10 = src.fred("DGS10").dropna()
    rf = P["rf_override"] if P["rf_override"] is not None else float(dgs10.iloc[-1]) / 100
    mkt = {"rf": rf, "rf_date": "override" if P["rf_override"] is not None else f"FRED DGS10, {dgs10.index[-1]:%Y-%m-%d}",
           "erp": P["erp_override"] if P["erp_override"] is not None else erp["erp"],
           "erp_src": "override" if P["erp_override"] is not None else f"Damodaran implied ERP, {erp['measure']}, {erp['as_of']}",
           "ratings": ratings, "crp": damodaran.country_premiums(),
           "rf_hist": dgs10, "erp_hist": damodaran.implied_erp_history()}

    ciks = sec.cik_map() if sec.available() else {}
    if not sec.available():
        _log("NOTE: SEC_USER_AGENT is not set; using cached SEC data only.")
    tickers = [u["ticker"] for u in uni if u["ticker"] not in ALIAS]
    close, adj = prices(tickers + [a for a in ALIAS if a in {u["ticker"] for u in uni}])
    mkt["splits"] = splits()
    mkt["as_of"] = close.index.max().strftime("%Y-%m-%d")

    # exchange rates for foreign filers: detect currencies from the cached/updated facts first
    fx = {"USD": 1.0}
    wiki = wiki_summaries(ndx[ndx["ticker"].isin([u["ticker"] for u in uni])])

    results = []
    for u in uni:
        t = u["ticker"]
        if t in ALIAS:
            continue
        _log(f"{t} ...")
        try:
            cik = ciks.get(t)
            # make sure the needed FX rate is loaded before converting
            prof = sf.submissions(t, cik) if cik else {"reports": []}
            latest = prof["reports"][0]["filed"] if prof.get("reports") else None
            ff = sf.facts(t, cik, latest)
            if len(ff):
                cur = sf.reporting_currency(ff)
                if cur not in fx and cur in FX_SERIES:
                    sid, inv = FX_SERIES[cur]
                    s_ = src.fred(sid).dropna()
                    fx[cur] = (1 / float(s_.iloc[-1])) if inv else float(s_.iloc[-1])
            u["_prof"], u["_facts"] = prof, ff
            c = company(u, P, ind, mkt, close, adj, ciks, fx, wiki, ndx_rows.get(t, {}))
            if c.get("value") is not None:
                c["outlook"] = outlook(c)
            results.append(c)
            if c.get("value") is not None:
                _log(f"  {t:6} {c['confidence']:6} price {c['price']:>9.2f}  value {c['value']:>9.2f}  upside {c['upside'] * 100:6.1f}%  "
                     f"g1 {c['inputs']['g1'] * 100:5.1f}%  mT {c['inputs']['mT'] * 100:5.1f}%  WACC {c['inputs']['wacc'] * 100:4.1f}%")
            else:
                _log(f"  {t:6} not modeled: {'; '.join(c['flags'])}")
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            results.append({"ticker": t, "company": u["company"], "industry": u["industry"], "confidence": "none",
                            "flags": [f"Model error: {type(e).__name__}: {e}"]})

    # aliases (second share classes) reuse the model, with their own price
    by_t = {r["ticker"]: r for r in results}
    for a_, main_t in ALIAS.items():
        if a_ in {u["ticker"] for u in uni} and main_t in by_t and by_t[main_t].get("value") is not None and a_ in close:
            m = by_t[main_t]
            px = float(close[a_].dropna().iloc[-1])
            results.append({"ticker": a_, "alias_of": main_t, "company": ndx_rows.get(a_, {}).get("company", m["company"]),
                            "industry": m["industry"], "confidence": m["confidence"], "price": _f(px, 2), "value": m["value"],
                            "upside": _f(m["value"] / px - 1), "market_cap_bn": None, "flags": [f"Second share class of {main_t}: same model"]})

    ranked = [r for r in results if r.get("value") is not None and r["confidence"] in ("high", "medium") and not r.get("alias_of")
              and r.get("industry") not in SPECIAL_INDUSTRY]
    ranked.sort(key=lambda r: r["upside"], reverse=True)
    under, over = [r["ticker"] for r in ranked[:3]], [r["ticker"] for r in ranked[::-1][:3]]

    # outputs
    summary_keys = ["ticker", "company", "industry", "icb", "confidence", "price", "value", "upside", "market_cap_bn",
                    "implied_growth", "alias_of", "flags"]
    companies = []
    for r in sorted(results, key=lambda r: r["ticker"]):
        srow = {k: r.get(k) for k in summary_keys}
        if r.get("inputs"):
            srow.update({"wacc": r["inputs"]["wacc"], "g1": r["inputs"]["g1"], "m0": r["inputs"]["m0"], "mT": r["inputs"]["mT"]})
        companies.append(srow)
        if r.get("value") is not None and not r.get("alias_of"):
            det = {k: v for k, v in r.items() if not k.startswith("_")}
            (DETAIL_DIR / f"{r['ticker']}.json").write_text(json.dumps(det, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    payload = {
        "dashboard": "Nasdaq-100 DCF", "as_of": mkt["as_of"], "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "params": {**{k: P[k] for k in P_KEYS}, "rf": _f(mkt["rf"]), "rf_src": mkt["rf_date"], "erp": _f(mkt["erp"]), "erp_src": mkt["erp_src"]},
        "ranking": {"under": under, "over": over, "n_ranked": len(ranked)},
        "counts": {"total": len(results), "modeled": sum(r.get("value") is not None for r in results),
                   "high": sum(r.get("confidence") == "high" for r in results), "medium": sum(r.get("confidence") == "medium" for r in results),
                   "low": sum(r.get("confidence") == "low" for r in results), "none": sum(r.get("confidence") == "none" for r in results)},
        "companies": companies,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    OUT_JS.write_text("window.NDX_DCF = " + json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + ";\n", encoding="utf-8")
    _log(f"\nTop 3 undervalued: {under}\nTop 3 overvalued: {over}\n"
         f"Modeled {payload['counts']['modeled']}/{payload['counts']['total']} (high {payload['counts']['high']}, "
         f"medium {payload['counts']['medium']}, low {payload['counts']['low']}, none {payload['counts']['none']})")
    if not args.no_excel and not args.only:
        write_workbook(wb, [r for r in results if not r.get("alias_of")], P, mkt, ind)
        wb.save(WORKBOOK)
        _log("Excel saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
