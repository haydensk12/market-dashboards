"""SEC EDGAR data: company financials (XBRL "company facts") and filing history.

SEC's fair-access policy requires every automated request to identify itself with a contact. The pipeline reads
it from the SEC_USER_AGENT environment variable (a GitHub secret in Actions, a user environment variable locally)
and never writes it anywhere. Requests are kept under SEC's limit of 10 per second.

Raw company-facts files are large, so only the handful of line items the dashboards use are kept, in compact
CSVs under data/raw/sec/ (one per company). If SEC cannot be reached, those cached CSVs are used.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
SEC_DIR = ROOT / "data" / "raw" / "sec"
SEC_DIR.mkdir(parents=True, exist_ok=True)
TIMEOUT = (10, 60)
_last_call = [0.0]


def _log(msg: str) -> None:
    print(msg, flush=True)


def _user_agent() -> str | None:
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if not ua and sys.platform == "win32":
        # A user variable set after this program's parent process started is not inherited yet; read it directly.
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                ua = str(winreg.QueryValueEx(k, "SEC_USER_AGENT")[0]).strip()
        except OSError:
            ua = ""
    return ua or None


def available() -> bool:
    return _user_agent() is not None


def _get(url: str) -> requests.Response:
    ua = _user_agent()
    if not ua:
        raise RuntimeError("SEC_USER_AGENT is not set (SEC requires a contact in every request)")
    wait = 0.12 - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    r = requests.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=TIMEOUT)
    r.raise_for_status()
    return r


# --------------------------------------------------------------------------- tickers -> CIK
def cik_map() -> dict[str, int]:
    path = SEC_DIR / "company_tickers.csv"
    try:
        j = _get("https://www.sec.gov/files/company_tickers.json").json()
        df = pd.DataFrame([{"ticker": v["ticker"], "cik": int(v["cik_str"]), "title": v["title"]} for v in j.values()])
        df.to_csv(path, index=False, lineterminator="\n")
    except Exception as e:
        if not path.exists():
            raise
        _log(f"  SEC ticker list unavailable ({type(e).__name__}); using cached copy")
        df = pd.read_csv(path)
    return dict(zip(df["ticker"], df["cik"]))


# --------------------------------------------------------------------------- company facts
# Line items kept, by concept. us-gaap first; ifrs-full covers foreign filers (20-F).
CONCEPTS = {
    # balance sheet (instant)
    "LongTermDebt": ["us-gaap:LongTermDebt"],                       # total incl. current portion
    "DebtCombined": ["us-gaap:DebtLongtermAndShorttermCombinedAmount"],
    "LongTermDebtNoncurrent": ["us-gaap:LongTermDebtNoncurrent", "us-gaap:ConvertibleNotesPayableNoncurrent",
                               "us-gaap:ConvertibleDebtNoncurrent", "us-gaap:SeniorNotesNoncurrent",
                               "us-gaap:OtherLongTermDebtNoncurrent", "us-gaap:SecuredLongTermDebt",
                               "ifrs-full:NoncurrentPortionOfNoncurrentBorrowings", "ifrs-full:NoncurrentBorrowings"],
    "LongTermDebtCurrent": ["us-gaap:LongTermDebtCurrent", "us-gaap:DebtCurrent", "us-gaap:ConvertibleNotesPayableCurrent",
                            "us-gaap:ConvertibleDebtCurrent",
                            "ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings", "ifrs-full:CurrentBorrowings"],
    "NotesNoncurrent": ["us-gaap:LongTermNotesAndLoans", "us-gaap:LongTermNotesPayable"],
    "NotesCurrent": ["us-gaap:NotesPayableCurrent"],
    "SeniorNotes": ["us-gaap:SeniorNotes", "us-gaap:SeniorLongTermNotes"],
    "SecuredDebt": ["us-gaap:SecuredDebt"],
    "UnsecuredDebt": ["us-gaap:UnsecuredDebt"],
    "LineOfCredit": ["us-gaap:LineOfCredit", "us-gaap:LongTermLineOfCredit"],
    "ConvertibleDebt": ["us-gaap:ConvertibleDebt", "us-gaap:ConvertibleNotesPayable"],
    "DebtInstrument": ["us-gaap:DebtInstrumentCarryingAmount"],
    "Maturities12m": ["us-gaap:LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"],
    "ShortTermBorrowings": ["us-gaap:ShortTermBorrowings"],
    "CommercialPaper": ["us-gaap:CommercialPaper"],
    "FinanceLease": ["us-gaap:FinanceLeaseLiability"],
    "FinanceLeaseNoncurrent": ["us-gaap:FinanceLeaseLiabilityNoncurrent"],
    "FinanceLeaseCurrent": ["us-gaap:FinanceLeaseLiabilityCurrent"],
    "OperatingLease": ["us-gaap:OperatingLeaseLiability"],
    "OperatingLeaseNoncurrent": ["us-gaap:OperatingLeaseLiabilityNoncurrent"],
    "OperatingLeaseCurrent": ["us-gaap:OperatingLeaseLiabilityCurrent"],
    "IfrsLease": ["ifrs-full:LeaseLiabilities"],
    "IfrsLeaseNoncurrent": ["ifrs-full:NoncurrentLeaseLiabilities"],
    "IfrsLeaseCurrent": ["ifrs-full:CurrentLeaseLiabilities"],
    "Cash": ["us-gaap:CashAndCashEquivalentsAtCarryingValue",
             "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "ifrs-full:CashAndCashEquivalents"],
    "ShortTermInvestments": ["us-gaap:ShortTermInvestments", "us-gaap:MarketableSecuritiesCurrent",
                             "us-gaap:AvailableForSaleSecuritiesDebtSecuritiesCurrent", "ifrs-full:CurrentInvestments"],
    # flows (duration)
    "OperatingIncome": ["us-gaap:OperatingIncomeLoss", "ifrs-full:ProfitLossFromOperatingActivities"],
    "DandA": ["us-gaap:DepreciationDepletionAndAmortization", "us-gaap:DepreciationAndAmortization",
              "us-gaap:DepreciationAmortizationAndAccretionNet", "us-gaap:Depreciation",
              "ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense", "ifrs-full:DepreciationAndAmortisationExpense"],
    "InterestExpense": ["us-gaap:InterestExpense", "us-gaap:InterestExpenseNonoperating", "us-gaap:InterestExpenseDebt",
                        "us-gaap:InterestAndDebtExpense", "ifrs-full:FinanceCosts", "ifrs-full:InterestExpense"],
    "OperatingCashFlow": ["us-gaap:NetCashProvidedByUsedInOperatingActivities",
                          "ifrs-full:CashFlowsFromUsedInOperatingActivities"],
    "Capex": ["us-gaap:PaymentsToAcquirePropertyPlantAndEquipment", "us-gaap:PaymentsToAcquireProductiveAssets",
              "us-gaap:PaymentsToAcquireOtherPropertyPlantAndEquipment", "us-gaap:PaymentsToDevelopRealEstateAssets",
              "ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"],
    "Shares": ["us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
               "us-gaap:WeightedAverageNumberOfSharesOutstandingBasic",
               "ifrs-full:AdjustedWeightedAverageShares", "ifrs-full:WeightedAverageShares"],
}
UNITS_OK = {"USD", "shares"}


def _facts_rows(j: dict) -> list[dict]:
    rows = []
    for item, concepts in CONCEPTS.items():
        for rank, qual in enumerate(concepts):
            tax, name = qual.split(":")
            node = j.get("facts", {}).get(tax, {}).get(name)
            if not node:
                continue
            for unit, vals in node.get("units", {}).items():
                if unit not in UNITS_OK:
                    continue
                for v in vals:
                    rows.append({"item": item, "concept": name, "rank": rank, "start": v.get("start"), "end": v["end"],
                                 "val": v["val"], "form": v.get("form"), "filed": v.get("filed"), "fp": v.get("fp")})
    return rows


def company_facts(ticker: str, cik: int | None) -> pd.DataFrame:
    """Long table of the kept line items: item, concept, rank, start, end, val, form, filed."""
    path = SEC_DIR / f"facts_{ticker}.csv"
    if cik is not None:
        try:
            j = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json").json()
            # Explicit columns: a newly listed company can have no XBRL facts yet (e.g. only an S-1 on file).
            df = pd.DataFrame(_facts_rows(j), columns=["item", "concept", "rank", "start", "end", "val", "form", "filed", "fp"])
            df.to_csv(path, index=False, lineterminator="\n")
            _log(f"  SEC facts {ticker}: {len(df)} values")
        except Exception as e:
            _log(f"  SEC facts {ticker}: DOWNLOAD FAILED ({type(e).__name__}: {e}); using cache")
    if not path.exists():
        return pd.DataFrame(columns=["item", "concept", "rank", "start", "end", "val", "form", "filed", "fp"])
    df = pd.read_csv(path, parse_dates=["start", "end", "filed"])
    return df


# --------------------------------------------------------------------------- filings (borrowing pace)
def debt_filings(ticker: str, cik: int | None) -> pd.DataFrame:
    """Dates of filings that signal new borrowing: 8-K item 2.03 (new direct financial obligation) and 424B2
    (prospectus for a debt takedown off a shelf)."""
    path = SEC_DIR / f"debt_filings_{ticker}.csv"
    if cik is not None:
        try:
            j = _get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
            blocks = [j["filings"]["recent"]]
            for f in j["filings"].get("files", []):
                blocks.append(_get(f"https://data.sec.gov/submissions/{f['name']}").json())
            rows = []
            for b in blocks:
                for form, date, items in zip(b["form"], b["filingDate"], b.get("items", [""] * len(b["form"]))):
                    if form == "424B2" or (form in ("8-K", "8-K/A") and "2.03" in str(items).split(",")):
                        rows.append({"date": date, "form": form, "items": items})
            df = pd.DataFrame(rows, columns=["date", "form", "items"]).drop_duplicates()
            df.to_csv(path, index=False, lineterminator="\n")
            _log(f"  SEC filings {ticker}: {len(df)} debt filings")
        except Exception as e:
            _log(f"  SEC filings {ticker}: DOWNLOAD FAILED ({type(e).__name__}: {e}); using cache")
    if not path.exists():
        return pd.DataFrame(columns=["date", "form", "items"])
    return pd.read_csv(path, parse_dates=["date"])
