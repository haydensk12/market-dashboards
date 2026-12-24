"""Union Pacific + Norfolk Southern merger: synergy stress test built on STB regulatory filings.

    py pipeline/upns_merger.py            (downloads any missing STB files, rebuilds everything)
    py pipeline/upns_merger.py --offline  (use only the cached files in data/raw/stb_r1)

What it does
  1. Downloads each railroad's STB Annual Report Form R-1 (2014-2025 for UP and NS, 2024-2025 for BNSF and CSX)
     plus STB revisions, and the 2023-2024 Wage Forms A & B for UP and NS.
  2. Parses Schedules 200 (balance sheet), 210 (income statement), 410 (operating expenses, ~220 accounts),
     700/710 (mileage, locomotives) and 755 (operating statistics) with a generic R-1 parser.
  3. Regroups the ~220 expense accounts into 13 cost pools, benchmarks NS's unit costs against UP's, and tests
     each synergy category the applicants claimed at the STB against the cost pool it would have to come from.
  4. Builds pro forma operating ratios and returns on investment under five scenarios, and a synergy DCF
     compared with the premium UP agreed to pay.
Outputs: data/processed/upns_r1_extract.json, site/data/upns_merger.js, site/research/up-ns-synergy-model.xlsx.

All synergy claims are from the applicants' revised STB application (FD 36873, Apr 30 2026), Appendix B
"Summary of Benefits" (2023 dollars), and the joint proxy statement/prospectus (Oct 1 2025). See SOURCES.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from common import r1parse  # noqa: E402

RAW = ROOT / "data" / "raw" / "stb_r1"
PROCESSED = ROOT / "data" / "processed" / "upns_r1_extract.json"
SITE_JS = ROOT / "site" / "data" / "upns_merger.js"
XLSX = ROOT / "site" / "research" / "up-ns-synergy-model.xlsx"

STB = "https://www.stb.gov/wp-content/uploads/"
ECON = STB + "econdata/R1/"
R1_FILES = {
    ("UP", 2025): STB + "R1-UP-2025.zip", ("NS", 2025): STB + "R1-NS-2025.xlsx",
    ("UP", 2024): STB + "R1-UP-2024.zip", ("NS", 2024): STB + "R1-NS-2024.xlsx",
    ("UP", 2023): STB + "R1-UP-2023.xlsx", ("NS", 2023): STB + "R1-NS-2023.xlsx",
    ("UP", 2022): STB + "R1-UP-2022.xlsx", ("NS", 2022): STB + "R1-NS-2022.xlsx",
    ("UP", 2021): STB + "R1-UP-2021.xlsx", ("NS", 2021): STB + "R1-NS-2021.xlsx",
    ("UP", 2020): ECON + "UP/2020/R1-UP-2020.xlsx", ("NS", 2020): ECON + "NS/2020/R1-NS-2020.xlsx",
    ("UP", 2019): ECON + "UP/2019/R1-UP-2019.xlsx", ("NS", 2019): ECON + "NS/2019/R1-NS-2019.xlsx",
    ("UP", 2018): ECON + "UP/2018/R1-UP-2018.xlsx", ("NS", 2018): ECON + "NS/2018/R1-NS-2018.xlsx",
    ("UP", 2017): ECON + "UP/2017/R1-UP-2017.xlsx", ("NS", 2017): ECON + "NS/2017/R1-NS-2017.xlsx",
    ("UP", 2016): ECON + "UP/2016/R1-UP-2016.xlsx", ("NS", 2016): ECON + "NS/2016/R1-NS-2016.xlsx",
    ("UP", 2015): ECON + "UP/2015/R1-UP-2015-rev_06-15-2016.xlsx", ("NS", 2015): ECON + "NS/2015/R1-NS-2015.xlsx",
    ("UP", 2014): ECON + "UP/2014/R1-UP-2014.xlsx", ("NS", 2014): ECON + "NS/2014/R1-NS-2014.xlsx",
    ("BNSF", 2025): STB + "R1-BNSF-2025.xlsx", ("CSX", 2025): STB + "R1-CSX-2025.zip",
    ("BNSF", 2024): STB + "R1-BNSF-2024.xlsx", ("CSX", 2024): STB + "R1-CSX-2024.zip",
}
# STB-posted revisions that restate schedules we use (merged over the original filing)
REVISIONS = {
    ("UP", 2020): ECON + "UP/2020/R1-UP-2020-rev_04-02-2021.xlsx",
    ("UP", 2022): STB + "R1-UP-2022-REV-SCHEDULES-4-3-24.xlsx",
    ("NS", 2021): STB + "R1-NS-2021-REV-SCH710-4-11-22.xlsx",
    ("NS", 2022): STB + "R1-NS-2022-REV-SCH710-08-18-23.xlsx",
}
WAGE_FILES = {(rr, y): STB + f"WAGEAB-{rr}-{y}.xlsx" for rr in ("UP", "NS") for y in (2023, 2024)}
SCHEDULES = {"200", "210", "410", "700", "710", "755"}

SOURCES = {
    "r1": ("STB Annual Report Financial Data (Form R-1)", "https://www.stb.gov/reports-data/economic-data/annual-report-financial-data/"),
    "wage": ("STB Quarterly Wage A&B Data", "https://www.stb.gov/reports-data/economic-data/quarterly-wage-ab-data/"),
    "app": ("UP-NS Revised Merger Application, FD 36873 (Apr 30, 2026), App. B Summary of Benefits", "https://www.stb.gov/wp-content/uploads/UP-NS-Revised-Major-Merger-Application-April-30-2026-FD-36873.pdf"),
    "supp": ("UP-NS Supplemental Response to Decision No. 21 (Jul 27, 2026)", "https://dcms-external.s3.amazonaws.com/DCMS_External_PROD/1785186491665/311848.pdf"),
    "proxy": ("Joint Proxy Statement/Prospectus, 424B3 (Oct 1, 2025)", "https://www.sec.gov/Archives/edgar/data/100885/000119312525226560/d908896d424b3.htm"),
    "deck": ("UP investor presentation, 8-K Ex. 99.2 (Jul 29, 2025)", "https://www.sec.gov/Archives/edgar/data/100885/000119312525167154/d64537dex992.htm"),
    "release": ("UP-NS merger press release, 8-K Ex. 99.1 (Jul 29, 2025)", "https://www.sec.gov/Archives/edgar/data/100885/000119312525167154/d64537dex991.htm"),
    "dec21": ("STB Decision No. 21, accepting the revised application (May 28, 2026)", "https://dcms-external.s3.amazonaws.com/DCMS_External_PROD/1779972242620/53052.pdf"),
    "sched": ("STB Decision No. 30, procedural schedule (Aug 18, 2026)", "https://dcms-external.s3.amazonaws.com/DCMS_External_PROD/1787084164134/53195.pdf"),
    "dec9": ("STB Decision No. 9, rejecting the original application (Jan 16, 2026)", "https://www.stb.gov/wp-content/uploads/Jan-16-2026-STB-Decision-in-UP-NS-Merger-FD-36873.pdf"),
    "ra2025": ("STB Railroad Revenue Adequacy, 2025 Determination (EP 552 Sub-No. 30)", "https://public-inspection.federalregister.gov/2026-20878.pdf"),
    "ra2025news": ("Railway Age: STB finds four Class I railroads revenue adequate for 2025", "https://www.railwayage.com/regulatory/stb-finds-four-class-i-railroads-revenue-adequate-for-2025/"),
    "ra2024": ("Railway Age: STB finds two Class Is revenue adequate for 2024", "https://www.railwayage.com/regulatory/stb-two-class-is-revenue-adequate-for-2024/"),
}

# ---------------------------------------------------------------------------------------------------------
# The applicants' claims (2023 dollars, $ millions). Revised application App. B p.1-120; Janke, Hunt,
# Boyles/Mathur, Perkes and Parkerson verified statements; proxy p.109; supplement pp.78-81, 331-335.
# ---------------------------------------------------------------------------------------------------------
CLAIMS = {
    "cost_categories": [  # name, normal-year $M, what it is (per the verified statements)
        ("Personnel (non-agreement)", 260, "Management and staff positions: NS cuts 858 of 4,174 (21%), UP cuts 280 of 4,912 (6%)"),
        ("G&A / technology", 198, "Software licence consolidation (~$90M), managed services and contractors (~$60M), G&A non-labor ($36M)"),
        ("Personnel (agreement)", 131, "Union craft positions: 1,156 fewer from the operating plan by Year 3, handled by attrition"),
        ("Rail operations", 111, "Fewer train, locomotive and car miles and switches ($77.5M URCS), fewer drays between ramps ($26.4M), terminal fees ($6.7M)"),
        ("Procurement", 100, "UP's historical purchasing savings rate applied to NS's R-1 Schedule 410 spend, discounted 15%"),
        ("Rolling stock & engineering", 88, "Mechanical non-labor ($32.4M) and engineering non-labor ($55.7M)"),
        ("Operating practices & technology", 77, "Fuel ($46.5M); crew transport, lodging and gate technology ($30.5M)"),
    ],
    "cost_phase": [287, 607, 965],            # opex savings Year 1-3, normal year = Year 3
    "netrev_phase": [713, 1249, 1784],        # net revenue (EBITDA) from new traffic
    "grossrev_phase": [1636, 2862, 4089],     # gross revenue from new traffic
    "handling_cost_normal": 2305,             # URCS cost of handling the new traffic
    "capex_savings_phase": [22, 48, 133],     # capital expenditure benefits
    "onetime_opex": [202, 120, 92],
    "onetime_capex": [704, 786, 516],
    "growth_capex": 960,                      # capacity capex inside one-time capex (Janke para. 12)
    "net_diversions_k": 1552, "gross_diversions_k": 1980,
    "diversions_mix_k": {"Intermodal": 1298, "Merchandise": 231, "Automotive": 26, "Bulk": -4},
    "truck_share_of_new_revenue": 0.84,
    "competitive_response": {"diversion_revenue_base": 4040, "diversion_revenue_bnsf_csx": 2530},
    "concessions": 750,                       # $2.75B gross vs $2.0B "management net synergies" (proxy p.109)
    "positions_nonagreement_cut": {"NS": 858, "UP": 280, "NS_base": 4174, "UP_base": 4912},
    "positions_agreement_cut": 1156,
    "announced": {"total": 2750, "cost": 1000, "revenue": 1750},
}
DEAL = {
    "price_per_share": 320.00, "cash_per_share": 88.82, "exchange_ratio": 1.0,
    "ns_unaffected": 260.32,            # NS close on Jul 16, 2025, the unaffected date (proxy, Morgan Stanley section)
    "ns_diluted_shares_m": 225.4,       # UP shares to be issued or reserved, 1:1 exchange (proxy)
    "enterprise_value_b": 85.0,         # press release
    "ms_synergy_value_per_share": [84, 102],   # Morgan Stanley DCF incl. net synergies minus excl. ($358-274, $444-342)
    "ms_synergy_wacc": [0.077, 0.085],
}
STB_ROI = {  # STB revenue adequacy ROI (decimal) and industry cost of capital
    2025: {"UP": 0.1709, "NS": 0.1029, "CSX": 0.1140, "BNSF": 0.1091, "coc": 0.0979},
    2024: {"UP": 0.1619, "NS": 0.1052, "coc": 0.1068},
}
# NS Railway's R-1 notes: fee paid to parent Norfolk Southern Corp. for management services (incl. markup), plus a
# revenue-based licensing fee for NS-owned intangibles. $ millions. (Schedule 200 note, R-1s for 2021-2023.)
NS_PARENT_FEES = {2020: (686, 55, 144), 2021: (797, 65, 165), 2022: (769, 62, 190), 2023: (819, 66, 180)}

ASSUMPTIONS = {
    "tax_rate": 0.23,            # UP Railroad 2025 R-1 effective rate (Sch. 210 line 51 / line 46) = 22.9%
    "wacc": 0.081,               # midpoint of Morgan Stanley's blended synergy WACC (7.7%-8.5%)
    "terminal_growth": 0.02,
    "inflation": 0.02,           # escalates 2023-dollar claims to nominal dollars
    "close_year": 2027,          # STB's statutory deadline is ~Aug 26, 2027 (90 days after the May 28, 2027 record close)
    "valuation_year": 2027,      # PV as of Jan 1, 2027
}

# ---------------------------------------------------------------------------------------------------------
# Cost pools: every Schedule 410 account is assigned to exactly one pool (residual = rounding / unmapped).
# ---------------------------------------------------------------------------------------------------------
FRINGE = [112, 113, 114, 205, 224, 309, 414, 430, 505, 512, 522, 611]
DEPR = [136, 137, 138, 213, 232, 317]
CAS = [115, 116, 117, 206, 225, 310, 415, 431, 513, 523, 612]


def ex(lines):
    return [l for l in lines if l not in FRINGE + DEPR + CAS]


POOLS = [  # name, lines, unit-cost driver (for the NS-vs-UP benchmark)
    ("Train & engine crews", [402, 403, 421], "trainmiles"),
    ("Locomotive fuel", [409, 425], "gtm"),
    ("Locomotive maintenance", ex([201, 202, 203, 204, 207, 208, 209, 210, 211, 212, 214, 215, 216, 217, 218, 411]), "locos"),
    ("Car hire & freight cars", ex(range(220, 238)), "carmiles"),
    ("Track & structures upkeep", ex(range(1, 151)), "miles"),
    ("Dispatch, yard & terminal", ex([401, 404, 405, 406, 407, 408, 413, 416, 417, 418, 420, 422, 423, 424, 429, 432, 433, 434, 501, 502, 503, 504]), "gtm"),
    ("Intermodal & specialized", ex(range(507, 517)), None),
    ("Other equipment & IT", ex(range(301, 323)), None),
    ("G&A and overhead", ex(list(range(518, 527)) + list(range(601, 611)) + [613, 616, 617, 618]), "revenue"),
    ("Fringe benefits", FRINGE, None),
    ("Depreciation", DEPR, None),
    ("Property & other taxes", [614, 615], None),
    ("Casualties & insurance", CAS, None),
]
DRIVER_LABEL = {"trainmiles": "per train-mile", "gtm": "per gross ton-mile", "locos": "per locomotive",
                "carmiles": "per car-mile", "miles": "per route-mile", "revenue": "per $ of revenue"}
ADMIN_LINES = [1, 2, 3, 4, 5, 201, 220, 301, 401, 420, 507, 518, 519] + list(range(601, 611))
IT_LINES = [305, 603]


# ---------------------------------------------------------------------------------------------------------
def fetch(url: str, dest: Path, offline: bool) -> Path:
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    if offline:
        raise SystemExit(f"missing cached file {dest.name} (run without --offline)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                dest.write_bytes(r.read())
            return dest
        except Exception as e:  # noqa: BLE001
            print("  retry", url, e)
            time.sleep(3)
    raise SystemExit(f"could not download {url}")


def local_r1(rr: str, yr: int, url: str, offline: bool) -> Path:
    name = url.rsplit("/", 1)[1]
    if name.endswith(".zip"):
        folder = RAW / name[:-4]
        if not folder.exists():
            import zipfile
            z = fetch(url, RAW / name, offline)
            zipfile.ZipFile(z).extractall(folder)
        return folder
    return fetch(url, RAW / name, offline)


def extract(offline: bool) -> dict:
    out: dict = {}
    for (rr, yr), url in sorted(R1_FILES.items()):
        path = local_r1(rr, yr, url, offline)
        d = r1parse.parse(str(path), SCHEDULES)
        if (rr, yr) in REVISIONS:
            rv = r1parse.parse(str(fetch(REVISIONS[(rr, yr)], RAW / REVISIONS[(rr, yr)].rsplit("/", 1)[1], offline)), SCHEDULES)
            for k, v in rv.items():
                if len(v) > 3:
                    d.setdefault(k, {}).update(v)
        keep = {}
        for sch, lines in d.items():
            cols = {"410": "bcdefh", "210": "b", "200": "b", "755": "b", "700": "i", "710": "hj"}[sch]
            keep[sch] = {str(ln): {"label": rec.get("label", "")[:90], **{c: rec.get(c) for c in cols if isinstance(rec.get(c), (int, float))}}
                         for ln, rec in lines.items()}
        opex210 = keep["210"]["14"]["b"]; opex410 = keep["410"]["620"]["h"]
        assert abs(opex210 - opex410) < 5, (rr, yr, opex210, opex410)   # Schedule 410 must tie to Schedule 210
        out.setdefault(rr, {})[str(yr)] = keep
        print(f"  {rr} {yr}: revenue ${keep['210']['13']['b']/1e6:.2f}B, opex ties to Sch 410")
    out["_wage"] = {f"{rr}-{yr}": parse_wage(fetch(url, RAW / url.rsplit('/', 1)[1], offline)) for (rr, yr), url in WAGE_FILES.items()}
    return out


def parse_wage(path: Path) -> dict:
    """Wage Forms A & B: average employees and total compensation ($000) by reporting group.
    Layouts differ by railroad (UP puts compensation on the same row, NS in a second block; UP reports dollars
    under a 'thousands' caption), so columns are found from the 'Total comp...' header and units from magnitude."""
    import re
    import pandas as pd
    res: dict = {}
    for sheet in pd.read_excel(path, sheet_name=None, header=None, engine="calamine").values():
        rows = sheet.values.tolist()
        jc = None
        for r in rows:
            for j, x in enumerate(r):
                if isinstance(x, str) and re.search(r"total\s*comp", x, re.I):
                    jc = j
        for r in rows:
            gc = None
            for j in range(min(3, len(r))):
                try:
                    g = int(float(r[j]))
                except (TypeError, ValueError):
                    continue
                if g in (100, 200, 300, 400, 500, 550, 600, 700):
                    gc = j; break
            if gc is None:
                continue
            nums = [x for x in r[gc + 2:] if isinstance(x, (int, float)) and x == x]
            rec = res.setdefault(str(g), {})
            if "employees" not in rec and nums:
                rec["employees"] = float(nums[0])
                if jc is not None and jc < len(r) and isinstance(r[jc], (int, float)) and r[jc] == r[jc] and jc > gc + 8:
                    rec["comp_k"] = float(r[jc])
            elif "comp_k" not in rec and jc is not None and isinstance(r[jc], (int, float)) and r[jc] == r[jc]:
                rec["comp_k"] = float(r[jc])
    for rec in res.values():
        if rec.get("comp_k") and rec.get("employees") and rec["comp_k"] / rec["employees"] > 1000:
            rec["comp_k"] /= 1000.0          # reported in dollars
    return res


# ---------------------------------------------------------------------------------------------------------
def v(s, sch, ln, col):
    x = s.get(sch, {}).get(str(ln), {}).get(col)
    return float(x) if isinstance(x, (int, float)) else 0.0


def pool_sum(s, lines, col="h"):
    return sum(v(s, "410", ln, col) for ln in lines)


def metrics(s) -> dict:
    rev = v(s, "210", 13, "b"); opex = v(s, "210", 14, "b")
    m = dict(
        revenue=rev, opex=opex, OR=opex / rev, net_income=v(s, "210", 61, "b"), nroi=v(s, "210", 71, "b"),
        pretax=v(s, "210", 46, "b"), taxes=v(s, "210", 51, "b"),
        miles=v(s, "755", 1, "b"), trainmiles=v(s, "755", 5, "b"),
        carmiles=sum(v(s, "755", l, "b") for l in (30, 46, 64, 82)),
        gtm=v(s, "755", 104, "b"), rtm=v(s, "755", 110, "b"), tons=v(s, "755", 105, "b"),
        locos=v(s, "710", 5, "j") or v(s, "710", 5, "h"),
        net_road_equip=v(s, "200", 27, "b"),
        salaries=v(s, "410", 620, "b"), materials=v(s, "410", 620, "c"), purchased=v(s, "410", 620, "d"), general=v(s, "410", 620, "e"),
        admin_salaries=pool_sum(s, ADMIN_LINES, "b"), it_cost=pool_sum(s, IT_LINES),
        g618=v(s, "410", 618, "h"),
        crew_wages=pool_sum(s, [402, 403, 421], "b"),
        ws_nonlabor=v(s, "410", 151, "c") + v(s, "410", 151, "d"),
        equip_nonlabor=v(s, "410", 324, "c") + v(s, "410", 324, "d"),
        transport_ops=v(s, "410", 419, "h") + v(s, "410", 435, "h") + v(s, "410", 506, "h") - pool_sum(s, [409, 425]),
    )
    m["pools"] = {name: pool_sum(s, lines) for name, lines, _ in POOLS}
    m["pools"]["Other / rounding"] = opex - sum(m["pools"].values())
    for k in ("gtm", "rtm", "trainmiles", "carmiles", "tons"):
        m[k] *= 1000 if k in ("gtm", "rtm", "tons") else 1   # ton-miles and tons are reported in thousands
    m["carmiles"] *= 1000                                     # car-miles are reported in thousands
    return m


def build(raw: dict) -> dict:
    H = {rr: {yr: metrics(s) for yr, s in sorted(raw[rr].items())} for rr in raw if not rr.startswith("_")}
    A = ASSUMPTIONS; C = CLAIMS
    up, ns = H["UP"]["2025"], H["NS"]["2025"]
    M = lambda x: x / 1000.0   # $000 -> $M

    # --- 1. history -------------------------------------------------------------------------------------
    history = {}
    for rr in H:
        history[rr] = {}
        for yr, m in H[rr].items():
            history[rr][yr] = {
                "revenue": M(m["revenue"]), "opex": M(m["opex"]), "OR": m["OR"],
                "rtm_b": m["rtm"] / 1e9, "gtm_b": m["gtm"] / 1e9,
                "opex_per_kgtm": m["opex"] / m["gtm"] * 1e6 if m["gtm"] else None,      # $ per 1,000 GTM
                "rev_per_krtm": m["revenue"] / m["rtm"] * 1e6 if m["rtm"] else None,
                "train_length_gt": m["gtm"] / m["trainmiles"] if m["trainmiles"] else None,   # gross tons per train
                "gtm_per_loco_m": m["gtm"] / m["locos"] / 1e6 if m["locos"] else None,
                "locos": m["locos"], "miles": m["miles"], "nroi": M(m["nroi"]),
                "ga": M(m["pools"]["G&A and overhead"]), "g618": M(m["g618"]),
                "casualties": M(m["pools"]["Casualties & insurance"]),
                "pools": {k: M(x) for k, x in m["pools"].items()},
            }
    for yr, (fee, markup, lic) in NS_PARENT_FEES.items():
        history["NS"][str(yr)]["parent_fees"] = {"management": fee, "markup": markup, "licensing": lic}

    # NS 2025 normalized: casualties at the 2014-2022 average (2023-25 carry East Palestine costs and recoveries)
    cas_norm = mean(history["NS"][str(y)]["casualties"] for y in range(2014, 2023))
    ns_norm_opex = M(ns["opex"]) - history["NS"]["2025"]["casualties"] + cas_norm

    # --- 2. combined baseline --------------------------------------------------------------------------
    base = {
        "revenue": M(up["revenue"] + ns["revenue"]), "opex": M(up["opex"] + ns["opex"]),
        "opex_norm": M(up["opex"]) + ns_norm_opex, "nroi": M(up["nroi"] + ns["nroi"]),
        "ns_casualty_norm": cas_norm, "ns_casualty_2025": history["NS"]["2025"]["casualties"],
    }
    base["OR"] = base["opex"] / base["revenue"]; base["OR_norm"] = base["opex_norm"] / base["revenue"]
    base["ebitda_margin"] = (base["revenue"] - base["opex"] + M(up["pools"]["Depreciation"] + ns["pools"]["Depreciation"])) / base["revenue"]

    # --- 3. unit-cost benchmark: what NS's pools would cost at UP's unit cost ----------------------------
    bench = []
    fee23 = NS_PARENT_FEES[2023]
    for name, _, drv in POOLS:
        row = {"pool": name, "UP": M(up["pools"][name]), "NS": M(ns["pools"][name]), "driver": drv,
               "driver_label": DRIVER_LABEL.get(drv)}
        if drv:
            row["NS_at_UP"] = M(up["pools"][name] / up[drv] * ns[drv])
            row["gap"] = row["NS"] - row["NS_at_UP"]
        bench.append(row)
    ga = next(r for r in bench if r["pool"] == "G&A and overhead")
    ga["NS_adj"] = ga["NS"] - fee23[1] - fee23[2]       # strip intercompany markup + licensing fee (latest disclosed: 2023)
    ga["gap_adj"] = ga["NS_adj"] - ga["NS_at_UP"]
    gaps = [r for r in bench if "gap" in r]
    bench_summary = {
        "gross_excess": sum(max(r["gap"], 0) for r in gaps if r["pool"] != "G&A and overhead") + max(ga["gap_adj"], 0),
        "ns_advantages": sum(min(r["gap"], 0) for r in gaps),
        "ga_excess_adj": ga["gap_adj"], "ga_excess_raw": ga["gap"],
        "intercompany_removed": fee23[1] + fee23[2],
        "ns_opex_per_kgtm": history["NS"]["2025"]["opex_per_kgtm"], "up_opex_per_kgtm": history["UP"]["2025"]["opex_per_kgtm"],
        "ns_train_gt": history["NS"]["2025"]["train_length_gt"], "up_train_gt": history["UP"]["2025"]["train_length_gt"],
    }
    bench_summary["net_excess"] = bench_summary["gross_excess"] + bench_summary["ns_advantages"]

    # --- 4. claim coverage: each claimed category vs the R-1 pool it must come from ------------------------
    W = raw["_wage"]
    def wage(rr, yr, g):
        w = W[f"{rr}-{yr}"].get(str(g), {})
        return w.get("employees"), w.get("comp_k")
    fringe_load = {rr: H[rr]["2025"]["pools"]["Fringe benefits"] / H[rr]["2025"]["salaries"] for rr in ("UP", "NS")}
    mgmt = {}
    for rr in ("UP", "NS"):
        e1, c1 = wage(rr, 2024, 100); e2, c2 = wage(rr, 2024, 200)
        e6, c6 = wage(rr, 2024, 600)
        mgmt[rr] = {"exec_emp": e1, "exec_avg_k": c1 / e1, "prof_emp": e2, "prof_avg_k": c2 / e2,
                    "te_emp": e6, "te_avg_k": c6 / e6, "fringe_load": fringe_load[rr],
                    "mgmt_emp": e1 + e2, "mgmt_avg_loaded_k": (c1 + c2) / (e1 + e2) * (1 + fringe_load[rr]),
                    "exec_avg_loaded_k": c1 / e1 * (1 + fringe_load[rr]),
                    "craft_emp": sum(wage(rr, 2024, g)[0] for g in (300, 400, 500, 600)),
                    "craft_avg_k": sum(wage(rr, 2024, g)[1] for g in (300, 400, 500, 600)) / sum(wage(rr, 2024, g)[0] for g in (300, 400, 500, 600))}
    cut = C["positions_nonagreement_cut"]
    per_mgmt = 260e3 / (cut["NS"] + cut["UP"])          # $000 per eliminated management position
    per_craft = 131e3 / C["positions_agreement_cut"]
    comb_mgmt_cost = sum(mgmt[rr]["mgmt_emp"] * mgmt[rr]["mgmt_avg_loaded_k"] for rr in mgmt) / 1000  # $M
    comb_craft_wages = M(up["crew_wages"] + ns["crew_wages"])
    combined_spend_ns = M(ns["materials"] + ns["purchased"])
    coverage = [
        {"cat": "Personnel (non-agreement)", "claim": 260, "pool": "Loaded pay of all UP + NS executives, officials, professional & administrative staff (Wage Form A, 2024, x R-1 fringe load)",
         "pool_value": comb_mgmt_cost},
        {"cat": "G&A / technology", "claim": 161, "claim_label": "$161M technology (of $198M)", "pool": "Combined IT spend: R-1 accounts 603 (management services & data processing) + 305 (computers & data processing equipment)",
         "pool_value": M(up["it_cost"] + ns["it_cost"])},
        {"cat": "Personnel (agreement)", "claim": 131, "pool": "Combined train, engine and yard crew wages (R-1 accounts 402, 403, 421, salaries column)",
         "pool_value": comb_craft_wages},
        {"cat": "Rail operations", "claim": 111, "pool": "Combined train, yard and common operating costs excluding fuel (R-1 lines 419 + 435 + 506)",
         "pool_value": M(up["transport_ops"] + ns["transport_ops"])},
        {"cat": "Procurement", "claim": 100, "pool": "NS materials + purchased services (R-1 Sch. 410 line 620, columns c + d), the base the applicants used",
         "pool_value": combined_spend_ns},
        {"cat": "Rolling stock & engineering", "claim": 88, "pool": "Combined non-labor maintenance of way and equipment (Sch. 410 lines 151 + 324, columns c + d)",
         "pool_value": M(up["ws_nonlabor"] + up["equip_nonlabor"] + ns["ws_nonlabor"] + ns["equip_nonlabor"])},
        {"cat": "Operating practices & technology", "claim": 46.5, "claim_label": "$46.5M fuel (of $77M)", "pool": "Combined locomotive fuel (R-1 accounts 409 + 425)",
         "pool_value": M(up["pools"]["Locomotive fuel"] + ns["pools"]["Locomotive fuel"])},
    ]
    for c in coverage:
        c["pct"] = c["claim"] / c["pool_value"]
    labor = {"per_mgmt_position_k": per_mgmt, "per_craft_position_k": per_craft, "wage": mgmt,
             "mgmt_cut_share": {"NS": cut["NS"] / cut["NS_base"], "UP": cut["UP"] / cut["UP_base"]},
             "ns_mgmt_wageform": mgmt["NS"]["mgmt_emp"], "ns_mgmt_application": cut["NS_base"]}

    # --- 5. revenue test ---------------------------------------------------------------------------------
    comb = {yr: {"revenue": history["UP"][yr]["revenue"] + history["NS"][yr]["revenue"],
                 "rtm_b": history["UP"][yr]["rtm_b"] + history["NS"][yr]["rtm_b"]} for yr in history["UP"]}
    years = sorted(comb)
    cagr = lambda a, b, n: (b / a) ** (1 / n) - 1
    rev_test = {
        "combined": comb,
        "rev_cagr_2014_2025": cagr(comb["2014"]["revenue"], comb["2025"]["revenue"], 11),
        "rtm_cagr_2014_2025": cagr(comb["2014"]["rtm_b"], comb["2025"]["rtm_b"], 11),
        "rtm_change_2014_2025": comb["2025"]["rtm_b"] / comb["2014"]["rtm_b"] - 1,
        "new_rev_share_of_base": C["grossrev_phase"][2] / base["revenue"],
        "new_traffic_margin": C["netrev_phase"][2] / C["grossrev_phase"][2],
        "base_ebitda_margin": base["ebitda_margin"],
        "rev_per_net_unit": C["grossrev_phase"][2] / C["net_diversions_k"] * 1000,
        "cost_per_net_unit": C["handling_cost_normal"] / C["net_diversions_k"] * 1000,
        "competitive_cut": 1 - C["competitive_response"]["diversion_revenue_bnsf_csx"] / C["competitive_response"]["diversion_revenue_base"],
        "implied_annual_growth": (1 + C["grossrev_phase"][2] / base["revenue"]) ** (1 / 3) - 1,
    }

    # --- 6. scenarios: pro forma OR / ROI (normal year, 2023$) and synergy DCF -------------------------------
    rr_cut = rev_test["competitive_cut"]
    scen_defs = [
        ("Applicants' case", "Full STB-application synergies, no concessions", 1.0, 1.0, 0, 0),
        ("UP board case", "Full synergies less the $750M of concessions the board assumed (proxy: $2.0B net)", 1.0, 1.0, C["concessions"], 0),
        ("Competitive response", "Applicants' own BNSF-CSX sensitivity: diversion revenue -37%; concessions", 1.0, 1 - rr_cut, C["concessions"], 0),
        ("Stress", "75% of cost savings, 40% of new revenue, concessions, one-year delay", 0.75, 0.40, C["concessions"], 1),
        ("Cost only", "Cost savings only, no new traffic, concessions", 1.0, 0.0, C["concessions"], 0),
    ]
    ni = {rr: M(H[rr]["2025"]["nroi"]) / STB_ROI[2025][rr] for rr in ("UP", "NS")}   # implied STB net investment base
    tax = A["tax_rate"]
    premium = (DEAL["price_per_share"] - DEAL["ns_unaffected"]) * DEAL["ns_diluted_shares_m"]   # $M
    scenarios = []
    for name, desc, fc, fr, conc, delay in scen_defs:
        cost = C["cost_phase"][2] * fc
        grev = C["grossrev_phase"][2] * fr
        hcost = C["handling_cost_normal"] * fr
        rev_pf = base["revenue"] + grev
        opex_pf = base["opex_norm"] - cost + hcost + conc
        dE = cost + (grev - hcost) - conc                               # change in operating income
        nroi_pf = base["nroi"] + dE * (1 - tax)
        inv_pf = ni["UP"] + ni["NS"] + sum(C["onetime_capex"]) * (1 if fr > 0 else 1 - C["growth_capex"] / sum(C["onetime_capex"]))
        dcf = synergy_dcf(fc, fr, conc, delay)
        scenarios.append({"name": name, "desc": desc, "f_cost": fc, "f_rev": fr, "concessions": conc, "delay": delay,
                          "ebitda_synergy": dE, "revenue": rev_pf, "opex": opex_pf, "OR": opex_pf / rev_pf,
                          "roi": nroi_pf / inv_pf, "pv": dcf["pv"], "pv_cost_part": dcf["pv_cost"], "flows": dcf["flows"],
                          "covers_premium": dcf["pv"] / premium})
    # break-even: uniform realization of cost + revenue synergies (concessions and one-time costs fixed)
    be = breakeven(premium, C["concessions"])
    be_noconc = breakeven(premium, 0)
    value = {"premium": premium, "per_share_premium": DEAL["price_per_share"] - DEAL["ns_unaffected"],
             "premium_pct": DEAL["price_per_share"] / DEAL["ns_unaffected"] - 1,
             "breakeven_realization": be, "breakeven_no_concessions": be_noconc,
             "ms_synergy_value_b": [x * DEAL["ns_diluted_shares_m"] / 1000 for x in DEAL["ms_synergy_value_per_share"]],
             "delay_cost_per_year": synergy_dcf(1, 1, C["concessions"], 0)["pv"] - synergy_dcf(1, 1, C["concessions"], 1)["pv"]}
    roi_base = (base["nroi"]) / (ni["UP"] + ni["NS"])
    returns = {"implied_net_investment": ni, "combined_roi_2025": roi_base, "coc_2025": STB_ROI[2025]["coc"],
               "stb_roi": STB_ROI}

    return {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "history": history, "base": base, "bench": bench, "bench_summary": bench_summary,
        "claims": C, "deal": DEAL, "assumptions": A, "coverage": coverage, "labor": labor,
        "revenue_test": rev_test, "scenarios": scenarios, "value": value, "returns": returns,
        "sources": {k: {"name": n, "url": u} for k, (n, u) in SOURCES.items()},
    }


def synergy_dcf(fc, fr, conc, delay):
    """After-tax synergy free cash flow, nominal, PV at Jan 1 of valuation year (mid-year convention)."""
    A = ASSUMPTIONS; C = CLAIMS
    tax, w, g, inf = A["tax_rate"], A["wacc"], A["terminal_growth"], A["inflation"]
    first = A["close_year"] + 1 + delay
    flows = []; pv = 0.0; pv_cost = 0.0
    for i in range(5):                     # Year 1..5 explicit, Year 3+ at the normal-year run rate
        yr = first + i
        k = min(i, 2)
        esc = (1 + inf) ** (yr - 2023)
        cost = C["cost_phase"][k] * fc * esc
        netrev = C["netrev_phase"][k] * fr * esc
        capsave = C["capex_savings_phase"][k] * fc * esc
        cc = conc * esc
        ot_opex = C["onetime_opex"][i] * esc if i < 3 else 0.0
        ot_capex = (C["onetime_capex"][i] * esc if i < 3 else 0.0) * (1 if fr > 0 else 1 - C["growth_capex"] / sum(C["onetime_capex"]))
        fcf = (cost + netrev - cc - ot_opex) * (1 - tax) + capsave - ot_capex
        t = yr - A["valuation_year"] + 0.5
        df = (1 + w) ** -t
        pv += fcf * df
        pv_cost += ((cost - ot_opex) * (1 - tax) + capsave) * df
        flows.append({"year": yr, "cost": cost, "netrev": netrev, "concessions": cc, "onetime": ot_opex + ot_capex, "fcf": fcf, "df": df})
    last = flows[-1]
    tv = last["fcf"] * (1 + g) / (w - g)    # Year-5 FCF has no one-time items
    pv += tv * last["df"]
    tv_cost = ((C["cost_phase"][2] * fc * (1 - tax) + C["capex_savings_phase"][2] * fc) * (1 + inf) ** (last["year"] - 2023)) * (1 + g) / (w - g)
    pv_cost += tv_cost * last["df"]
    return {"pv": pv, "pv_cost": pv_cost, "tv": tv, "flows": flows}


def breakeven(premium, conc):
    lo, hi = 0.0, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if synergy_dcf(mid, mid, conc, 0)["pv"] < premium:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-excel", action="store_true")
    a = ap.parse_args()
    print("Parsing STB filings ...")
    raw = extract(a.offline)
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    PROCESSED.write_text(json.dumps(raw, separators=(",", ":")))
    res = build(raw)
    SITE_JS.parent.mkdir(parents=True, exist_ok=True)
    SITE_JS.write_text("window.UPNS = " + json.dumps(res, separators=(",", ":"), default=float) + ";\n", encoding="utf-8")
    print(f"wrote {SITE_JS.relative_to(ROOT)} ({SITE_JS.stat().st_size/1024:.0f} KB)")
    if not a.no_excel:
        from upns_workbook import write_workbook
        write_workbook(raw, res, XLSX)
        print(f"wrote {XLSX.relative_to(ROOT)}")
    summary(res)


def summary(r):
    b = r["base"]; bs = r["bench_summary"]
    print(f"\nCombined 2025 (R-1): revenue ${b['revenue']/1e3:.1f}B, OR {b['OR']:.1%} (normalized {b['OR_norm']:.1%})")
    print(f"NS excess cost vs UP unit costs: gross ${bs['gross_excess']:.0f}M, NS advantages ${bs['ns_advantages']:.0f}M, net ${bs['net_excess']:.0f}M")
    for c in r["coverage"]:
        print(f"  {c['cat']:34s} claim ${c['claim']:4.0f}M  pool ${c['pool_value']:7.0f}M  {c['pct']:6.1%}")
    L = r["labor"]
    print(f"  $ per mgmt position cut: ${L['per_mgmt_position_k']:.0f}K vs NS loaded mgmt avg ${L['wage']['NS']['mgmt_avg_loaded_k']:.0f}K, exec ${L['wage']['NS']['exec_avg_loaded_k']:.0f}K")
    print(f"  $ per craft position cut: ${L['per_craft_position_k']:.0f}K vs NS craft avg wage ${L['wage']['NS']['craft_avg_k']:.0f}K")
    t = r["revenue_test"]
    print(f"Revenue: combined RTM {t['rtm_change_2014_2025']:.1%} since 2014; new revenue = {t['new_rev_share_of_base']:.1%} of base; new-traffic margin {t['new_traffic_margin']:.1%} vs base EBITDA margin {t['base_ebitda_margin']:.1%}")
    v = r["value"]
    print(f"Premium ${v['premium']/1e3:.2f}B; break-even realization {v['breakeven_realization']:.0%} (no concessions {v['breakeven_no_concessions']:.0%}); 1-yr delay costs ${v['delay_cost_per_year']/1e3:.2f}B")
    for s in r["scenarios"]:
        print(f"  {s['name']:22s} OR {s['OR']:.1%}  ROI {s['roi']:.1%}  PV ${s['pv']/1e3:6.1f}B  covers premium {s['covers_premium']:.2f}x (cost part ${s['pv_cost_part']/1e3:.1f}B)")


if __name__ == "__main__":
    main()
