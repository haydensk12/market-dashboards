"""AI Debt Health: daily pipeline.

    py pipeline/ai_debt_health.py              (skips weekends)
    py pipeline/ai_debt_health.py --force
    py pipeline/ai_debt_health.py --no-excel   (GitHub Actions)

  1. Reads the company universe (AI Universe), assumptions and thresholds (AI Indicators) from Project Work.xlsx.
  2. Downloads stock prices (Yahoo), financials and filing history (SEC EDGAR; needs SEC_USER_AGENT),
     the 5-year Treasury yield and ICE BofA IG / HY spreads (FRED).
  3. Per company: CreditGrades implied spread and distance to default (daily), market indicator scores
     (same percentile method as the fixed-income dashboard), balance-sheet ratios and threshold scores.
  4. Per tier (All AI, Hyperscalers / AI providers, Neoclouds, Data-center REITs): debt-weighted scores,
     spreads vs benchmarks, borrowing pace.
  5. Writes AI Companies / AI Scores / AI History in the workbook and site/data/ai_debt_health.json (+ .js).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import sec, sources as src  # noqa: E402
from common.credit_model import creditgrades  # noqa: E402
from common.fundamentals import quarterly_table  # noqa: E402
from common.scoring import (HIGH_CONF, HIGH_FEAR, expanding_percentile, percentile_scores,  # noqa: E402
                            rating, rolling_stats)

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "Project Work.xlsx"
JSON_OUT = ROOT / "site" / "data" / "ai_debt_health.json"
CSV_OUT = ROOT / "data" / "processed" / "ai_debt_health_history.csv"

ALL = "All AI"
TIERS = ["Hyperscalers / AI providers", "Neoclouds", "Data-center REITs"]
MKT, BS = "Market-implied credit", "Balance-sheet health"
SPEC_FIRST = 18                     # AI Indicators: spec rows 18-27
COMP_FIRST, COMP_LAST = 5, 44       # AI Companies rows
HIST_START = "2015-01-01"
SHORT_MIN = 63                     # minimum trading days for vol / short-history windows
PACE_DAYS = 90

FONT = Font(name="Arial", size=10)
HDR = Font(name="Arial", size=10, bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F3864")


def _num(x, nd=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, nd) if math.isfinite(x) else None


# ----------------------------------------------------------------------------- workbook inputs
def read_inputs(wb):
    u = wb["AI Universe"]
    universe = []
    for row in u.iter_rows(min_row=5, max_row=100, max_col=6, values_only=True):
        if not row[1]:
            if universe:
                break
            continue
        universe.append({"include": str(row[0] or "").strip().upper() == "Y", "ticker": str(row[1]).strip().upper(),
                         "company": row[2], "tier": row[3], "data_from": pd.Timestamp(row[4]) if row[4] else None,
                         "note": row[5]})
    s = wb["AI Indicators"]
    v = [s.cell(row=r, column=2).value for r in range(4, 15)]
    params = {"t": float(v[0]), "Lbar": float(v[1]), "lam": float(v[2]), "R": float(v[3]), "vol_window": int(v[4]),
              "ma": int(v[5]), "std_window": int(v[6]), "std_min": int(v[7]), "pct_min": int(v[8]),
              "w_mkt": float(v[9]), "w_bs": float(v[10])}
    spec = {}
    for r in range(SPEC_FIRST, SPEC_FIRST + 10):
        row = [s.cell(row=r, column=c).value for c in range(1, 10)]
        spec[row[0]] = {"id": row[0], "dimension": row[1], "name": row[2], "calculation": row[3], "source": row[4],
                        "direction": row[5], "strong": row[6] if isinstance(row[6], (int, float)) else None,
                        "weak": row[7] if isinstance(row[7], (int, float)) else None, "why": row[8]}
    return universe, params, spec


# ----------------------------------------------------------------------------- per company
def threshold_score(x, strong, weak):
    if x is None or not np.isfinite(x):
        return np.nan
    return float(np.clip(100 * (x - weak) / (strong - weak), 0, 100))


def ratios(row) -> dict:
    """Same formulas as AI Companies!AA:AE (amounts in USD)."""
    E, G, H, I, J, K, Lc, M, N = (row.get(k, np.nan) for k in ("debt", "cash", "ebitda", "InterestExpense", "OperatingIncome",
                                                             "OperatingCashFlow", "Capex", "debt_1y_ago", "near_term"))
    fin = lambda x: x is not None and np.isfinite(x)  # noqa: E731
    out = {}
    out["B1"] = (np.nan if not (fin(E) and fin(H)) else ((-1 if E - G <= 0 else 99) if H <= 0 else (E - G) / H))
    out["B2"] = (np.nan if not fin(J) else (999 if not fin(I) or I <= 0 else J / I))
    out["B3"] = (np.nan if not (fin(K) and fin(Lc)) else (9.99 if K <= 0 else Lc / K))
    out["B4"] = (np.nan if not (fin(E) and fin(M)) else ((9.99 if E > 0 else 0) if M <= 0 else E / M - 1))
    out["B5"] = (np.nan if not (fin(N) and fin(G)) else ((9.99 if N > 0 else 0) if G <= 0 else N / G))
    return out


def bs_scores(q: pd.DataFrame, spec) -> pd.DataFrame:
    """Balance-sheet ratio and score per period, dated by availability."""
    rows = []
    for end, r in q.iterrows():
        rt = ratios(r.to_dict())
        sc = {f"{k}_score": threshold_score(v, spec[k]["strong"], spec[k]["weak"]) for k, v in rt.items()}
        vals = [v for v in sc.values() if np.isfinite(v)]
        rows.append({"end": end, "available": r["available"], **rt, **sc, "bs_score": np.mean(vals) if vals else np.nan})
    return pd.DataFrame(rows)


def company_daily(tk, meta, q, prices, adj, r5, ig, hy, params, spec):
    """Daily frame: inputs, spread, dd, drawdown, M scores, balance-sheet score, company score, debt weight."""
    px = prices.dropna()
    if meta["data_from"] is not None:
        px = px[px.index >= meta["data_from"]]
    if px.empty or q.empty:
        return pd.DataFrame()
    days = px.index
    qq = q.dropna(subset=["available"]).sort_values("available")
    qq = qq[~qq["available"].duplicated(keep="last")].set_index("available")
    fund = qq.reindex(qq.index.union(days)).ffill().reindex(days)
    a = adj.reindex(days)
    vol = np.log(a).diff().rolling(params["vol_window"], min_periods=SHORT_MIN).std() * np.sqrt(252)
    Dps = fund["debt"] / fund["shares"]
    rr = (r5.reindex(r5.index.union(days)).ffill().reindex(days)) / 100
    spread, dd = creditgrades(px.values, vol.values, Dps.values, rr.values, params["t"], params["Lbar"], params["lam"], params["R"])
    df = pd.DataFrame({"price": px, "vol": vol, "debt": fund["debt"], "shares": fund["shares"], "spread": spread, "dd": dd},
                      index=days)
    df.loc[df["vol"].isna() | df["debt"].isna() | df["shares"].isna(), ["spread", "dd"]] = np.nan
    df["drawdown"] = (1 - a / a.rolling(252, min_periods=60).max()) * 100
    df["vs_ig"] = df["spread"] - ig.reindex(ig.index.union(days)).ffill(limit=5).reindex(days)
    df["vs_hy"] = df["spread"] - hy.reindex(hy.index.union(days)).ffill(limit=5).reindex(days)
    meth = {}
    for mid, col in (("M1", "spread"), ("M2", "vs_ig"), ("M3", "vs_hy"), ("M4", "dd"), ("M5", "drawdown")):
        s = df[col].dropna()
        # Recent IPOs (CoreWeave, Nebius) lack ~3.5 years of history: shrink the windows so they
        # still get a market score, flagged as short-history.
        ma = params["ma"] if len(s) > params["ma"] + params["std_min"] else max(SHORT_MIN, len(s) // 2)
        if len(s) < ma + SHORT_MIN:
            df[f"{mid}_score"] = np.nan
            continue
        st = rolling_stats(s, ma, params["std_window"], min(params["std_min"], SHORT_MIN) if ma < params["ma"] else params["std_min"])
        sc = percentile_scores(st["z"], spec[mid]["direction"], 3.0, params["pct_min"])
        df[f"{mid}_score"] = sc["score"].reindex(days)
        df[f"{mid}_n"] = sc["n"].reindex(days)
        meth[mid] = (sc["method"].iloc[-1] if len(sc) else None)
        if ma < params["ma"] and meth[mid]:
            meth[mid] += f" (short history: {ma}d MA)"
    mcols = [f"M{k}_score" for k in range(1, 6)]
    df["mkt_score"] = df[mcols].mean(axis=1)
    b = bs_scores(q, spec).dropna(subset=["available"]).sort_values("available")
    b = b[~b["available"].duplicated(keep="last")].set_index("available")
    bd = b.reindex(b.index.union(days)).ffill().reindex(days)
    for c in [f"B{k}" for k in range(1, 6)] + [f"B{k}_score" for k in range(1, 6)] + ["bs_score"]:
        df[c] = bd[c]
    wm, wb_ = params["w_mkt"], params["w_bs"]
    m, bsv = df["mkt_score"], df["bs_score"]
    df["score"] = np.where(m.isna(), bsv, np.where(bsv.isna(), m, (m * wm + bsv * wb_) / (wm + wb_)))
    df.attrs["methods"] = meth
    return df


# ----------------------------------------------------------------------------- tiers
def weighted(frames: dict, members: list[str], col: str, idx) -> pd.Series:
    num = pd.Series(0.0, index=idx)
    den = pd.Series(0.0, index=idx)
    for tk in members:
        d = frames.get(tk)
        if d is None or d.empty or col not in d:
            continue
        w = d["debt"].reindex(idx) / 1e9
        v = d[col].reindex(idx)
        ok = w.notna() & v.notna() & (w > 0)
        num = num.add((w * v).where(ok, 0.0), fill_value=0)
        den = den.add(w.where(ok, 0.0), fill_value=0)
    return (num / den).where(den > 0)


def borrowing_pace(filings: dict, members: list[str], universe_meta: dict, idx):
    dates = []
    for tk in members:
        f = filings.get(tk)
        if f is None or f.empty:
            continue
        d = f["date"]
        start = universe_meta[tk]["data_from"]
        if start is not None:
            d = d[d >= start]
        dates.extend(d.tolist())
    if not dates:
        return pd.Series(np.nan, index=idx), pd.Series(np.nan, index=idx)
    daily = pd.Series(1, index=pd.to_datetime(dates)).groupby(level=0).sum()
    cal = pd.date_range(min(daily.index.min(), idx.min()), idx.max())
    count = daily.reindex(cal, fill_value=0).rolling(PACE_DAYS, min_periods=1).sum().reindex(idx)
    base = count[count.index >= "2012-01-01"]
    F, n = expanding_percentile(base)
    score = (100 * F).where(n >= 252)
    return count, score.reindex(idx)


# ----------------------------------------------------------------------------- outputs
def write_excel(wb, as_of, universe, latest, tiers_latest, hist):
    ws = wb["AI Companies"]
    ws["B2"] = as_of.to_pydatetime()
    cols = {h.value: h.column for h in ws[4] if h.value}
    for r in range(COMP_FIRST, COMP_LAST + 1):
        for h in ["Ticker", "Debt incl. leases ($bn)", "Lease liabilities ($bn)", "Cash + ST inv. ($bn)", "EBITDA TTM ($bn)",
                  "Interest TTM ($bn)", "Operating income TTM ($bn)", "Operating cash flow TTM ($bn)", "Capex TTM ($bn)",
                  "Debt incl. leases 1y ago ($bn)", "Near-term debt ($bn)", "Financials as of", "Implied spread (bp)",
                  "vs IG OAS (bp)", "vs HY OAS (bp)", "Distance to default", "Drawdown %",
                  "M1 score", "M2 score", "M3 score", "M4 score", "M5 score"]:
            ws.cell(row=r, column=cols[h], value=None)
    for i, u in enumerate(universe):
        r = COMP_FIRST + i
        L = latest.get(u["ticker"], {})
        vals = {"Ticker": u["ticker"], "Debt incl. leases ($bn)": L.get("debt_bn"), "Lease liabilities ($bn)": L.get("leases_bn"),
                "Cash + ST inv. ($bn)": L.get("cash_bn"), "EBITDA TTM ($bn)": L.get("ebitda_bn"),
                "Interest TTM ($bn)": L.get("interest_bn"), "Operating income TTM ($bn)": L.get("opinc_bn"),
                "Operating cash flow TTM ($bn)": L.get("ocf_bn"), "Capex TTM ($bn)": L.get("capex_bn"),
                "Debt incl. leases 1y ago ($bn)": L.get("debt_1y_bn"), "Near-term debt ($bn)": L.get("near_bn"),
                "Financials as of": pd.Timestamp(L["fin_end"]).to_pydatetime() if L.get("fin_end") else None,
                "Implied spread (bp)": L.get("spread_raw"), "vs IG OAS (bp)": L.get("vs_ig_raw"), "vs HY OAS (bp)": L.get("vs_hy_raw"),
                "Distance to default": L.get("dd_raw"), "Drawdown %": L.get("drawdown_raw"),
                **{f"M{k} score": L.get(f"M{k}_raw") for k in range(1, 6)}}
        for h, v in vals.items():
            c = ws.cell(row=r, column=cols[h], value=v)
            c.font = Font(name="Arial", size=10, color="0000FF" if h == "Ticker" else "000000")
    sc = wb["AI Scores"]
    for k, t in enumerate([ALL] + TIERS, start=5):
        T = tiers_latest.get(t, {})
        sc.cell(row=k, column=11, value=T.get("pace_score_raw"))
        sc.cell(row=k, column=12, value=T.get("pace_count"))
    if "AI History" in wb.sheetnames:
        del wb["AI History"]
    h = wb.create_sheet("AI History")
    h["A1"] = "AI Debt Health: History (written by the pipeline; values, not formulas). Newest first."
    h["A1"].font = Font(name="Arial", size=14, bold=True)
    cols_h = list(hist.columns)
    for j, name in enumerate(["Date"] + cols_h, start=1):
        c = h.cell(row=3, column=j, value=name)
        c.font, c.fill, c.alignment = HDR, HFILL, Alignment(wrap_text=True, vertical="center")
        h.column_dimensions[c.column_letter].width = 13
    h.row_dimensions[3].height = 54
    for i, (d, row) in enumerate(hist.iloc[::-1].iterrows(), start=4):
        c = h.cell(row=i, column=1, value=d.to_pydatetime()); c.number_format = "yyyy-mm-dd"
        for j, name in enumerate(cols_h, start=2):
            v = row[name]
            if pd.notna(v):
                h.cell(row=i, column=j, value=round(float(v), 2)).number_format = "0.0"
    h.freeze_panes = "B4"
    wb.calculation.fullCalcOnLoad = True
    try:
        wb.save(WORKBOOK)
        return True
    except PermissionError:
        print("WARNING: workbook is open; close it and rerun. JSON/CSV were still written.")
        return False


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-excel", action="store_true")
    args = ap.parse_args(argv)
    now_ny = pd.Timestamp.now(tz="America/New_York")
    if now_ny.weekday() >= 5 and not args.force:
        print(f"{now_ny:%A}: no weekend updates. Use --force to run anyway.")
        return 0

    wb = load_workbook(WORKBOOK)
    universe, params, spec = read_inputs(wb)
    meta = {u["ticker"]: u for u in universe}
    as_of = src.yahoo_close("SPY").index.max()

    if not sec.available():
        print("NOTE: SEC_USER_AGENT is not set; using cached SEC data only.")
    try:
        ciks = sec.cik_map() if sec.available() else {}
    except Exception as e:
        print(f"SEC ticker list failed ({e}); using cached SEC data only.")
        ciks = {}

    r5 = src.fred("DGS5")
    ig = src.fred("BAMLC0A0CM") * 100
    hy = src.fred("BAMLH0A0HYM2") * 100

    frames, quarters, filings = {}, {}, {}
    for u in universe:
        tk = u["ticker"]
        cik = ciks.get(tk) if sec.available() else None
        facts = sec.company_facts(tk, cik)
        quarters[tk] = quarterly_table(facts)
        filings[tk] = sec.debt_filings(tk, cik)
        prices = src.yahoo_close(tk, adjusted=False)
        adj = src.yahoo_close(tk)
        frames[tk] = company_daily(tk, u, quarters[tk], prices[prices.index <= as_of], adj[adj.index <= as_of],
                                   r5, ig, hy, params, spec)

    idx = pd.bdate_range(HIST_START, as_of)
    included = [u["ticker"] for u in universe if u["include"]]
    tier_members = {ALL: included, **{t: [tk for tk in included if meta[tk]["tier"] == t] for t in TIERS}}

    # Latest per company (from the most recent day with a price)
    latest = {}
    for u in universe:
        tk, d, q = u["ticker"], frames[u["ticker"]], quarters[u["ticker"]]
        if d is None or d.empty:
            latest[tk] = {}
            continue
        row = d.iloc[-1]
        qa = q.dropna(subset=["available"])
        qa = qa[qa["available"] <= as_of]
        ql = qa.iloc[-1] if len(qa) else None
        bn = lambda v: _num(v / 1e9, 4) if v is not None and np.isfinite(v) else None  # noqa: E731
        L = {"price": _num(row["price"]), "vol": _num(row["vol"], 4)}
        if ql is not None:
            L.update({"debt_bn": bn(ql["debt"]), "leases_bn": bn(ql["leases"]), "cash_bn": bn(ql["cash"]),
                      "ebitda_bn": bn(ql["ebitda"]), "interest_bn": bn(ql["InterestExpense"]), "opinc_bn": bn(ql["OperatingIncome"]),
                      "ocf_bn": bn(ql["OperatingCashFlow"]), "capex_bn": bn(ql["Capex"]), "debt_1y_bn": bn(ql["debt_1y_ago"]),
                      "near_bn": bn(ql["near_term"]), "fin_end": ql.name.strftime("%Y-%m-%d"),
                      "fin_filed": pd.Timestamp(ql["available"]).strftime("%Y-%m-%d")})
        for k, col in (("spread", "spread"), ("vs_ig", "vs_ig"), ("vs_hy", "vs_hy"), ("dd", "dd"), ("drawdown", "drawdown")):
            v = row.get(col)
            L[k + "_raw"] = float(v) if v is not None and np.isfinite(v) else None
        for k in range(1, 6):
            v = row.get(f"M{k}_score")
            L[f"M{k}_raw"] = float(v) if v is not None and np.isfinite(v) else None
        L["methods"] = d.attrs.get("methods", {})
        # Recompute balance-sheet ratios from the rounded-to-input values exactly as Excel will.
        xin = {"debt": L.get("debt_bn"), "cash": L.get("cash_bn"), "ebitda": L.get("ebitda_bn"), "InterestExpense": L.get("interest_bn"),
               "OperatingIncome": L.get("opinc_bn"), "OperatingCashFlow": L.get("ocf_bn"), "Capex": L.get("capex_bn"),
               "debt_1y_ago": L.get("debt_1y_bn"), "near_term": L.get("near_bn")}
        xin = {k: (np.nan if v is None else v) for k, v in xin.items()}
        rt = ratios(xin)
        L["ratios"] = {k: _num(v, 4) for k, v in rt.items()}
        bsc = {k: threshold_score(v, spec[k]["strong"], spec[k]["weak"]) for k, v in rt.items()}
        L["bs_scores"] = {k: _num(v, 2) for k, v in bsc.items()}
        bvals = [v for v in bsc.values() if np.isfinite(v)]
        mvals = [L[f"M{k}_raw"] for k in range(1, 6) if L[f"M{k}_raw"] is not None]
        L["bs_score"] = float(np.mean(bvals)) if bvals else None
        L["mkt_score"] = float(np.mean(mvals)) if mvals else None
        m, b = L["mkt_score"], L["bs_score"]
        L["score"] = (b if m is None else m if b is None else (m * params["w_mkt"] + b * params["w_bs"]) / (params["w_mkt"] + params["w_bs"]))
        L["weight"] = L.get("debt_bn") if (u["include"] and L.get("debt_bn") is not None) else 0.0
        latest[tk] = L

    # Tier latest (same math as AI Scores) and daily history
    def tier_latest(members, key):
        num = den = 0.0
        for tk in members:
            L = latest.get(tk, {})
            w, v = L.get("weight") or 0.0, L.get(key)
            if w > 0 and v is not None:
                num += w * v
                den += w
        return num / den if den > 0 else None

    tiers_latest, hist_cols = {}, {}
    for t, members in tier_members.items():
        T = {k: tier_latest(members, src_k) for k, src_k in (("market", "mkt_score"), ("balance", "bs_score"),
                                                              ("spread", "spread_raw"), ("vs_ig", "vs_ig_raw"), ("vs_hy", "vs_hy_raw"),
                                                              ("dd", "dd_raw"))}
        m, b = T["market"], T["balance"]
        T["composite"] = (b if m is None else m if b is None else (m * params["w_mkt"] + b * params["w_bs"]) / (params["w_mkt"] + params["w_bs"]))
        T["rating"] = rating(T["composite"]) if T["composite"] is not None else None
        T["debt_bn"] = sum((latest.get(tk, {}).get("weight") or 0.0) for tk in members)
        T["n_scored"] = sum(1 for tk in members if (latest.get(tk, {}).get("weight") or 0) > 0 and latest[tk].get("score") is not None)
        T["members"] = members
        count, pace = borrowing_pace(filings, members, meta, idx)
        T["pace_count"] = int(count.iloc[-1]) if count.notna().any() else None
        T["pace_score_raw"] = float(pace.iloc[-1]) if pace.notna().iloc[-1] else None
        tiers_latest[t] = T
        hm = weighted(frames, members, "mkt_score", idx)
        hb = weighted(frames, members, "bs_score", idx)
        hc = pd.Series(np.where(hm.isna(), hb, np.where(hb.isna(), hm, (hm * params["w_mkt"] + hb * params["w_bs"]) / (params["w_mkt"] + params["w_bs"]))), index=idx)
        hist_cols[f"{t} | Composite"] = hc
        hist_cols[f"{t} | Market"] = hm
        hist_cols[f"{t} | Balance sheet"] = hb
        hist_cols[f"{t} | Implied spread (bp)"] = weighted(frames, members, "spread", idx)
        hist_cols[f"{t} | Borrowing pace"] = pace
        hist_cols[f"{t} | Debt filings 90d"] = count
    hist_cols["IG OAS (bp)"] = ig.reindex(idx, method="ffill", limit=5)
    hist_cols["HY OAS (bp)"] = hy.reindex(idx, method="ffill", limit=5)
    hist = pd.DataFrame(hist_cols, index=idx)
    hist = hist[hist[f"{ALL} | Composite"].notna()]

    saved = "skipped (--no-excel)" if args.no_excel else write_excel(wb, as_of, universe, latest, tiers_latest, hist)

    # JSON
    tail = hist[hist.index >= hist.index.max() - pd.DateOffset(years=8)]
    companies = []
    for u in universe:
        L = latest.get(u["ticker"], {})
        d = frames.get(u["ticker"])
        hist_c = {}
        if d is not None and not d.empty:
            dd_ = d[d.index >= d.index.max() - pd.DateOffset(years=3)]
            hist_c = {"dates": [x.strftime("%Y-%m-%d") for x in dd_.index],
                      "spread": [_num(v, 0) for v in dd_["spread"]], "score": [_num(v, 1) for v in dd_["score"]]}
        companies.append({
            "ticker": u["ticker"], "company": u["company"], "tier": u["tier"], "include": u["include"], "note": u["note"],
            "score": _num(L.get("score"), 1), "rating": rating(L["score"]) if L.get("score") is not None else None,
            "market": _num(L.get("mkt_score"), 1), "balance": _num(L.get("bs_score"), 1),
            "spread": _num(L.get("spread_raw"), 0), "vs_ig": _num(L.get("vs_ig_raw"), 0), "vs_hy": _num(L.get("vs_hy_raw"), 0),
            "dd": _num(L.get("dd_raw"), 2), "drawdown": _num(L.get("drawdown_raw"), 1),
            "m_scores": {f"M{k}": _num(L.get(f"M{k}_raw"), 1) for k in range(1, 6)},
            "methods": L.get("methods", {}),
            "debt_bn": _num(L.get("debt_bn"), 2), "leases_bn": _num(L.get("leases_bn"), 2), "cash_bn": _num(L.get("cash_bn"), 2),
            "ebitda_bn": _num(L.get("ebitda_bn"), 2), "capex_bn": _num(L.get("capex_bn"), 2), "ocf_bn": _num(L.get("ocf_bn"), 2),
            "ratios": L.get("ratios", {}), "bs_scores": L.get("bs_scores", {}),
            "fin_end": L.get("fin_end"), "fin_filed": L.get("fin_filed"), "history": hist_c,
        })
    payload = {
        "dashboard": "AI Debt Health", "as_of": as_of.strftime("%Y-%m-%d"),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scale": "0 = Fear, 100 = Confidence", "params": params,
        "indicators": list(spec.values()),
        "tiers": {t: {k: (_num(v, 2) if isinstance(v, float) else v) for k, v in T.items() if not k.endswith("_raw")}
                  | {"pace_score": _num(T.get("pace_score_raw"), 1)} for t, T in tiers_latest.items()},
        "benchmarks": {"ig_oas": _num(hist_cols["IG OAS (bp)"].dropna().iloc[-1], 0), "hy_oas": _num(hist_cols["HY OAS (bp)"].dropna().iloc[-1], 0)},
        "companies": companies,
        "history": {"dates": [x.strftime("%Y-%m-%d") for x in tail.index],
                    **{k: [_num(v, 1) for v in tail[k]] for k in tail.columns}},
    }
    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=1, default=str)
    JSON_OUT.write_text(text, encoding="utf-8", newline="\n")
    JSON_OUT.with_suffix(".js").write_text(f"window.AI_DEBT = {text};\n", encoding="utf-8", newline="\n")
    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    hist.round(3).to_csv(CSV_OUT, index_label="date", lineterminator="\n")

    print(f"AI Debt Health as of {as_of:%Y-%m-%d}")
    for c in companies:
        print(f"  {c['ticker']:<6} score {c['score']}  mkt {c['market']}  bs {c['balance']}  spread {c['spread']}bp  "
              f"debt ${c['debt_bn']}bn (leases {c['leases_bn']})  ratios {c['ratios']}  fin {c['fin_end']}")
    for t, T in tiers_latest.items():
        print(f"  {t:<28} composite {_num(T['composite'], 1)}  mkt {_num(T['market'], 1)}  bs {_num(T['balance'], 1)}  "
              f"spread {_num(T['spread'], 0)}bp  vsIG {_num(T['vs_ig'], 0)}  vsHY {_num(T['vs_hy'], 0)}  pace {_num(T['pace_score_raw'], 1)} ({T['pace_count']})")
    print(f"  History rows: {len(hist)} | Excel saved: {saved}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
