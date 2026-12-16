"""Turn SEC company facts into a quarterly table of debt, leases, cash and trailing-12-month flows.

Companies tag the same line item differently (and switch tags over time), so each item has a ranked list of
concepts (see sec.CONCEPTS) and, for each period, the best-ranked concept that has a value is used.
Flow items (income, cash flow) are reported as quarters, year-to-date totals and fiscal years; the trailing
12 months is the fiscal-year value when a year ends that day, otherwise
    previous fiscal year + this year-to-date - the same year-to-date period a year earlier.
Each row is dated by when it became public (the filing date), so history never uses figures before they existed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

INSTANT = ["LongTermDebt", "DebtCombined", "LongTermDebtNoncurrent", "LongTermDebtCurrent", "NotesNoncurrent", "NotesCurrent",
           "SeniorNotes", "SecuredDebt", "UnsecuredDebt", "LineOfCredit", "ConvertibleDebt", "DebtInstrument", "Maturities12m",
           "ShortTermBorrowings", "CommercialPaper",
           "FinanceLease", "FinanceLeaseNoncurrent", "FinanceLeaseCurrent", "OperatingLease", "OperatingLeaseNoncurrent",
           "OperatingLeaseCurrent", "IfrsLease", "IfrsLeaseNoncurrent", "IfrsLeaseCurrent", "Cash", "ShortTermInvestments"]
FLOWS = ["OperatingIncome", "DandA", "InterestExpense", "OperatingCashFlow", "Capex"]


def _instant(facts: pd.DataFrame, item: str) -> pd.DataFrame:
    """end -> (val, filed) using the best-ranked concept per end date and the latest filing of it."""
    f = facts[(facts["item"] == item) & facts["start"].isna()]
    if f.empty:
        return pd.DataFrame(columns=["val", "filed"])
    f = f.sort_values(["end", "rank", "filed"], ascending=[True, True, False])
    best = f.groupby("end").first()
    return best[["val", "filed"]]


def _ttm_one_concept(f: pd.DataFrame) -> pd.DataFrame:
    f = f.copy()
    f["days"] = (f["end"] - f["start"]).dt.days
    f = f.sort_values("filed").drop_duplicates(["start", "end"], keep="last")
    annual = f[(f["days"] >= 350) & (f["days"] <= 380)]
    by_end_annual = annual.set_index("end")
    out = {}
    for end, g in f.groupby("end"):
        if end in by_end_annual.index:
            row = by_end_annual.loc[[end]].iloc[-1]
            out[end] = (row["val"], row["filed"])
            continue
        ytd = g[(g["days"] >= 80) & (g["days"] < 350)].sort_values("days", ascending=False)
        done = False
        for _, y in ytd.iterrows():
            fy_prev = annual[(annual["end"] >= y["start"] - pd.Timedelta(days=8)) & (annual["end"] <= y["start"])]
            prev = f[(f["end"] >= end - pd.Timedelta(days=372)) & (f["end"] <= end - pd.Timedelta(days=358))
                     & ((f["days"] - y["days"]).abs() <= 10)]
            if len(fy_prev) and len(prev):
                out[end] = (fy_prev["val"].iloc[-1] + y["val"] - prev["val"].iloc[-1], y["filed"])
                done = True
                break
        if not done:
            q = f[(f["days"] >= 80) & (f["days"] <= 100)]
            last4 = [q[(q["end"] >= end - pd.Timedelta(days=91 * k + 8)) & (q["end"] <= end - pd.Timedelta(days=91 * k - 8))]
                     for k in range(4)]
            if all(len(x) for x in last4):
                out[end] = (sum(x["val"].iloc[-1] for x in last4), g["filed"].max())
    return pd.DataFrame.from_dict(out, orient="index", columns=["val", "filed"]).sort_index()


def _ttm(facts: pd.DataFrame, item: str) -> pd.DataFrame:
    f = facts[(facts["item"] == item) & facts["start"].notna()]
    if f.empty:
        return pd.DataFrame(columns=["val", "filed"])
    parts = []
    for rank, g in f.groupby("rank"):
        t = _ttm_one_concept(g)
        t["rank"] = rank
        parts.append(t)
    allp = pd.concat(parts)
    allp.index.name = "end"
    return allp.reset_index().sort_values(["end", "rank"]).groupby("end").first()[["val", "filed"]]


def _shares(facts: pd.DataFrame) -> pd.DataFrame:
    f = facts[(facts["item"] == "Shares") & facts["start"].notna()].copy()
    if f.empty:
        return pd.DataFrame(columns=["val", "filed"])
    f["days"] = (f["end"] - f["start"]).dt.days
    f = f.sort_values(["end", "rank", "days", "filed"], ascending=[True, True, True, False])
    return f.groupby("end").first()[["val", "filed"]]


def quarterly_table(facts: pd.DataFrame) -> pd.DataFrame:
    """One row per reported period end, in USD (shares in shares). Columns described in the module docstring."""
    if facts is None or facts.empty:
        return pd.DataFrame()
    inst = {k: _instant(facts, k) for k in INSTANT}
    flows = {k: _ttm(facts, k) for k in FLOWS}
    shares = _shares(facts)
    ends = sorted(set().union(*[set(v.index) for v in inst.values()]))
    rows = []
    for e in ends:
        g = lambda k: inst[k]["val"].get(e, np.nan)  # noqa: E731
        has = lambda k: e in inst[k].index  # noqa: E731
        stb = np.nansum([g("ShortTermBorrowings"), g("CommercialPaper")])
        s = lambda *ks: np.nansum([g(k) for k in ks]) if any(has(k) for k in ks) else np.nan  # noqa: E731
        # Alternative complete totals of financial debt; companies label debt differently, so take the largest.
        complete = [
            g("LongTermDebt") + stb if has("LongTermDebt") else np.nan,
            s("LongTermDebtNoncurrent", "LongTermDebtCurrent") + stb if (has("LongTermDebtNoncurrent") or has("LongTermDebtCurrent")) else np.nan,
            g("DebtCombined") if has("DebtCombined") else np.nan,
            s("NotesNoncurrent", "NotesCurrent") + stb if has("NotesNoncurrent") else np.nan,
            s("SeniorNotes", "SecuredDebt", "UnsecuredDebt", "LineOfCredit", "ConvertibleDebt") + stb
            if (has("SecuredDebt") or has("UnsecuredDebt") or has("LineOfCredit")) else np.nan,
        ]
        partial = [g("DebtInstrument"), g("ConvertibleDebt"), g("SeniorNotes")]
        comp_vals = [v for v in complete if np.isfinite(v)]
        part_vals = [v for v in partial if np.isfinite(v)]
        fin_total = max(comp_vals) if comp_vals else np.nan
        is_complete = bool(comp_vals)
        if not comp_vals and part_vals:
            fin_total = max(part_vals)
        cur = g("LongTermDebtCurrent") if has("LongTermDebtCurrent") else (g("NotesCurrent") if has("NotesCurrent") else np.nan)
        near = (cur if np.isfinite(cur) else (g("Maturities12m") if has("Maturities12m") else 0.0)) + stb
        fl = g("FinanceLease") if has("FinanceLease") else np.nansum([g("FinanceLeaseNoncurrent"), g("FinanceLeaseCurrent")])
        ol = g("OperatingLease") if has("OperatingLease") else np.nansum([g("OperatingLeaseNoncurrent"), g("OperatingLeaseCurrent")])
        il = g("IfrsLease") if has("IfrsLease") else np.nansum([g("IfrsLeaseNoncurrent"), g("IfrsLeaseCurrent")])
        leases = np.nansum([fl, ol, il])
        cash = np.nansum([g("Cash"), g("ShortTermInvestments")]) if has("Cash") else np.nan
        filed = max(v["filed"].get(e) for v in inst.values() if e in v.index)
        rows.append({"end": e, "filed": filed, "debt_fin": fin_total, "debt_complete": is_complete, "leases": leases,
                     "cash": cash, "near_term": near})
    q = pd.DataFrame(rows).set_index("end")
    # A quarter without a complete debt total keeps the last complete figure (or the partial one if larger).
    q["debt_carried_from"] = pd.NaT
    last_val, last_end = np.nan, None
    for e in q.index:
        if q.at[e, "debt_complete"]:
            last_val, last_end = q.at[e, "debt_fin"], e
        elif last_end is not None and (not np.isfinite(q.at[e, "debt_fin"]) or q.at[e, "debt_fin"] < last_val):
            q.at[e, "debt_fin"] = last_val
            q.at[e, "debt_carried_from"] = last_end
    # One-quarter glitches (a filing that tagged only part of the debt): below half of both neighbours -> previous value.
    v = q["debt_fin"].values.astype(float)
    for i in range(1, len(v) - 1):
        if np.isfinite(v[i]) and np.isfinite(v[i - 1]) and np.isfinite(v[i + 1]) and v[i] < 0.5 * v[i - 1] and v[i] < 0.5 * v[i + 1]:
            v[i] = v[i - 1]
    for i in range(1, len(v)):          # zero right after a nonzero quarter = tagging gap, not repayment
        if v[i] == 0 and np.isfinite(v[i - 1]) and v[i - 1] > 0:
            v[i] = v[i - 1]
    q["debt_fin"] = v
    for k, v in flows.items():
        q[k] = v["val"].reindex(q.index)
        q[k + "_filed"] = v["filed"].reindex(q.index)
    q["shares"] = shares["val"].reindex(q.index)
    q["debt"] = q["debt_fin"].fillna(0) + q["leases"].fillna(0)
    q.loc[q["debt_fin"].isna() & (q["leases"].fillna(0) == 0), "debt"] = np.nan
    q["ebitda"] = q["OperatingIncome"] + q["DandA"].fillna(0)
    # Only keep periods that look like full balance sheets (cash reported), and date each row by its filing.
    q = q[q["cash"].notna()]
    # A period's numbers became public with its own 10-Q/10-K: the FIRST filing that reports that period end.
    # (Later filings repeat it as a comparative; using their dates would hide quarters and look ahead.)
    ff = facts.assign(end=pd.to_datetime(facts["end"]), filed=pd.to_datetime(facts["filed"]))
    first = ff[ff["form"].astype(str).str.match(r"^(10-[QK]|20-F|40-F)")].groupby("end")["filed"].min()
    if first.empty:
        first = ff.groupby("end")["filed"].min()
    q["available"] = first.reindex(q.index).fillna(pd.concat([q["filed"], q["OperatingIncome_filed"]], axis=1).max(axis=1))
    q["debt_1y_ago"] = [q["debt"].asof(e - pd.Timedelta(days=330)) if (q.index <= e - pd.Timedelta(days=330)).any() else np.nan
                        for e in q.index]
    return q
