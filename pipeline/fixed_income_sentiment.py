"""Fixed-Income Market Sentiment Index: daily pipeline.

Run once per weekday after the U.S. close:
    py pipeline/fixed_income_sentiment.py              (skips Saturdays and Sundays)
    py pipeline/fixed_income_sentiment.py --force      (run anyway)
    py pipeline/fixed_income_sentiment.py --no-excel   (don't write the workbook; used by GitHub Actions)

What it does
  1. Reads the indicator spec (MA windows, directions) from the Indicators sheet and the model
     assumptions (std window, percentile minimum, z-cap, dimension weights) from the Scoring sheet
     of Project Work.xlsx, so editing the workbook changes the model.
  2. Downloads every source series (cached under data/raw/ so history keeps growing).
  3. For each of the 11 indicators: moving average, deviation, 3-year std of deviation, z-score,
     then a 0-100 score from the historical percentile of z (see common/scoring.py).
  4. Writes the outputs:
       - Project Work.xlsx: Scoring inputs, Z History and Score History sheets
       - site/data/fixed_income_sentiment.json (+ .js twin) for the website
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
from common.scoring import expanding_percentile, percentile_scores, rating, rolling_stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "Project Work.xlsx"
JSON_OUT = ROOT / "site" / "data" / "fixed_income_sentiment.json"
CSV_OUT = ROOT / "data" / "processed" / "fixed_income_sentiment_history.csv"

DUR = "Duration / Rates"
CRED = "Credit / Risk Appetite"
HISTORY_SHEET = "Score History"
ZHIST_SHEET = "Z History"

# Scoring sheet layout (kept in step with the workbook)
ASSUMPTION_CELLS = {"std_window": "B5", "std_min": "B6", "pct_min": "B7", "cap": "B8", "w_dur": "B9", "w_cred": "B10"}
FIRST_ROW, LAST_ROW = 13, 23
COL = {"id": 1, "value": 6, "ma": 7, "std": 8, "status": 17}

UNITS = {"D1": "index", "D2": "%", "D3": "%", "D4": "%", "D5": "$bn",
         "C1": "bp", "C2": "bp", "C3": "bp", "C4": "pct pts", "C5": "bp", "C6": "$"}
STALE_AFTER_BDAYS = {"D4": 45, "D5": 10}   # auctions are monthly; custody data weekly
DEFAULT_STALE_BDAYS = 5

HEADER_FONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
BODY_FONT = Font(name="Arial", size=10)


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
    a = {k: sc[c].value for k, c in ASSUMPTION_CELLS.items()}
    params = {
        "std_window": int(a["std_window"]), "std_min": int(a["std_min"]), "pct_min": int(a["pct_min"]),
        "cap": float(a["cap"]), "weights": {DUR: float(a["w_dur"]), CRED: float(a["w_cred"])},
    }
    return spec, params


# ----------------------------------------------------------------------------- build
def build_series(as_of: pd.Timestamp) -> dict[str, pd.Series]:
    bdays = pd.bdate_range("2000-01-03", as_of)

    spy = src.yahoo_close("SPY")
    ief = src.yahoo_close("IEF")
    move = src.yahoo_close("^MOVE")

    hy, ig = src.fred("BAMLH0A0HYM2"), src.fred("BAMLC0A0CM")
    ccc, bb = src.fred("BAMLH0A3HYC"), src.fred("BAMLH0A1HYBB")
    sofr = src.fred("SOFR", start="2018-01-01")
    policy = pd.concat([src.fred("IOER")[: "2021-07-28"], src.fred("IORB")["2021-07-29":]]).sort_index()

    pd10 = src.treasury_auction_dealer_share("10-Year")
    pd30 = src.treasury_auction_dealer_share("30-Year")
    takedown = pd.concat([pd10.reindex(bdays, method="ffill"), pd30.reindex(bdays, method="ffill")], axis=1)
    takedown = takedown.dropna().mean(axis=1)
    custody = src.fred("WMTSECL1") / 1000          # $ millions -> $ billions
    custody.index = custody.index + pd.offsets.BDay(1)  # Wednesday level is published Thursday
    custody = custody.reindex(bdays, method="ffill").dropna()
    custody = custody[custody.index <= as_of]

    rets = pd.concat([ief.pct_change(20), spy.pct_change(20)], axis=1, join="inner").dropna()

    return {
        "D1": move,
        "D2": src.fred("DFII10"),
        "D3": src.acm_term_premium("ACMTP10"),
        "D4": takedown,
        "D5": custody,
        "C1": hy * 100,
        "C2": ig * 100,
        "C3": ((ccc - bb) * 100).dropna(),
        "C4": (rets.iloc[:, 0] - rets.iloc[:, 1]) * 100,
        "C5": ((sofr - policy) * 100).dropna(),
        "C6": src.yahoo_close("BKLN", adjusted=False),   # price only: coupons would add a steady upward drift
    }


def last_obs_dates(raw: dict[str, pd.Series]) -> dict[str, pd.Timestamp | None]:
    """Date of the latest real observation (before any carry-forward)."""
    out = {k: (s.dropna().index.max() if len(s.dropna()) else None) for k, s in raw.items()}
    b10 = pd.read_csv(src.RAW_DIR / "treasury_pdshare_10year.csv", index_col=0, parse_dates=True).index.max()
    b30 = pd.read_csv(src.RAW_DIR / "treasury_pdshare_30year.csv", index_col=0, parse_dates=True).index.max()
    out["D4"] = max(b10, b30)
    out["D5"] = pd.read_csv(src.RAW_DIR / "fred_WMTSECL1.csv", index_col=0, parse_dates=True).index.max()
    return out


def _num(x, nd=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, nd) if math.isfinite(x) else None


def score_indicator(series: pd.Series, meta: dict, params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    stats = rolling_stats(series, meta["window"], params["std_window"], params["std_min"])
    scored = percentile_scores(stats["z"], meta["direction"], params["cap"], params["pct_min"])
    return stats, scored


def score_all(spec, params, series, as_of):
    obs = last_obs_dates(series)
    indicators, score_hist, z_hist = [], {}, {}
    for iid, meta in spec.items():
        s = series.get(iid, pd.Series(dtype=float))
        if len(s):
            s = s[s.index <= as_of]
        stats, scored = score_indicator(s, meta, params) if len(s) else (pd.DataFrame(), pd.DataFrame())
        status, latest, sc_row = "ok", None, None
        if scored.empty:
            status = "awaiting data" if s.empty else "insufficient history"
            latest = stats.iloc[-1] if len(stats) else None
        else:
            score_hist[iid] = scored["score"]
            z_hist[iid] = stats["z"].dropna()
            latest = stats.loc[scored.index[-1]]
            sc_row = scored.iloc[-1]
            last = obs[iid]
            limit = STALE_AFTER_BDAYS.get(iid, DEFAULT_STALE_BDAYS)
            if last is not None and len(pd.bdate_range(last, as_of)) - 1 > limit:
                status = "stale"
        score = float(sc_row["score"]) if sc_row is not None else None
        indicators.append({
            "id": iid, "name": meta["name"], "dimension": meta["dimension"], "direction": meta["direction"],
            "window": meta["window"], "std_window": params["std_window"], "unit": UNITS.get(iid),
            "source": meta["source"], "series": meta["series"], "calculation": meta["calculation"],
            "why": meta["why"], "status": status,
            "last_observation": obs[iid].strftime("%Y-%m-%d") if obs[iid] is not None else None,
            "value": _num(latest["value"]) if latest is not None else None,
            "moving_average": _num(latest["ma"]) if latest is not None else None,
            "std_of_deviation": _num(latest["std"]) if latest is not None else None,
            "z": _num(latest["z"]) if sc_row is not None else None,
            "percentile": _num(100 * sc_row["F"], 1) if sc_row is not None else None,
            "history_obs": int(sc_row["n"]) if sc_row is not None else None,
            "method": sc_row["method"] if sc_row is not None else None,
            "score": _num(score, 2),
            "rating": rating(score) if score is not None else None,
            "_raw": (float(latest["value"]), float(latest["ma"]), float(latest["std"])) if sc_row is not None else None,
            "history": {
                "dates": [d.strftime("%Y-%m-%d") for d in s.index[-750:]],
                "values": [_num(v) for v in s.values[-750:]],
            },
        })

    weights = params["weights"]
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
    return indicators, dims, comp, hist, z_hist


# ----------------------------------------------------------------------------- benchmark
BACKTEST_JSON = ROOT / "data" / "processed" / "fixed_income_backtest.json"


def nfci_benchmark(as_of: pd.Timestamp) -> tuple[pd.Series, pd.Series, pd.Timestamp]:
    """Chicago Fed NFCI (positive = tighter than average) and a 0-100 score on the index's scale.

    Score = 100 x (1 - historical percentile of NFCI since 1971), no look-ahead, so 0 = tightest
    conditions on record so far (fear) and 100 = loosest (confidence). Values are dated by when they
    are published (the Wednesday after the week they cover), not the week-ending Friday.
    Returns (NFCI by publication date, score, latest week-ending date).
    """
    raw = src.fred("NFCI", start="1971-01-01").dropna()
    week_end = raw.index.max()
    pub = raw.copy()
    pub.index = pub.index + pd.offsets.BDay(3)
    pub = pub[pub.index <= as_of]
    F, _ = expanding_percentile(pub)
    return pub, 100 * (1 - F), week_end


def benchmark_block(hist: pd.DataFrame, nfci: pd.Series, score: pd.Series, week_end) -> dict:
    tail = score[score.index >= score.index.max() - pd.DateOffset(years=10)]
    block = {
        "name": "Chicago Fed National Financial Conditions Index (NFCI)",
        "source": "FRED: NFCI (weekly)",
        "latest_value": _num(nfci.iloc[-1], 3), "week_ending": week_end.strftime("%Y-%m-%d"),
        "latest_score": _num(score.iloc[-1], 1), "rating": rating(float(score.iloc[-1])),
        "history_10y": {"dates": [d.strftime("%Y-%m-%d") for d in tail.index],
                        "score": [_num(v, 1) for v in tail.values],
                        "value": [_num(v, 3) for v in nfci.reindex(tail.index).values]},
        "corr_live": None, "corr_backtest": None,
    }
    if "NFCI score" in hist and hist["NFCI score"].notna().sum() > 20:
        block["corr_live"] = _num(hist["Composite"].corr(hist["NFCI score"]), 2)
        block["corr_live_days"] = int(hist["NFCI score"].notna().sum())
    if BACKTEST_JSON.exists():
        bt = json.loads(BACKTEST_JSON.read_text(encoding="utf-8"))
        live = bt.get("variants", {}).get("LIVE", {})
        if live.get("corr_nfci") is not None:
            block["corr_backtest"] = live["corr_nfci"]
            block["backtest_span"] = f"{bt['eval_start'][:4]}-{bt['eval_end'][:4]}"
        if bt.get("benchmark"):
            block["auc_backtest"] = bt["benchmark"]["composite"]["auc_vs_calm"]
            block["auc_index_backtest"] = live.get("composite", {}).get("auc_vs_calm")
    return block


# ----------------------------------------------------------------------------- outputs
def _header(ws, row, labels):
    for j, h in enumerate(labels, start=1):
        c = ws.cell(row=row, column=j, value=h)
        c.font, c.fill = HEADER_FONT, HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")


def write_excel(wb, as_of, indicators, hist, z_hist):
    sc = wb["Scoring"]
    sc["B2"] = as_of.to_pydatetime()
    by_id = {i["id"]: i for i in indicators}
    for r in range(FIRST_ROW, LAST_ROW + 1):
        ind = by_id.get(sc.cell(row=r, column=COL["id"]).value)
        raw = ind["_raw"] if ind else None
        # Full precision, so Excel's z matches the Z History entry for today exactly.
        for key, k in (("value", 0), ("ma", 1), ("std", 2)):
            sc.cell(row=r, column=COL[key], value=raw[k] if raw else None)
        c = sc.cell(row=r, column=COL["status"],
                    value=f"{ind['status']} ({ind['last_observation'] or 'n/a'})" if ind else None)
        c.font = BODY_FONT

    # Z History: every z value each indicator has produced (the Scoring percentile formulas read this).
    if ZHIST_SHEET in wb.sheetnames:
        del wb[ZHIST_SHEET]
    zs = wb.create_sheet(ZHIST_SHEET)
    zs["A1"] = "Z-Score History (written by the pipeline; values, not formulas)"
    zs["A1"].font = Font(name="Arial", size=14, bold=True)
    zs["A2"] = ("Each indicator's full history of z = deviation / std. Scoring!L13:L23 ranks today's z against its column "
                "(historical percentile, no look-ahead).")
    zs["A2"].font = Font(name="Arial", size=10, italic=True)
    ids = [r for r in by_id]
    _header(zs, 5, ["Date"] + ids)
    zdf = pd.DataFrame(z_hist).reindex(columns=ids).sort_index()
    for i, (d, row) in enumerate(zdf.iterrows(), start=6):
        c = zs.cell(row=i, column=1, value=d.to_pydatetime())
        c.number_format, c.font = "yyyy-mm-dd", BODY_FONT
        for j, iid in enumerate(ids, start=2):
            v = row[iid]
            if pd.notna(v):
                zs.cell(row=i, column=j, value=float(v)).number_format = "0.000"
    zs.freeze_panes = "B6"
    zs.column_dimensions["A"].width = 12

    if HISTORY_SHEET in wb.sheetnames:
        del wb[HISTORY_SHEET]
    ws = wb.create_sheet(HISTORY_SHEET)
    ws["A1"] = "Score History (written by the pipeline; values, not formulas)"
    ws["A1"].font = Font(name="Arial", size=14, bold=True)
    ws["A2"] = ("Business days on which every reporting indicator had a score. Newest first. NFCI columns are the "
                "benchmark (not part of the score): NFCI score = 100 x (1 - historical percentile of NFCI since 1971).")
    ws["A2"].font = Font(name="Arial", size=10, italic=True)
    cols = ["Composite", DUR, CRED] + [c for c in ids if c in hist.columns] + [c for c in ("NFCI score", "NFCI") if c in hist.columns]
    _header(ws, 4, ["Date"] + cols)
    for i, (d, row) in enumerate(hist.iloc[::-1].iterrows(), start=5):
        c = ws.cell(row=i, column=1, value=d.to_pydatetime())
        c.number_format, c.font = "yyyy-mm-dd", BODY_FONT
        for j, col in enumerate(cols, start=2):
            v = row[col]
            c = ws.cell(row=i, column=j, value=None if pd.isna(v) else round(float(v), 3 if col == "NFCI" else 2))
            c.number_format, c.font = ("0.000" if col == "NFCI" else "0.0"), BODY_FONT
    ws.freeze_panes = "B5"
    for j in range(1, len(cols) + 2):
        ws.column_dimensions[ws.cell(row=4, column=j).column_letter].width = 12

    wb.calculation.fullCalcOnLoad = True
    try:
        wb.save(WORKBOOK)
        return True
    except PermissionError:
        print(f"WARNING: could not save {WORKBOOK.name}; close it in Excel and rerun. JSON/CSV were still written.")
        return False


def write_json(as_of, params, indicators, dims, comp, hist, bench=None):
    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    tail = hist.iloc[-750:]
    payload = {
        "dashboard": "Fixed-Income Market Sentiment Index",
        "as_of": as_of.strftime("%Y-%m-%d"),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scale": "0 = Fear, 100 = Confidence",
        "method": {"scoring": "historical percentile of z", "std_window": params["std_window"],
                   "std_min": params["std_min"], "pct_min": params["pct_min"], "cap": params["cap"]},
        "composite": {"score": _num(comp, 2), "rating": rating(comp) if comp is not None else None},
        "dimensions": dims,
        "indicators": [{k: v for k, v in i.items() if k != "_raw"} for i in indicators],
        "history": {
            "dates": [d.strftime("%Y-%m-%d") for d in tail.index],
            **{k: [_num(v, 3 if k == "NFCI" else 2) for v in tail[k]] for k in tail.columns},
        },
        "benchmark": bench,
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
    spec, params = read_spec(wb)

    # As-of = most recent completed U.S. trading session (SPY's last full close).
    as_of = src.yahoo_close("SPY").index.max()

    series = build_series(as_of)
    indicators, dims, comp, hist, z_hist = score_all(spec, params, series, as_of)
    nfci, nfci_score, week_end = nfci_benchmark(as_of)
    if len(hist):
        hist["NFCI score"] = nfci_score.reindex(hist.index, method="ffill")
        hist["NFCI"] = nfci.reindex(hist.index, method="ffill")
    bench = benchmark_block(hist, nfci, nfci_score, week_end)

    saved = "skipped (--no-excel)" if args.no_excel else write_excel(wb, as_of, indicators, hist, z_hist)
    write_json(as_of, params, indicators, dims, comp, hist, bench)
    write_csv(hist)

    print(f"Fixed-Income Sentiment as of {as_of:%Y-%m-%d}")
    for i in indicators:
        sc = f"{i['score']:5.1f}" if i["score"] is not None else "  -- "
        print(f"  {i['id']}  {sc}  {i['rating'] or '':<18} {i['name']:<30} "
              f"[{i['status']}, {i['method']}, n={i['history_obs']}, last obs {i['last_observation']}]")
    for k, d in dims.items():
        print(f"  {k:<24} {d['score']}  {d['rating']}  ({d['reporting']} of {d['total']} reporting)")
    print(f"  COMPOSITE  {_num(comp, 2)}  {rating(comp) if comp is not None else ''}")
    print(f"  Benchmark NFCI {bench['latest_value']} (week ending {bench['week_ending']}) -> score {bench['latest_score']}; "
          f"corr with Composite: live {bench['corr_live']}, backtest {bench['corr_backtest']}")
    print(f"  History rows: {len(hist)} | Excel saved: {saved} | JSON: {JSON_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
