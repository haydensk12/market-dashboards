"""Full financial statements from SEC EDGAR for the DCF: income statement, cash flow and balance-sheet items.

Builds on sec.py (same fair-access rules: SEC_USER_AGENT contact, under 10 requests a second).

* Company facts (XBRL) are large, so they are downloaded only when the company has filed a new 10-K, 10-Q,
  20-F or 40-F since the cached copy (checked through the much smaller submissions file), and only the line
  items below are kept, in data/raw/sec/dcf_facts_<TICKER>.csv.
* Foreign filers report in their own currency (ASML in euros, PDD in yuan...). Values are kept with their unit
  and converted to US dollars at the latest exchange rate by the caller.
* Submissions also give the company profile (SIC industry, state, fiscal year end) and links to the latest
  annual and quarterly reports.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import sec
from .fundamentals import _instant, _ttm

SEC_DIR = sec.SEC_DIR

EXTRA = {
    "Revenue": ["us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
                "us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax", "us-gaap:SalesRevenueNet",
                "us-gaap:SalesRevenueGoodsNet", "us-gaap:RevenuesNetOfInterestExpense", "us-gaap:RegulatedAndUnregulatedOperatingRevenue",
                "us-gaap:ElectricUtilityRevenue",
                "ifrs-full:Revenue", "ifrs-full:RevenueFromContractsWithCustomers"],
    "GrossProfit": ["us-gaap:GrossProfit", "ifrs-full:GrossProfit"],
    "RandD": ["us-gaap:ResearchAndDevelopmentExpense", "us-gaap:ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
              "ifrs-full:ResearchAndDevelopmentExpense"],
    "PretaxIncome": ["us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                     "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
                     "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
                     "ifrs-full:ProfitLossBeforeTax"],
    "IncomeTax": ["us-gaap:IncomeTaxExpenseBenefit", "ifrs-full:IncomeTaxExpenseContinuingOperations"],
    "NetIncome": ["us-gaap:NetIncomeLoss", "us-gaap:ProfitLoss", "ifrs-full:ProfitLossAttributableToOwnersOfParent",
                  "ifrs-full:ProfitLoss"],
    "SBC": ["us-gaap:ShareBasedCompensation", "us-gaap:AllocatedShareBasedCompensationExpense",
            "ifrs-full:AdjustmentsForSharebasedPayments"],
    "AmortIntangibles": ["us-gaap:AmortizationOfIntangibleAssets", "us-gaap:AmortizationOfAcquiredIntangibleAssets",
                         "ifrs-full:AmortisationExpense"],
    "Acquisitions": ["us-gaap:PaymentsToAcquireBusinessesNetOfCashAcquired",
                     "ifrs-full:CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities"],
    "Buybacks": ["us-gaap:PaymentsForRepurchaseOfCommonStock", "ifrs-full:PaymentsToAcquireOrRedeemEntitysShares"],
    "Dividends": ["us-gaap:PaymentsOfDividendsCommonStock", "us-gaap:PaymentsOfDividends",
                  "ifrs-full:DividendsPaidClassifiedAsFinancingActivities"],
    # balance sheet (instant)
    "AssetsCurrent": ["us-gaap:AssetsCurrent", "ifrs-full:CurrentAssets"],
    "LiabilitiesCurrent": ["us-gaap:LiabilitiesCurrent", "ifrs-full:CurrentLiabilities"],
    "Assets": ["us-gaap:Assets", "ifrs-full:Assets"],
    "Equity": ["us-gaap:StockholdersEquity", "ifrs-full:EquityAttributableToOwnersOfParent"],
    "MinorityInterest": ["us-gaap:MinorityInterest", "ifrs-full:NoncontrollingInterests"],
    "Goodwill": ["us-gaap:Goodwill", "ifrs-full:Goodwill"],
    "SharesOutstanding": ["dei:EntityCommonStockSharesOutstanding"],
}
CONCEPTS = {**sec.CONCEPTS, **EXTRA}
FLOW_ITEMS = ["Revenue", "GrossProfit", "OperatingIncome", "RandD", "PretaxIncome", "IncomeTax", "NetIncome", "DandA",
              "InterestExpense", "OperatingCashFlow", "Capex", "SBC", "Acquisitions", "Buybacks", "Dividends",
              "AmortIntangibles"]
INSTANT_ITEMS = ["AssetsCurrent", "LiabilitiesCurrent", "Assets", "Equity", "MinorityInterest", "Goodwill", "Cash",
                 "ShortTermInvestments", "FinanceLease", "FinanceLeaseNoncurrent", "FinanceLeaseCurrent", "IfrsLease",
                 "IfrsLeaseNoncurrent", "IfrsLeaseCurrent", "OperatingLease", "OperatingLeaseNoncurrent", "OperatingLeaseCurrent",
                 "LongTermDebtCurrent", "ShortTermBorrowings", "CommercialPaper", "NotesCurrent"]
FORMS = re.compile(r"^(10-K|10-Q|20-F|40-F)")
COLS = ["item", "concept", "rank", "start", "end", "val", "unit", "form", "filed", "fp"]


def _log(msg: str) -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------------- submissions (profile + freshness)
def submissions(ticker: str, cik: int) -> dict:
    """Company profile and recent report links. Cached as JSON; falls back to the cache when SEC is unreachable."""
    path = SEC_DIR / f"submissions_{ticker}.json"
    try:
        j = sec._get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
        rec = j.get("filings", {}).get("recent", {})
        reports = []
        for form, date, acc, doc, rdate in zip(rec.get("form", []), rec.get("filingDate", []), rec.get("accessionNumber", []),
                                               rec.get("primaryDocument", []), rec.get("reportDate", [])):
            if FORMS.match(form) and not form.endswith("/A"):
                reports.append({"form": form, "filed": date, "period": rdate,
                                "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}"})
        addr = (j.get("addresses") or {}).get("business") or {}
        prof = {"cik": cik, "name": j.get("name"), "sic": j.get("sic"), "sic_desc": j.get("sicDescription"),
                "state_inc": j.get("stateOfIncorporationDescription") or j.get("stateOfIncorporation"),
                "fiscal_year_end": j.get("fiscalYearEnd"), "category": j.get("category"),
                "city": addr.get("city"), "region": addr.get("stateOrCountryDescription") or addr.get("stateOrCountry"),
                "exchanges": j.get("exchanges"), "website": j.get("website") or None,
                "reports": reports[:12]}
        path.write_text(json.dumps(prof, indent=1), encoding="utf-8")
        return prof
    except Exception as e:  # noqa: BLE001
        _log(f"  SEC submissions {ticker}: FAILED ({type(e).__name__}); using cache")
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"cik": cik, "reports": []}


def _rows(j: dict) -> list[dict]:
    rows = []
    for item, concepts in CONCEPTS.items():
        for rank, qual in enumerate(concepts):
            tax, name = qual.split(":")
            node = j.get("facts", {}).get(tax, {}).get(name)
            if not node:
                continue
            for unit, vals in node.get("units", {}).items():
                if "/" in unit or unit == "pure":
                    continue
                for v in vals:
                    rows.append({"item": item, "concept": name, "rank": rank, "start": v.get("start"), "end": v["end"],
                                 "val": v["val"], "unit": unit, "form": v.get("form"), "filed": v.get("filed"), "fp": v.get("fp")})
    return rows


def facts(ticker: str, cik: int | None, latest_report: str | None) -> pd.DataFrame:
    """Long table of DCF line items (all units). Re-downloads only if a newer report than the cache exists."""
    path = SEC_DIR / f"dcf_facts_{ticker}.csv"
    stamp = SEC_DIR / f"dcf_facts_{ticker}.stamp"
    cached = stamp.read_text().strip() if stamp.exists() else ""
    if cik is not None and (not path.exists() or (latest_report and latest_report > cached)):
        try:
            j = sec._get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json").json()
            df = pd.DataFrame(_rows(j), columns=COLS)
            df.to_csv(path, index=False, lineterminator="\n")
            stamp.write_text(latest_report or "")
            _log(f"  SEC facts {ticker}: {len(df)} values (new report {latest_report})")
        except Exception as e:  # noqa: BLE001
            _log(f"  SEC facts {ticker}: DOWNLOAD FAILED ({type(e).__name__}: {e}); using cache")
    if not path.exists():
        return pd.DataFrame(columns=COLS)
    return pd.read_csv(path, parse_dates=["start", "end", "filed"])


# --------------------------------------------------------------------------- currency
def reporting_currency(f: pd.DataFrame) -> str:
    money = f[~f["unit"].isin(["shares"])]
    if money.empty:
        return "USD"
    rev = money[money["item"].isin(["Revenue", "OperatingIncome", "NetIncome"])]
    rev = rev if len(rev) else money
    recent = rev[rev["end"] >= rev["end"].max() - pd.Timedelta(days=400)]   # companies can change currency (e.g. Nebius)
    return (recent if len(recent) else rev)["unit"].value_counts().idxmax()


def to_usd(f: pd.DataFrame, fx_usd_per_unit: dict[str, float]) -> tuple[pd.DataFrame, str]:
    """Keep one currency (the reporting currency) plus share counts, converted to USD."""
    cur = reporting_currency(f)
    rate = fx_usd_per_unit.get(cur)
    if rate is None:
        raise ValueError(f"no exchange rate for {cur}")
    g = f[f["unit"].isin([cur, "shares"])].copy()
    g["val"] = g["val"].astype(float)
    money = g["unit"] == cur
    g.loc[money, "val"] = g.loc[money, "val"].astype(float) * rate
    return g, cur


# --------------------------------------------------------------------------- statements
def statements(f: pd.DataFrame) -> dict:
    """TTM series per flow item, instant series per balance item, and the fiscal-year ends.

    Returns {"ttm": DataFrame (index=end, columns=items), "inst": DataFrame, "fy_ends": [Timestamp], "annual_only": bool}.
    """
    ttm = pd.DataFrame({k: _ttm(f, k)["val"] for k in FLOW_ITEMS})
    inst = pd.DataFrame({k: _instant(f, k)["val"] for k in INSTANT_ITEMS})
    ttm.index = pd.to_datetime(ttm.index)
    inst.index = pd.to_datetime(inst.index)
    dur = f[f["start"].notna() & (f["item"] == "Revenue")].copy()
    if dur.empty:
        dur = f[f["start"].notna() & (f["item"] == "OperatingIncome")].copy()
    dur["days"] = (dur["end"] - dur["start"]).dt.days
    fy_ends = sorted(pd.to_datetime(dur.loc[(dur["days"] >= 350) & (dur["days"] <= 380) &
                                            dur["form"].astype(str).str.match(r"^(10-K|20-F|40-F)"), "end"].unique()))
    q_forms = f[f["form"].astype(str).str.startswith("10-Q")]
    annual_only = q_forms.empty or q_forms["end"].max() < f["end"].max() - pd.Timedelta(days=400)
    # shares: latest-quarter diluted weighted average (covers every share class), else dei shares outstanding (sum of classes)
    sh = f[(f["item"] == "Shares") & f["start"].notna()].copy()
    shares = None
    if len(sh):
        sh["days"] = (sh["end"] - sh["start"]).dt.days
        sh = sh.sort_values(["end", "rank", "days", "filed"], ascending=[True, True, True, False])
        last = sh.groupby("end").first()
        shares = (last.index[-1], float(last["val"].iloc[-1]), str(last["concept"].iloc[-1]))
    so = f[(f["item"] == "SharesOutstanding")]
    shares_out = None
    if len(so):
        so = so.sort_values("filed").drop_duplicates(["end", "concept", "val"], keep="last")
        lastd = so["end"].max()
        latest = so[so["end"] == lastd]
        shares_out = (lastd, float(latest.drop_duplicates("val")["val"].sum()))
    return {"ttm": ttm.sort_index(), "inst": inst.sort_index(), "fy_ends": fy_ends, "annual_only": bool(annual_only),
            "shares_diluted": shares, "shares_outstanding": shares_out, "annualized": annualized(f)}


def annualized(f: pd.DataFrame) -> dict:
    """Fallback for new listings with under a year of reports: each flow item's longest period ending on the latest
    report date, scaled to 365 days (e.g. a 9-month year-to-date x 12/9). Returns {"end": Timestamp, "days": int, item: value}."""
    dur = f[f["start"].notna() & f["item"].isin(FLOW_ITEMS)].copy()
    if dur.empty:
        return {}
    dur["days"] = (dur["end"] - dur["start"]).dt.days
    dur = dur[dur["days"] >= 80]
    rev = dur[dur["item"] == "Revenue"]
    if rev.empty:
        return {}
    end = rev["end"].max()
    out = {"end": end, "days": int(rev.loc[rev["end"] == end, "days"].max())}
    for item, g in dur[dur["end"] == end].groupby("item"):
        g = g.sort_values(["days", "rank", "filed"], ascending=[False, True, False])
        r = g.iloc[0]
        out[item] = float(r["val"]) * 365.0 / r["days"]
    return out


def debt_at(f: pd.DataFrame, end) -> dict:
    """Financial debt at a balance-sheet date, using the same ranked tagging logic as the AI Debt Health dashboard."""
    from .fundamentals import quarterly_table
    q = quarterly_table(f)
    if q.empty:
        return {"debt_fin": np.nan, "end": None}
    q = q[q.index <= end] if end is not None else q
    if q.empty:
        return {"debt_fin": np.nan, "end": None}
    row = q.iloc[-1]
    return {"debt_fin": float(row["debt_fin"]) if np.isfinite(row["debt_fin"]) else 0.0, "end": q.index[-1],
            "near_term": float(row["near_term"]) if np.isfinite(row["near_term"]) else 0.0}
