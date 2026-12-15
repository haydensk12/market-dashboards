"""Backtest of the Fixed-Income Market Sentiment Index scoring method, 2013-2026.

    py pipeline/backtest_fixed_income.py              (writes JSON for the site + Backtest sheet in the workbook)
    py pipeline/backtest_fixed_income.py --no-excel

Questions it answers
  1. Does the index fall into Fear during known bond-market stress episodes, and stay out of it in calm periods?
  2. Which scoring method does that best: the original (normal curve, std window = MA window), revision 1,
     revision 2, or the live method (with dealer takedown, foreign holdings and leveraged loans)?
     Each change is also tested on its own, against the NFCI as an outside benchmark, and before vs after 2020.
  3. For each indicator, which moving-average window separates stress from calm best?

Honest limits (also printed on the backtest page)
  * FRED serves only ~3 years of ICE BofA spread data, so the three credit-spread indicators use long-history
    stand-ins in the backtest: Moody's Baa - 10Y Treasury (IG), Moody's Baa - Aaa (quality spread), and the 63-day
    return of HYG minus IEF (high yield). Their agreement with the ICE series over 2023-2026 is reported.
  * SOFR starts in April 2018, so the funding indicator only enters the backtest from 2019.
  * Episode dates are labeled by hand from well-known events; results depend on those labels.
  * Every rolling statistic and percentile uses only data available on that day (no look-ahead).
"""
from __future__ import annotations

import argparse
import json
import sys
from bisect import bisect_left, bisect_right, insort
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import sources as src  # noqa: E402
from common.scoring import (HIGH_CONF, HIGH_FEAR, TIE_TOL, TWO_SIDED, normal_score,  # noqa: E402
                            percentile_scores, rating, rolling_stats)
from common.scoring import expanding_percentile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "Project Work.xlsx"
OUT_JSON = ROOT / "data" / "processed" / "fixed_income_backtest.json"
SITE_JS = ROOT / "site" / "data" / "fixed_income_backtest.js"

DUR, CRED = "Duration / Rates", "Credit / Risk Appetite"
EVAL_START = "2013-01-01"

IND = {  # id: (name, dimension, direction). IDs match the live dashboard; X* were removed on 2026-12-15.
    "D1": ("MOVE Index", DUR, HIGH_FEAR),
    "D2": ("10Y TIPS Real Yield", DUR, HIGH_FEAR),
    "D3": ("10Y Treasury Term Premium", DUR, HIGH_FEAR),
    "D4": ("Treasury Auction Dealer Takedown", DUR, HIGH_FEAR),
    "D5": ("Foreign Official Treasury Holdings", DUR, HIGH_CONF),
    "X1": ("5s30s Treasury Spread (removed)", DUR, TWO_SIDED),
    "X2": ("Auction Bid-to-Cover (removed)", DUR, HIGH_CONF),
    "C1": ("High Yield (proxy: HYG vs IEF 63d return)", CRED, HIGH_FEAR),
    "C2": ("Investment Grade (proxy: Moody's Baa - 10Y)", CRED, HIGH_FEAR),
    "C3": ("Quality spread (proxy: Moody's Baa - Aaa)", CRED, HIGH_FEAR),
    "C4": ("Safe-Haven Demand", CRED, HIGH_FEAR),
    "C5": ("Funding Stress (SOFR - IORB)", CRED, HIGH_FEAR),
    "C6": ("Leveraged Loans (BKLN price)", CRED, HIGH_CONF),
    "X3": ("Leveraged Loans, total return (replaced)", CRED, HIGH_CONF),
}
ORIG_WINDOWS = {"D1": 125, "D2": 125, "D3": 365, "D4": 365, "D5": 365, "X1": 1000, "X2": 365,
                "C1": 365, "C2": 365, "C3": 365, "C4": 365, "C5": 365, "C6": 365, "X3": 365}
REV1_WINDOWS = {**ORIG_WINDOWS, "C4": 125, "C5": 125}
LIVE_WINDOWS = ORIG_WINDOWS
LIVE = "LIVE"

CREDIT5 = ["C1", "C2", "C3", "C4", "C5"]
SET_ORIG = ["D1", "D2", "X1", "D3", "X2"] + CREDIT5          # original 10 (bond fund flows never had data)
SET_R2 = ["D1", "D2", "D3", "X2"] + CREDIT5                  # revision 2: 5s30s removed
SET_LIVE = ["D1", "D2", "D3", "D4", "D5"] + CREDIT5 + ["C6"]  # live: takedown, foreign holdings, leveraged loans

VARIANTS = {
    "V0": {"label": "Original method", "short": "Original",
           "desc": "Original 10 indicators and windows; std window = MA window; normal-curve scores",
           "ids": SET_ORIG, "windows": ORIG_WINDOWS, "std": None, "scoring": "normal"},
    "V1": {"label": "Revision 1 windows + 3-year std (normal curve)", "short": "Rev 1, normal",
           "desc": "Safe-haven and funding at 125 days; 3-year std window; normal-curve scores",
           "ids": SET_ORIG, "windows": REV1_WINDOWS, "std": 756, "scoring": "normal"},
    "V2": {"label": "Original windows + percentile", "short": "Percentile only",
           "desc": "Original indicators and windows; std window = MA window; historical-percentile scores",
           "ids": SET_ORIG, "windows": ORIG_WINDOWS, "std": None, "scoring": "percentile"},
    "V3": {"label": "Revision 1", "short": "Revision 1",
           "desc": "Safe-haven and funding at 125 days, 5s30s included; 3-year std; percentile scores",
           "ids": SET_ORIG, "windows": REV1_WINDOWS, "std": 756, "scoring": "percentile"},
    "V4": {"label": "Revision 1, safe-haven and funding back at 365 days", "short": "Rev 1, 365-day windows",
           "desc": "As revision 1 with the original 365-day windows (5s30s still included)",
           "ids": SET_ORIG, "windows": ORIG_WINDOWS, "std": 756, "scoring": "percentile"},
    "V5": {"label": "Revision 1 without 5s30s", "short": "Rev 1, no 5s30s",
           "desc": "As revision 1 with the 5s30s curve indicator removed (125-day windows kept)",
           "ids": [i for i in SET_ORIG if i != "X1"], "windows": REV1_WINDOWS, "std": 756, "scoring": "percentile"},
    "R2": {"label": "Revision 2", "short": "Revision 2",
           "desc": "Original windows, 5s30s removed, bid-to-cover kept; 3-year std; percentile scores (9 indicators)",
           "ids": SET_R2, "windows": ORIG_WINDOWS, "std": 756, "scoring": "percentile"},
    "A1": {"label": "Revision 2, dealer takedown instead of bid-to-cover", "short": "+ Dealer takedown",
           "desc": "Revision 2 with bid-to-cover swapped for primary dealer takedown share",
           "ids": [i for i in SET_R2 if i != "X2"] + ["D4"], "windows": ORIG_WINDOWS, "std": 756, "scoring": "percentile"},
    "A2": {"label": "Revision 2 + foreign official holdings", "short": "+ Foreign holdings",
           "desc": "Revision 2 with foreign official Treasury holdings at the Fed added",
           "ids": SET_R2 + ["D5"], "windows": ORIG_WINDOWS, "std": 756, "scoring": "percentile"},
    "A3": {"label": "Revision 2 + leveraged loans", "short": "+ Leveraged loans",
           "desc": "Revision 2 with leveraged loans (BKLN price) added",
           "ids": SET_R2 + ["C6"], "windows": ORIG_WINDOWS, "std": 756, "scoring": "percentile"},
    "P3": {"label": "Revision 3 (leveraged loans as total return)", "short": "Revision 3",
           "desc": "As live, but leveraged loans measured by BKLN total return, which drifts up with coupon income",
           "ids": [i for i in SET_LIVE if i != "C6"] + ["X3"], "windows": LIVE_WINDOWS, "std": 756, "scoring": "percentile"},
    LIVE: {"label": "Live method", "short": "Live",
           "desc": "Revision 2 with dealer takedown replacing bid-to-cover, foreign holdings added, and leveraged loans (BKLN price) added (11 indicators)",
           "ids": SET_LIVE, "windows": LIVE_WINDOWS, "std": 756, "scoring": "percentile"},
    "S1": {"label": "Live, rolling 10-year percentile", "short": "Rolling 10y pctile",
           "desc": "As live, but the percentile ranks only the last 10 years of z",
           "ids": SET_LIVE, "windows": LIVE_WINDOWS, "std": 756, "scoring": "percentile_rolling"},
    "S2": {"label": "Live, slower Duration windows (diagnostic)", "short": "Slower windows",
           "desc": "As live, with MOVE and term premium at 504 days (not adopted: picked from the sensitivity table, so it fits the past)",
           "ids": SET_LIVE, "windows": {**LIVE_WINDOWS, "D1": 504, "D3": 504}, "std": 756, "scoring": "percentile"},
}
HOLDOUT_SPLIT = "2020-01-01"   # stability check: episodes/calm periods before vs after

# Hand-labeled episodes. kind: which dimension should show fear ("both" = composite and both dimensions).
EPISODES = [
    ("Taper Tantrum", "2013-05-22", "2013-09-05", "duration"),
    ("China devaluation / commodity rout", "2015-08-11", "2015-09-30", "credit"),
    ("Energy high-yield selloff", "2015-12-01", "2016-02-29", "credit"),
    ("Q4 2018 selloff", "2018-10-03", "2018-12-31", "credit"),
    ("COVID crash", "2020-02-21", "2020-04-30", "both"),
    ("2022 rate shock I", "2022-04-01", "2022-06-30", "both"),
    ("2022 rate shock II (gilt crisis)", "2022-09-01", "2022-10-31", "both"),
    ("SVB / regional banks", "2023-03-08", "2023-04-14", "both"),
    ("Term-premium selloff", "2023-08-01", "2023-10-31", "duration"),
    ("Yen carry-trade unwind", "2024-07-31", "2024-08-15", "credit"),
    ("Tariff shock", "2025-04-02", "2025-04-30", "both"),
]
CALM = [
    ("Low-volatility 2014", "2014-01-01", "2014-06-30"),
    ("Low-volatility 2017", "2017-01-01", "2017-12-31"),
    ("Pre-COVID calm", "2019-10-01", "2020-01-31"),
    ("Post-vaccine recovery", "2021-04-01", "2021-09-30"),
]


# ----------------------------------------------------------------------------- data
def load_series() -> dict[str, pd.Series]:
    as_of = src.yahoo_close("SPY").index.max()
    bdays = pd.bdate_range("2000-01-03", as_of)
    ief, spy, hyg = src.yahoo_close("IEF"), src.yahoo_close("SPY"), src.yahoo_close("HYG")
    dgs5, dgs30 = src.fred("DGS5"), src.fred("DGS30")
    sofr = src.fred("SOFR", start="2018-01-01")
    policy = pd.concat([src.fred("IOER")[: "2021-07-28"], src.fred("IORB")["2021-07-29":]]).sort_index()
    def per_auction(f):
        a10, a30 = f("10-Year"), f("30-Year")
        return pd.concat([a10.reindex(bdays, method="ffill"), a30.reindex(bdays, method="ffill")], axis=1).dropna().mean(axis=1)
    btc = per_auction(src.treasury_auction_bid_to_cover)
    takedown = per_auction(src.treasury_auction_dealer_share)
    custody = src.fred("WMTSECL1") / 1000
    custody.index = custody.index + pd.offsets.BDay(1)            # Wednesday level is published Thursday
    custody = custody.reindex(bdays, method="ffill").dropna()
    nfci = src.fred("NFCI", start="1971-01-01").dropna()
    nfci.index = nfci.index + pd.offsets.BDay(3)                  # week-ending Friday, published Wednesday
    r20 = pd.concat([ief.pct_change(20), spy.pct_change(20)], axis=1, join="inner").dropna()
    r63 = pd.concat([hyg.pct_change(63), ief.pct_change(63)], axis=1, join="inner").dropna()
    baa10y, dbaa, daaa = src.fred("BAA10Y", start="1990-01-01"), src.fred("DBAA", start="1990-01-01"), src.fred("DAAA", start="1990-01-01")
    return {
        "D1": src.yahoo_close("^MOVE"),
        "D2": src.fred("DFII10"),
        "D3": src.acm_term_premium("ACMTP10"),
        "D4": takedown,
        "D5": custody,
        "X1": ((dgs30 - dgs5) * 100).dropna(),
        "X2": btc,
        "C1": -(r63.iloc[:, 0] - r63.iloc[:, 1]) * 100,   # HY underperformance vs Treasuries (high = fear)
        "C2": baa10y * 100,
        "C3": ((dbaa - daaa) * 100).dropna(),
        "C4": (r20.iloc[:, 0] - r20.iloc[:, 1]) * 100,
        "C5": ((sofr - policy) * 100).dropna(),
        "C6": src.yahoo_close("BKLN", adjusted=False),
        "X3": src.yahoo_close("BKLN"),
        "_NFCI": nfci,
        "_VIX": src.fred("VIXCLS", start="1990-01-01"),
        "_ICE_HY": src.fred("BAMLH0A0HYM2") * 100, "_ICE_IG": src.fred("BAMLC0A0CM") * 100,
        "_ICE_CCC_BB": ((src.fred("BAMLH0A3HYC") - src.fred("BAMLH0A1HYBB")) * 100).dropna(),
    }


# ----------------------------------------------------------------------------- scoring variants
def rolling_percentile(x: pd.Series, lookback: int) -> tuple[pd.Series, pd.Series]:
    vals = x.dropna().values
    window: list[float] = []
    F, n = np.empty(len(vals)), np.empty(len(vals))
    for i, v in enumerate(vals):
        insort(window, v)
        if len(window) > lookback:
            old = vals[i - lookback]
            del window[bisect_left(window, old)]
        F[i] = bisect_right(window, v + TIE_TOL) / len(window)
        n[i] = len(window)
    idx = x.dropna().index
    return pd.Series(F, index=idx), pd.Series(n, index=idx)


def indicator_score(series, window, direction, std, scoring) -> pd.Series:
    std_window, std_min = (window, window) if std is None else (std, 252)
    z = rolling_stats(series, window, std_window, std_min)["z"].dropna()
    if z.empty:
        return z
    if scoring == "normal":
        return normal_score(z, direction, 3.0)
    if scoring == "percentile":
        return percentile_scores(z, direction, 3.0, 252)["score"]
    basis = z.abs() if direction == TWO_SIDED else z
    F, n = rolling_percentile(basis, 2520)
    pct = 100 * F if direction == HIGH_CONF else 100 * (1 - F)
    return pct.where(n >= 252, normal_score(z, direction, 3.0))


def build_index(series, variant) -> pd.DataFrame:
    v = VARIANTS[variant]
    scores = {iid: indicator_score(series[iid], v["windows"][iid], IND[iid][2], v["std"], v["scoring"])
              for iid in v["ids"]}
    end = max(s.index.max() for s in scores.values() if len(s))
    bd = pd.bdate_range("2004-01-01", end)
    df = pd.DataFrame({k: s.reindex(bd, method="ffill", limit=5) for k, s in scores.items()})
    for dim in (DUR, CRED):
        cols = [k for k in IND if IND[k][1] == dim and k in df.columns]
        avail = df[cols].notna().sum(axis=1)
        df[dim] = df[cols].mean(axis=1).where(avail >= 3)
    df["Composite"] = (df[DUR] + df[CRED]) / 2
    return df


# ----------------------------------------------------------------------------- metrics
def mask_for(index, periods):
    m = pd.Series(False, index=index)
    for p in periods:
        m |= (index >= p[1]) & (index <= p[2])
    return m


def auc_lower(stress: pd.Series, other: pd.Series) -> float:
    """P(score on a stress day < score on an other day); 0.5 = no skill, 1.0 = perfect."""
    stress, other = stress.dropna(), other.dropna()
    if not len(stress) or not len(other):
        return float("nan")
    allv = pd.concat([stress, other], ignore_index=True)
    ranks = allv.rank(method="average")
    r_other = ranks.iloc[len(stress):].sum()
    n1, n0 = len(other), len(stress)
    u_other = r_other - n1 * (n1 + 1) / 2   # # pairs where other > stress
    return float(u_other / (n0 * n1))


def episodes_for(column):
    if column == "Composite":
        return EPISODES
    kind = "duration" if column == DUR else "credit"
    return [e for e in EPISODES if e[3] in (kind, "both")]


def evaluate(df: pd.DataFrame, column: str, common_idx) -> dict:
    s = df[column].reindex(common_idx)
    eps = episodes_for(column)
    stress = mask_for(s.index, eps)
    calm = mask_for(s.index, CALM)
    rows = []
    for name, a, b, kind in eps:
        w = s[a:b].dropna()
        if w.empty:
            rows.append({"episode": name, "start": a, "end": b, "kind": kind, "covered": False})
            continue
        below45 = w[w < 45]
        rows.append({
            "episode": name, "start": a, "end": b, "kind": kind, "covered": True,
            "min": round(float(w.min()), 1), "mean": round(float(w.mean()), 1),
            "min_date": w.idxmin().strftime("%Y-%m-%d"),
            "days_to_fear": int(len(pd.bdate_range(a, below45.index[0])) - 1) if len(below45) else None,
            "hit_fear": bool(w.min() < 45), "hit_extreme": bool(w.min() < 25),
        })
    covered = [r for r in rows if r["covered"]]
    daily = s.dropna()
    # Robustness: AUC with each episode left out in turn.
    loo = []
    for i in range(len(eps)):
        rest = [e for j, e in enumerate(eps) if j != i]
        loo.append(auc_lower(s[mask_for(s.index, rest)], s[calm]))
    d2f = [r["days_to_fear"] for r in covered if r.get("days_to_fear") is not None]
    early = [e for e in eps if e[1] < HOLDOUT_SPLIT]
    late = [e for e in eps if e[1] >= HOLDOUT_SPLIT]
    calm_early = mask_for(s.index, [c for c in CALM if c[1] < HOLDOUT_SPLIT])
    calm_late = mask_for(s.index, [c for c in CALM if c[1] >= HOLDOUT_SPLIT])
    return {
        "auc_early": round(auc_lower(s[mask_for(s.index, early)], s[calm_early]), 3),
        "auc_late": round(auc_lower(s[mask_for(s.index, late)], s[calm_late]), 3),
        "n_early": len(early), "n_late": len(late),
        "auc_vs_calm": round(auc_lower(s[stress], s[calm]), 3),
        "auc_vs_rest": round(auc_lower(s[stress], s[~stress]), 3),
        "stress_mean": round(float(s[stress].mean()), 1),
        "calm_mean": round(float(s[calm].mean()), 1),
        "hit_fear": sum(r["hit_fear"] for r in covered), "hit_extreme": sum(r["hit_extreme"] for r in covered),
        "episodes": len(covered),
        "false_extreme_calm": round(100 * float((s[calm] < 25).mean()), 1),
        "false_fear_calm": round(100 * float((s[calm] < 45).mean()), 1),
        "noise": round(float(daily.diff().abs().mean()), 2),
        "auc_loo_min": round(float(np.nanmin(loo)), 3), "auc_loo_max": round(float(np.nanmax(loo)), 3),
        "avg_days_to_fear": round(float(np.mean(d2f)), 1) if d2f else None,
        "band_share": {lab: round(100 * float(((daily >= lo) & (daily < hi)).mean()), 1)
                       for lab, lo, hi in [("Extreme Fear", 0, 25), ("Fear", 25, 45), ("Neutral", 45, 55),
                                           ("Confidence", 55, 75), ("Extreme Confidence", 75, 100.01)]},
        "episode_rows": rows,
    }


def saturation(df, common_idx) -> float:
    ind = df[[k for k in IND if k in df.columns]].reindex(common_idx)
    vals = ind.values[np.isfinite(ind.values)]
    return round(100 * float(((vals < 1) | (vals > 99)).mean()), 1)


# ----------------------------------------------------------------------------- run
def run():
    series = load_series()
    print("Building indices for", len(VARIANTS), "variants ...", flush=True)
    idx = {k: build_index(series, k) for k in VARIANTS}
    common = None
    for df in idx.values():
        ok = df["Composite"].dropna().index
        common = ok if common is None else common.intersection(ok)
    common = common[common >= EVAL_START]
    print(f"Evaluation window: {common.min():%Y-%m-%d} to {common.max():%Y-%m-%d} ({len(common)} days)", flush=True)

    vix = series["_VIX"].reindex(common, method="ffill")
    nf = series["_NFCI"]
    F, _ = expanding_percentile(nf)
    nfci_score = (100 * (1 - F)).reindex(pd.bdate_range(nf.index.min(), common.max()), method="ffill").reindex(common)
    bench_df = pd.DataFrame({"Composite": nfci_score})
    benchmark = {"label": "Benchmark: Chicago Fed NFCI", "short": "NFCI",
                 "desc": "NFCI as a 0-100 score: 100 x (1 - historical percentile since 1971), dated by publication",
                 "composite": evaluate(bench_df, "Composite", common)}
    b = benchmark["composite"]
    print(f"  NFCI benchmark        AUC calm {b['auc_vs_calm']:.3f}  hits<45 {b['hit_fear']}/{b['episodes']}  "
          f"<25 {b['hit_extreme']}/{b['episodes']}  calm<25 {b['false_extreme_calm']}%  early {b['auc_early']:.3f} late {b['auc_late']:.3f}", flush=True)
    results = {}
    for k, df in idx.items():
        results[k] = {
            "label": VARIANTS[k]["label"], "short": VARIANTS[k]["short"], "desc": VARIANTS[k]["desc"],
            "composite": evaluate(df, "Composite", common),
            "duration": evaluate(df, DUR, common),
            "credit": evaluate(df, CRED, common),
            "saturation_pct": saturation(df, common),
            "corr_vix": round(float(df["Composite"].reindex(common).corr(vix)), 2),
            "corr_nfci": round(float(df["Composite"].reindex(common).corr(nfci_score)), 2),
            "ids": VARIANTS[k]["ids"],
            "latest": {c: round(float(df[c].dropna().iloc[-1]), 1) for c in ("Composite", DUR, CRED)},
        }
        r = results[k]["composite"]
        print(f"  {k} {VARIANTS[k]['short']:<20} AUC calm {r['auc_vs_calm']:.3f}  rest {r['auc_vs_rest']:.3f}  "
              f"hits<45 {r['hit_fear']}/{r['episodes']}  <25 {r['hit_extreme']}/{r['episodes']}  "
              f"calm<25 {r['false_extreme_calm']}%  sat {results[k]['saturation_pct']}%  noise {r['noise']}  "
              f"LOO {r['auc_loo_min']:.3f}-{r['auc_loo_max']:.3f}  d2f {r['avg_days_to_fear']}  "
              f"dur {results[k]['duration']['auc_vs_calm']:.3f} cred {results[k]['credit']['auc_vs_calm']:.3f}  "
              f"early {r['auc_early']:.3f} late {r['auc_late']:.3f}  nfci r {results[k]['corr_nfci']}", flush=True)

    # Per-indicator window sensitivity (live scoring), AUC vs calm on that indicator's dimension episodes.
    print("Window sensitivity ...", flush=True)
    windows = [63, 125, 252, 365, 504, 1000]
    sens = []
    for iid, (name, dim, direction) in IND.items():
        eps = episodes_for(dim)
        row = {"id": iid, "name": name, "dimension": dim, "current": LIVE_WINDOWS[iid] if iid in SET_LIVE else None, "auc": {}}
        for w in windows:
            s = indicator_score(series[iid], w, direction, 756, "percentile")
            s = s.reindex(pd.bdate_range(s.index.min(), s.index.max()), method="ffill", limit=5).reindex(common)
            row["auc"][str(w)] = round(auc_lower(s[mask_for(s.index, eps)], s[mask_for(s.index, CALM)]), 3)
        best = max(row["auc"], key=lambda k: -1 if np.isnan(row["auc"][k]) else row["auc"][k])
        row["best"] = int(best)
        sens.append(row)
        print(f"  {iid} " + "  ".join(f"{w}:{row['auc'][str(w)]:.2f}" for w in windows) + f"  best {best} (now {row['current']})", flush=True)

    # Proxy validation over the ICE overlap.
    def corr(a, b, how="level"):
        x = pd.concat([a, b], axis=1, join="inner").dropna()
        if how == "chg20":
            x = x.diff(20).dropna()
        return round(float(x.iloc[:, 0].corr(x.iloc[:, 1])), 2), int(len(x))
    hy_c, hy_n = corr(series["_ICE_HY"].diff(63), series["C1"])
    ig_c, ig_n = corr(series["_ICE_IG"], series["C2"])
    ig_c20, _ = corr(series["_ICE_IG"], series["C2"], "chg20")
    q_c, q_n = corr(series["_ICE_CCC_BB"], series["C3"])
    q_c20, _ = corr(series["_ICE_CCC_BB"], series["C3"], "chg20")
    proxy = [
        {"ice": "High Yield OAS (63-day change)", "proxy": "HYG minus IEF 63-day return (sign flipped)", "corr": hy_c, "n": hy_n, "corr20": None},
        {"ice": "Investment Grade OAS", "proxy": "Moody's Baa minus 10Y Treasury", "corr": ig_c, "n": ig_n, "corr20": ig_c20},
        {"ice": "CCC minus BB OAS", "proxy": "Moody's Baa minus Aaa", "corr": q_c, "n": q_n, "corr20": q_c20},
    ]
    prod_path = ROOT / "data" / "processed" / "fixed_income_sentiment_history.csv"
    prod_corr = None
    if prod_path.exists():
        prod = pd.read_csv(prod_path, index_col=0, parse_dates=True)
        x = pd.concat([prod[CRED], idx[LIVE][CRED]], axis=1, join="inner").dropna()
        prod_corr = {"corr": round(float(x.iloc[:, 0].corr(x.iloc[:, 1])), 2), "n": int(len(x)),
                     "mean_gap": round(float((x.iloc[:, 1] - x.iloc[:, 0]).mean()), 1)}
    print("Proxy check:", proxy, "production credit vs backtest credit:", prod_corr, flush=True)

    # Chart series (daily, evaluation window)
    chart = {"dates": [d.strftime("%Y-%m-%d") for d in common]}
    for k in ("V0", LIVE):
        for c in ("Composite", DUR, CRED):
            chart[f"{k}|{c}"] = [None if pd.isna(v) else round(float(v), 1) for v in idx[k][c].reindex(common)]
    chart["NFCI"] = [None if pd.isna(v) else round(float(v), 1) for v in nfci_score]

    payload = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "eval_start": common.min().strftime("%Y-%m-%d"), "eval_end": common.max().strftime("%Y-%m-%d"),
        "eval_days": len(common),
        "episodes": [{"name": e[0], "start": e[1], "end": e[2], "kind": e[3]} for e in EPISODES],
        "calm": [{"name": c[0], "start": c[1], "end": c[2]} for c in CALM],
        "variants": results, "benchmark": benchmark, "holdout_split": HOLDOUT_SPLIT,
        "window_sensitivity": sens, "windows": windows,
        "proxy_check": proxy, "production_vs_backtest_credit": prod_corr, "chart": chart,
    }
    return payload


def write_outputs(payload, write_excel=True):
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=1)
    OUT_JSON.write_text(text, encoding="utf-8", newline="\n")
    SITE_JS.write_text(f"window.FI_BACKTEST = {text};\n", encoding="utf-8", newline="\n")
    if not write_excel:
        return
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = load_workbook(WORKBOOK)
    if "Backtest" in wb.sheetnames:
        del wb["Backtest"]
    ws = wb.create_sheet("Backtest")
    F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)  # noqa: E731
    NAVY = PatternFill("solid", fgColor="1F3864")
    GREENF = PatternFill("solid", fgColor="E2EFDA")
    r = 1
    ws.cell(row=r, column=1, value="Backtest: scoring method comparison (values written by pipeline/backtest_fixed_income.py)").font = F(size=14, bold=True)
    r += 1
    ws.cell(row=r, column=1, value=(f"Evaluation {payload['eval_start']} to {payload['eval_end']} ({payload['eval_days']} trading days). "
                                    "AUC = probability a stress-episode day scores lower than a calm day (0.5 = no skill, 1.0 = perfect). "
                                    "Credit spreads use long-history proxies; see Proxy Check below.")).font = F(italic=True)

    def header(row, labels):
        for j, h in enumerate(labels, start=1):
            c = ws.cell(row=row, column=j, value=h)
            c.font, c.fill, c.alignment = F(bold=True, color="FFFFFF"), NAVY, Alignment(wrap_text=True, vertical="center")

    r += 2
    ws.cell(row=r, column=1, value="Method comparison (Composite)").font = F(bold=True)
    r += 1
    header(r, ["Variant", "Description", "AUC vs calm", "AUC vs all other days", "Episodes hitting Fear (<45)",
               "Episodes hitting Extreme Fear (<25)", "Calm days in Extreme Fear %", "Stress mean", "Calm mean",
               "Saturated indicator-days %", "Daily noise (avg |chg|)", "Corr. with VIX", "Duration AUC", "Credit AUC", "Composite today",
               "AUC before 2020", "AUC 2020 on", "Corr. with NFCI score"])
    for k, v in payload["variants"].items():
        r += 1
        c = v["composite"]
        vals = [f"{k} {v['label']}", v["desc"], c["auc_vs_calm"], c["auc_vs_rest"], f"{c['hit_fear']} of {c['episodes']}",
                f"{c['hit_extreme']} of {c['episodes']}", c["false_extreme_calm"], c["stress_mean"], c["calm_mean"],
                v["saturation_pct"], c["noise"], v["corr_vix"], v["duration"]["auc_vs_calm"], v["credit"]["auc_vs_calm"],
                v["latest"]["Composite"], c["auc_early"], c["auc_late"], v["corr_nfci"]]
        for j, val in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=j, value=val)
            cell.font = F(bold=(k == LIVE))
            if k == LIVE:
                cell.fill = GREENF
    bm = payload["benchmark"]
    c = bm["composite"]
    r += 1
    vals = [bm["label"], bm["desc"], c["auc_vs_calm"], c["auc_vs_rest"], f"{c['hit_fear']} of {c['episodes']}",
            f"{c['hit_extreme']} of {c['episodes']}", c["false_extreme_calm"], c["stress_mean"], c["calm_mean"],
            None, c["noise"], None, None, None, None, c["auc_early"], c["auc_late"], None]
    for j, val in enumerate(vals, start=1):
        ws.cell(row=r, column=j, value=val).font = F(italic=True)
    r += 2
    ws.cell(row=r, column=1, value="Episodes (Composite, live vs original)").font = F(bold=True)
    r += 1
    header(r, ["Episode", "Start", "End", "Type", "Original min", "Original mean", "Live min", "Live mean",
               "Live min date", "Live business days to Fear", "NFCI score min"])
    v0 = {e["episode"]: e for e in payload["variants"]["V0"]["composite"]["episode_rows"]}
    nb = {e["episode"]: e for e in payload["benchmark"]["composite"]["episode_rows"]}
    for e in payload["variants"][LIVE]["composite"]["episode_rows"]:
        r += 1
        o = v0[e["episode"]]
        vals = [e["episode"], e["start"], e["end"], e["kind"], o.get("min"), o.get("mean"), e.get("min"), e.get("mean"),
                e.get("min_date"), e.get("days_to_fear"), nb[e["episode"]].get("min")]
        for j, val in enumerate(vals, start=1):
            ws.cell(row=r, column=j, value=val).font = F()
    r += 2
    ws.cell(row=r, column=1, value="Moving-average window sensitivity (live scoring; AUC vs calm on the indicator's dimension episodes)").font = F(bold=True)
    r += 1
    header(r, ["ID", "Indicator", "Current window"] + [f"{w} days" for w in payload["windows"]] + ["Best window"])
    for row in payload["window_sensitivity"]:
        r += 1
        vals = [row["id"], row["name"], row["current"]] + [row["auc"][str(w)] for w in payload["windows"]] + [row["best"]]
        for j, val in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=j, value=val)
            cell.font = F()
            if 4 <= j < 4 + len(payload["windows"]) and payload["windows"][j - 4] == row["best"]:
                cell.font = F(bold=True)
    r += 2
    ws.cell(row=r, column=1, value="Proxy check (ICE series vs backtest stand-ins, overlapping years)").font = F(bold=True)
    r += 1
    header(r, ["ICE series", "Backtest proxy", "Correlation (levels)", "Correlation (20-day changes)", "Days"])
    for p in payload["proxy_check"]:
        r += 1
        for j, val in enumerate([p["ice"], p["proxy"], p["corr"], p["corr20"], p["n"]], start=1):
            ws.cell(row=r, column=j, value=val).font = F()
    if payload["production_vs_backtest_credit"]:
        r += 1
        pc = payload["production_vs_backtest_credit"]
        ws.cell(row=r, column=1, value=(f"Credit dimension, production (ICE) vs backtest (proxies): correlation {pc['corr']} over {pc['n']} days; "
                                        f"backtest averages {pc['mean_gap']:+} points vs production.")).font = F(italic=True)
    for col, w in zip("ABCDEFGHIJKLMNOPQR", (34, 46, 12, 12, 13, 13, 13, 11, 11, 12, 12, 11, 11, 11, 11, 11, 11, 11)):
        ws.column_dimensions[col].width = w
    try:
        wb.save(WORKBOOK)
        print("Backtest sheet written to", WORKBOOK.name)
    except PermissionError:
        print("WARNING: workbook is open; Backtest sheet not written.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-excel", action="store_true")
    a = ap.parse_args()
    write_outputs(run(), write_excel=not a.no_excel)
