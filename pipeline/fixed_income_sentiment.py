"""Fixed-Income Market Sentiment Index: daily pipeline.

Run once per weekday after the U.S. close:
    py pipeline/fixed_income_sentiment.py            (skips Saturdays and Sundays)
    py pipeline/fixed_income_sentiment.py --force    (run anyway)

What it does
  1. Reads the indicator spec (MA windows, directions), z-cap and dimension weights
     from Project Work.xlsx, so editing the workbook changes the model.
  2. Downloads every source series (cached under data/raw/).
  3. Builds the 11 indicator series, then computes the moving average, deviation
     std, z-score and 0-100 score for each one.
  4. Writes the outputs:
       - Project Work.xlsx: Scoring!B2 and F10:H20 inputs, plus the Score History sheet
       - site/data/fixed_income_sentiment.json  (feeds the website dashboard)
       - data/processed/fixed_income_sentiment_history.csv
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
from common import sources as src  # noqa: E402
from common.scoring import rating, rolling_stats, score_from_z  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "Project Work.xlsx"
JSON_OUT = ROOT / "site" / "data" / "fixed_income_sentiment.json"
CSV_OUT = ROOT / "data" / "processed" / "fixed_income_sentiment_history.csv"

DUR = "Duration / Rates"
CRED = "Credit / Risk Appetite"
FLOWS_SHEET = "Fund Flows Input"
HISTORY_SHEET = "Score History"

UNITS = {
    "D1": "index", "D2": "%", "D3": "bp", "D4": "%", "D5": "x",
    "C1": "bp", "C2": "bp", "C3": "bp", "C4": "pct pts", "C5": "bp", "C6": "$bn",
}
# A daily indicator whose latest observation is older than this many business days is flagged stale.
STALE_AFTER_BDAYS = {"D5": 45, "C6": 10}
DEFAULT_STALE_BDAYS = 5


# ----------------------------------------------------------------------------- spec
def read_spec(wb):
    ws = wb["Indicators"]
    spec = {}
    for row in ws.iter_rows(min_row=4, max_row=ws.max_row, values_only=True):
        if not row[0]:
            continue
        spec[row[0]] = {
            "id": row[0], "dimension": row[1], "name": row[2], "calculation": row[3],
            "source": row[4], "series": row[5], "frequency": row[6],
            "window": int(row[7]), "direction": row[8], "why": row[9],
        }
    sc = wb["Scoring"]
    cap = float(sc["B5"].value)
    weights = {DUR: float(sc["B6"].value), CRED: float(sc["B7"].value)}
    return spec, cap, weights


# ----------------------------------------------------------------------------- inputs
def read_fund_flows(wb) -> pd.Series:
    """Weekly ICI bond-fund flows the user pastes into the Fund Flows Input sheet.

    Returns the 4-week rolling sum of taxable + municipal bond fund flows in $bn.
    ICI blocks automated downloads, so this one indicator is fed by hand.
    """
    if FLOWS_SHEET not in wb.sheetnames:
        return pd.Series(dtype=float)
    rows = []
    for d, taxable, muni, *_ in wb[FLOWS_SHEET].iter_rows(min_row=5, values_only=True):
        if d is None or taxable is None or muni is None:
            continue
        rows.append((pd.Timestamp(d), float(taxable) + float(muni)))
    if not rows:
        return pd.Series(dtype=float)
    weekly = pd.Series([v for _, v in rows], index=[d for d, _ in rows]).sort_index()
    weekly = weekly[~weekly.index.duplicated(keep="last")]
    return (weekly.rolling(4, min_periods=4).sum() / 1000.0).dropna()


def ensure_flows_sheet(wb):
    if FLOWS_SHEET in wb.sheetnames:
        return
    ws = wb.create_sheet(FLOWS_SHEET)
    ws["A1"] = "ICI Weekly Bond Fund Flows (manual input)"
    ws["A1"].font = Font(name="Arial", size=14, bold=True)
    ws["A2"] = ("ICI blocks automated downloads, so paste ICI's 'Estimated Long-Term Mutual Fund Flows' each week "
                "(ici.org > Research > Statistics > Flows). Needs ~2 years of weeks (107) before C6 scores.")
    ws["A3"] = "Source: Investment Company Institute. Units: millions of US dollars, net new cash flow."
    for c in ("A2", "A3"):
        ws[c].font = Font(name="Arial", size=10, italic=True)
    headers = ["Week Ending", "Taxable Bond Flows ($mm)", "Municipal Bond Flows ($mm)"]
    for i, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=i, value=h)
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3864")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for col, w in zip("ABC", (14, 24, 26)):
        ws.column_dimensions[col].width = w
    for r in range(5, 205):
        ws.cell(row=r, column=1).number_format = "yyyy-mm-dd"
        for c in (1, 2, 3):
            ws.cell(row=r, column=c).font = Font(name="Arial", size=10, color="0000FF")


# ----------------------------------------------------------------------------- build
def build_series(wb, as_of: pd.Timestamp) -> dict[str, pd.Series]:
    bdays = pd.bdate_range("2000-01-03", as_of)

    spy = src.yahoo_close("SPY")
    ief = src.yahoo_close("IEF")
    move = src.yahoo_close("^MOVE")

    dgs5, dgs30 = src.fred("DGS5"), src.fred("DGS30")
    hy, ig = src.fred("BAMLH0A0HYM2"), src.fred("BAMLC0A0CM")
    ccc, bb = src.fred("BAMLH0A3HYC"), src.fred("BAMLH0A1HYBB")
    sofr = src.fred("SOFR", start="2018-01-01")
    policy = pd.concat([src.fred("IOER")[: "2021-07-28"], src.fred("IORB")["2021-07-29":]]).sort_index()

    btc10 = src.treasury_auction_bid_to_cover("10-Year")
    btc30 = src.treasury_auction_bid_to_cover("30-Year")
    btc = pd.concat([btc10.reindex(bdays, method="ffill"), btc30.reindex(bdays, method="ffill")], axis=1)
    btc = btc.dropna().mean(axis=1)

    rets = pd.concat([ief.pct_change(20), spy.pct_change(20)], axis=1, join="inner").dropna()

    return {
        "D1": move,
        "D2": src.fred("DFII10"),
        "D3": ((dgs30 - dgs5) * 100).dropna(),
        "D4": src.acm_term_premium("ACMTP10"),
        "D5": btc,
        "C1": hy * 100,
        "C2": ig * 100,
        "C3": ((ccc - bb) * 100).dropna(),
        "C4": (rets.iloc[:, 0] - rets.iloc[:, 1]) * 100,
        "C5": ((sofr - policy) * 100).dropna(),
        "C6": read_fund_flows(wb),
    }


def last_obs_dates(raw: dict[str, pd.Series]) -> dict[str, pd.Timestamp | None]:
    """Date of the latest real observation (before any carry-forward)."""
    out = {k: (s.dropna().index.max() if len(s.dropna()) else None) for k, s in raw.items()}
    for k in ("D5",):  # carried forward: report the latest auction date instead
        b10 = pd.read_csv(src.RAW_DIR / "treasury_btc_10year.csv", index_col=0, parse_dates=True).index.max()
        b30 = pd.read_csv(src.RAW_DIR / "treasury_btc_30year.csv", index_col=0, parse_dates=True).index.max()
        out[k] = max(b10, b30)
    return out


def _num(x, nd=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, nd) if math.isfinite(x) else None


def score_all(spec, cap, weights, series, as_of):
    obs = last_obs_dates(series)
    indicators, score_hist = [], {}
    for iid, meta in spec.items():
        s = series.get(iid, pd.Series(dtype=float))
        if len(s):
            s = s[s.index <= as_of]
        stats = rolling_stats(s, meta["window"]) if len(s) else pd.DataFrame(columns=["value", "ma", "dev", "std", "z"])
        scored = stats.dropna(subset=["z"])
        status, latest = "ok", None
        if scored.empty:
            status = "awaiting data" if s.empty else "insufficient history"
            if not s.empty:
                latest = stats.iloc[-1]
        else:
            latest = scored.iloc[-1]
            score_hist[iid] = score_from_z(scored["z"], meta["direction"], cap)
            last = obs[iid]
            limit = STALE_AFTER_BDAYS.get(iid, DEFAULT_STALE_BDAYS)
            if last is not None and len(pd.bdate_range(last, as_of)) - 1 > limit:
                status = "stale"
        sc = score_from_z(float(latest["z"]), meta["direction"], cap) if status in ("ok", "stale") else None
        indicators.append({
            "id": iid, "name": meta["name"], "dimension": meta["dimension"], "direction": meta["direction"],
            "window": meta["window"], "unit": UNITS.get(iid), "source": meta["source"], "series": meta["series"],
            "calculation": meta["calculation"], "why": meta["why"], "status": status,
            "last_observation": obs[iid].strftime("%Y-%m-%d") if obs[iid] is not None else None,
            "value": _num(latest["value"]) if latest is not None else None,
            "moving_average": _num(latest["ma"]) if latest is not None else None,
            "std_of_deviation": _num(latest["std"]) if latest is not None else None,
            "z": _num(np.clip(latest["z"], -cap, cap)) if sc is not None else None,
            "score": _num(sc, 2),
            "rating": rating(sc) if sc is not None else None,
            "history": {
                "dates": [d.strftime("%Y-%m-%d") for d in s.index[-750:]],
                "values": [_num(v) for v in s.values[-750:]],
            },
        })

    # Dimension and composite: average the indicators that are currently reporting.
    dims = {}
    for dim in (DUR, CRED):
        scores = [i["score"] for i in indicators if i["dimension"] == dim and i["score"] is not None]
        total = sum(1 for i in indicators if i["dimension"] == dim)
        val = float(np.mean(scores)) if scores else None
        dims[dim] = {"score": _num(val, 2), "rating": rating(val) if val is not None else None,
                     "weight": weights[dim], "reporting": len(scores), "total": total}
    comp = None
    if all(d["score"] is not None for d in dims.values()):
        comp = sum(d["score"] * d["weight"] for d in dims.values()) / sum(d["weight"] for d in dims.values())

    # History: business days on which every currently reporting indicator has a score.
    hist = pd.DataFrame()
    if score_hist:
        bd = pd.bdate_range(min(v.index.min() for v in score_hist.values()), as_of)
        hist = pd.DataFrame({k: v.reindex(bd, method="ffill") for k, v in score_hist.items()}).dropna()
        for dim in (DUR, CRED):
            cols = [i["id"] for i in indicators if i["dimension"] == dim and i["id"] in hist.columns]
            hist[dim] = hist[cols].mean(axis=1) if cols else np.nan
        hist["Composite"] = (hist[DUR] * weights[DUR] + hist[CRED] * weights[CRED]) / (weights[DUR] + weights[CRED])
    return indicators, dims, comp, hist


# ----------------------------------------------------------------------------- outputs
def write_excel(wb, as_of, indicators, hist):
    sc = wb["Scoring"]
    sc["B2"] = as_of.to_pydatetime()
    by_id = {i["id"]: i for i in indicators}
    for r in range(10, 21):
        ind = by_id.get(sc.cell(row=r, column=1).value)
        ok = ind is not None and ind["score"] is not None
        for col, key in ((6, "value"), (7, "moving_average"), (8, "std_of_deviation")):
            sc.cell(row=r, column=col, value=ind[key] if ok else None)
    sc["N9"] = "Status / Last Obs."
    sc["N9"].font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    sc["N9"].fill = PatternFill("solid", fgColor="1F3864")
    sc["N9"].alignment = Alignment(wrap_text=True, vertical="center")
    sc.column_dimensions["N"].width = 26
    for r in range(10, 21):
        ind = by_id.get(sc.cell(row=r, column=1).value)
        c = sc.cell(row=r, column=14, value=f"{ind['status']} ({ind['last_observation'] or 'n/a'})" if ind else None)
        c.font = Font(name="Arial", size=10)

    if HISTORY_SHEET in wb.sheetnames:
        del wb[HISTORY_SHEET]
    ws = wb.create_sheet(HISTORY_SHEET)
    ws["A1"] = "Score History (written by the pipeline; values, not formulas)"
    ws["A1"].font = Font(name="Arial", size=14, bold=True)
    ws["A2"] = "Business days on which every reporting indicator had a full window of history. Grows daily."
    ws["A2"].font = Font(name="Arial", size=10, italic=True)
    cols = ["Composite", DUR, CRED] + [c for c in by_id if c in hist.columns]
    for j, h in enumerate(["Date"] + cols, start=1):
        cell = ws.cell(row=4, column=j, value=h)
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3864")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[cell.column_letter].width = 12 if j > 1 else 12
    body = Font(name="Arial", size=10)
    for i, (d, row) in enumerate(hist.iloc[::-1].iterrows(), start=5):
        c = ws.cell(row=i, column=1, value=d.to_pydatetime())
        c.number_format, c.font = "yyyy-mm-dd", body
        for j, col in enumerate(cols, start=2):
            c = ws.cell(row=i, column=j, value=round(float(row[col]), 2))
            c.number_format, c.font = "0.0", body
    ws.freeze_panes = "B5"

    wb.calculation.fullCalcOnLoad = True
    try:
        wb.save(WORKBOOK)
        return True
    except PermissionError:
        print(f"WARNING: could not save {WORKBOOK.name}; close it in Excel and rerun. JSON/CSV were still written.")
        return False


def write_json(as_of, indicators, dims, comp, hist):
    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    tail = hist.iloc[-750:]
    payload = {
        "dashboard": "Fixed-Income Market Sentiment Index",
        "as_of": as_of.strftime("%Y-%m-%d"),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scale": "0 = Fear, 100 = Confidence",
        "composite": {"score": _num(comp, 2), "rating": rating(comp) if comp is not None else None},
        "dimensions": dims,
        "indicators": indicators,
        "history": {
            "dates": [d.strftime("%Y-%m-%d") for d in tail.index],
            **{k: [_num(v, 2) for v in tail[k]] for k in tail.columns},
        },
    }
    text = json.dumps(payload, indent=1)
    JSON_OUT.write_text(text, encoding="utf-8", newline="\n")
    # Same data as a script, so the pages also work when opened straight from disk (file://).
    JSON_OUT.with_suffix(".js").write_text(f"window.FI_SENTIMENT = {text};\n", encoding="utf-8", newline="\n")


def write_csv(hist):
    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    hist.round(3).to_csv(CSV_OUT, index_label="date", lineterminator="\n")


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="run even on a weekend")
    ap.add_argument("--no-excel", action="store_true",
                    help="read the workbook but do not write it (used by the GitHub Actions job, so the "
                         "workbook in the repo only changes when you edit it)")
    args = ap.parse_args(argv)

    now_ny = pd.Timestamp.now(tz="America/New_York")
    if now_ny.weekday() >= 5 and not args.force:
        print(f"{now_ny:%A}: no weekend updates. Use --force to run anyway.")
        return 0

    wb = load_workbook(WORKBOOK)
    ensure_flows_sheet(wb)
    spec, cap, weights = read_spec(wb)

    # As-of = most recent completed U.S. trading session (SPY's last full close).
    spy = src.yahoo_close("SPY")
    as_of = spy.index.max()

    series = build_series(wb, as_of)
    indicators, dims, comp, hist = score_all(spec, cap, weights, series, as_of)

    saved = "skipped (--no-excel)" if args.no_excel else write_excel(wb, as_of, indicators, hist)
    write_json(as_of, indicators, dims, comp, hist)
    write_csv(hist)

    print(f"Fixed-Income Sentiment as of {as_of:%Y-%m-%d}")
    for i in indicators:
        sc = f"{i['score']:5.1f}" if i["score"] is not None else "  -- "
        print(f"  {i['id']}  {sc}  {i['rating'] or '':<18} {i['name']:<30} [{i['status']}, last obs {i['last_observation']}]")
    for k, d in dims.items():
        print(f"  {k:<24} {d['score']}  {d['rating']}  ({d['reporting']} of {d['total']} reporting)")
    print(f"  COMPOSITE  {_num(comp, 2)}  {rating(comp) if comp is not None else ''}")
    print(f"  History rows: {len(hist)} | Excel saved: {saved} | JSON: {JSON_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
