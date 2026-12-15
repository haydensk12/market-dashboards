"""Data fetchers shared by every dashboard.

Each fetcher returns a pandas Series indexed by date (DatetimeIndex, sorted) and
merges what it downloads into a local CSV cache under data/raw/. The cache means
history keeps growing over time even when a source only serves a rolling window
(for example, FRED keeps just ~3 years of the ICE BofA spread series).
"""
from __future__ import annotations

import io
import os
import warnings
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (fixed-income-dashboard data pipeline)"}
TIMEOUT = (10, 45)  # (connect, read) seconds


def _log(msg: str) -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------------- cache
def _cache_merge(name: str, fresh: pd.Series) -> pd.Series:
    """Merge freshly downloaded data into data/raw/<name>.csv (fresh values win)."""
    path = RAW_DIR / f"{name}.csv"
    fresh = fresh.dropna().sort_index()
    fresh.index = pd.to_datetime(fresh.index).tz_localize(None).normalize()
    if path.exists():
        old = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
        merged = pd.concat([old[~old.index.isin(fresh.index)], fresh]).sort_index()
    else:
        merged = fresh
    merged = merged[~merged.index.duplicated(keep="last")]
    merged.rename("value").to_frame().to_csv(path, index_label="date", lineterminator="\n")
    _log(f"  {name}: downloaded {len(fresh)} rows, latest {merged.index.max():%Y-%m-%d}")
    return merged.rename(name)


def _cache_only(name: str, err: Exception | None = None) -> pd.Series:
    path = RAW_DIR / f"{name}.csv"
    if not path.exists():
        raise RuntimeError(f"{name}: download failed ({err}) and no cached copy exists")
    _log(f"  {name}: DOWNLOAD FAILED ({type(err).__name__ if err else 'error'}: {err}); using cached data")
    return pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0].rename(name)


# --------------------------------------------------------------------------- FRED
_FRED_DOWN = False  # set after a timeout so the remaining FRED series fail fast to cache


def fred(series_id: str, start: str = "2000-01-01") -> pd.Series:
    """Daily FRED series.

    With a FRED_API_KEY environment variable (free key from fred.stlouisfed.org), uses the
    official API, which works from cloud servers such as GitHub Actions. Without one, falls back
    to the public CSV download link, which works from a home connection but times out from cloud IPs.
    """
    global _FRED_DOWN
    name = f"fred_{series_id}"
    key = os.environ.get("FRED_API_KEY", "").strip()
    _log(f"Fetching FRED {series_id} ({'API' if key else 'CSV link'}) ...")
    if _FRED_DOWN:
        return _cache_only(name, RuntimeError("skipped: FRED timed out earlier in this run"))
    try:
        if key:
            r = requests.get(
                "https://api.stlouisfed.org/fred/series/observations",
                params={"series_id": series_id, "api_key": key, "file_type": "json", "observation_start": start},
                headers=HEADERS,
                timeout=TIMEOUT,
            )
            r.raise_for_status()
            obs = r.json()["observations"]
            s = pd.Series(pd.to_numeric([o["value"] for o in obs], errors="coerce"),
                          index=pd.to_datetime([o["date"] for o in obs]))
        else:
            r = requests.get(
                "https://fred.stlouisfed.org/graph/fredgraph.csv",
                params={"id": series_id, "cosd": start},
                headers=HEADERS,
                timeout=TIMEOUT,
            )
            r.raise_for_status()
            df = pd.read_csv(io.StringIO(r.text))
            s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").values,
                          index=pd.to_datetime(df.iloc[:, 0]))
        return _cache_merge(name, s)
    except Exception as e:
        if isinstance(e, (requests.Timeout, requests.ConnectionError)):
            _FRED_DOWN = True
        # Never let the key leak into logs via the request URL.
        msg = str(e).replace(key, "***") if key else str(e)
        return _cache_only(name, RuntimeError(msg))


# --------------------------------------------------------------------------- Yahoo
def yahoo_close(ticker: str, start: str = "2000-01-01", drop_unfinished_today: bool = True,
                adjusted: bool = True) -> pd.Series:
    """Daily close from Yahoo Finance.

    adjusted=True (default): total-return close (dividends and splits folded in).
    adjusted=False: the traded price only, so income paid out does not show up as a rising line.
    If run before 4:30 PM New York time, today's (still-moving) bar is dropped so
    the dashboard only ever uses completed closes.
    """
    import yfinance as yf

    name = "yahoo_" + ticker.replace("^", "").lower() + ("" if adjusted else "_price")
    _log(f"Fetching Yahoo {ticker}{'' if adjusted else ' (price only)'} ...")
    try:
        d = yf.download(ticker, start=start, auto_adjust=adjusted, progress=False, timeout=30, threads=False)
        s = d["Close"].squeeze().astype(float)
        if s.empty:
            raise RuntimeError("empty")
        if drop_unfinished_today:
            now_ny = pd.Timestamp.now(tz="America/New_York")
            if now_ny.hour * 60 + now_ny.minute < 16 * 60 + 30:
                s = s[s.index.normalize() < now_ny.tz_localize(None).normalize()]
        return _cache_merge(name, s)
    except Exception as e:
        return _cache_only(name, e)


# --------------------------------------------------------------------------- NY Fed ACM
ACM_URL = "https://www.newyorkfed.org/medialibrary/media/research/data_indicators/ACMTermPremium.xls"


def acm_term_premium(column: str = "ACMTP10") -> pd.Series:
    """Adrian-Crump-Moench term premium (daily sheet of the NY Fed workbook)."""
    name = f"nyfed_{column}"
    _log("Fetching NY Fed ACM term premium ...")
    try:
        r = requests.get(ACM_URL, headers=HEADERS, timeout=(10, 90))
        r.raise_for_status()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            df = pd.read_excel(io.BytesIO(r.content), sheet_name="ACM Daily", usecols=["DATE", column])
        s = pd.Series(df[column].astype(float).values, index=pd.to_datetime(df["DATE"], format="%d-%b-%Y"))
        return _cache_merge(name, s)
    except Exception as e:
        return _cache_only(name, e)


# --------------------------------------------------------------------------- Treasury auctions
def _f(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v


def _fd_metric(a: dict, metric: str) -> float | None:
    """One auction's metric from a Fiscal Data row."""
    if metric == "btc":
        return _f(a.get("bid_to_cover_ratio"))
    pd_acc, comp = _f(a.get("primary_dealer_accepted")), _f(a.get("comp_accepted"))
    return 100 * pd_acc / comp if pd_acc is not None and comp else None


def _td_metric(a: dict, metric: str) -> float | None:
    """One auction's metric from a TreasuryDirect row."""
    if metric == "btc":
        return _f(a.get("bidToCoverRatio"))
    parts = [_f(a.get(k)) for k in ("primaryDealersCompetitiveParAwarded", "directBiddersCompetitiveParAwarded",
                                     "indirectBiddersCompetitiveParAwarded")]
    if any(v is None for v in parts) or not sum(parts):
        return None
    return 100 * parts[0] / sum(parts)


def _fiscal_data_auctions(original_term: str, metric: str) -> pd.Series:
    """Full auction history (back to 2000) from Treasury's Fiscal Data API. Lags ~2 months."""
    r = requests.get(
        "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query",
        params={
            "filter": f"original_security_term:eq:{original_term},auction_date:gte:2000-01-01",
            "fields": "auction_date,security_type,bid_to_cover_ratio,primary_dealer_accepted,comp_accepted,"
                      "inflation_index_security,floating_rate",
            "page[size]": 10000,
        },
        headers=HEADERS,
        timeout=(10, 90),
    )
    r.raise_for_status()
    rows = [
        (a["auction_date"], _fd_metric(a, metric))
        for a in r.json()["data"]
        if a.get("security_type") in ("Note", "Bond")
        and a.get("inflation_index_security") != "Yes"
        and a.get("floating_rate") != "Yes"
    ]
    rows = [(d, v) for d, v in rows if v is not None]
    s = pd.Series([v for _, v in rows], index=pd.to_datetime([d for d, _ in rows]))
    return s[~s.index.duplicated(keep="last")].sort_index()


def _treasury_auction_metric(original_term: str, metric: str, name: str, label: str, days: int = 3000) -> pd.Series:
    """One value per auction (new issue + reopenings) of a nominal term, indexed by auction date.

    History comes from Fiscal Data (back to 2000); the latest auctions from TreasuryDirect,
    which is current but only returns recent results.
    """
    sec_type = "Bond" if original_term.startswith("30") else "Note"
    _log(f"Fetching Treasury {original_term} auction {label} history (Fiscal Data) ...")
    try:
        _cache_merge(name, _fiscal_data_auctions(original_term, metric))
    except Exception as e:
        _log(f"  Fiscal Data history unavailable ({type(e).__name__}); keeping cached history")
    _log(f"Fetching TreasuryDirect {original_term} auctions ({label}) ...")
    try:
        r = requests.get(
            "https://www.treasurydirect.gov/TA_WS/securities/auctioned",
            params={"format": "json", "type": sec_type, "days": days},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        rows = [
            (a["competitiveAuctionCloseDate"][:10], _td_metric(a, metric))
            for a in r.json()
            if a.get("originalSecurityTerm") == original_term
            and a.get("type") == sec_type
            and a.get("tips", "No") != "Yes"
            and a.get("floatingRate", "No") != "Yes"
            and a.get("competitiveAuctionCloseDate")
        ]
        rows = [(d, v) for d, v in rows if v is not None]
        s = pd.Series([v for _, v in rows], index=pd.to_datetime([d for d, _ in rows]))
        s = s[~s.index.duplicated(keep="last")]
        return _cache_merge(name, s)
    except Exception as e:
        return _cache_only(name, e)


def treasury_auction_bid_to_cover(original_term: str) -> pd.Series:
    """Bid-to-cover ratio per auction. original_term: "10-Year" or "30-Year"."""
    return _treasury_auction_metric(original_term, "btc", "treasury_btc_" + original_term.lower().replace("-", ""),
                                    "bid-to-cover")


def treasury_auction_dealer_share(original_term: str) -> pd.Series:
    """Primary dealer takedown: % of competitive awards taken by primary dealers, per auction."""
    return _treasury_auction_metric(original_term, "pd_share",
                                    "treasury_pdshare_" + original_term.lower().replace("-", ""), "dealer takedown")
