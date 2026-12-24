"""Excel model for the UP-NS synergy stress test (live formulas; inputs in blue, cross-sheet links in green)."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

F = "Arial"
BLUE = Font(name=F, color="0000FF", size=10)
BLACK = Font(name=F, color="000000", size=10)
GREEN = Font(name=F, color="008000", size=10)
BOLD = Font(name=F, bold=True, size=10)
TITLE = Font(name=F, bold=True, size=14)
SUB = Font(name=F, italic=True, color="666666", size=9)
HEAD = Font(name=F, bold=True, color="FFFFFF", size=10)
HFILL = PatternFill("solid", fgColor="1F3864")
KEY = PatternFill("solid", fgColor="FFFF00")
THIN = Border(bottom=Side(style="thin", color="999999"))
USD = '#,##0;(#,##0);"-"'
USD1 = '#,##0.0;(#,##0.0);"-"'
PCT = '0.0%;(0.0%);"-"'
MULT = '0.00"x"'
DOL2 = '$#,##0.00'


def _font_for(value):
    if isinstance(value, str) and value.startswith("="):
        return GREEN if "!" in value else BLACK
    return BLUE


def put(ws, ref, value, fmt=None, font=None, fill=None, bold=False):
    c = ws[ref]
    c.value = value
    c.font = font or (Font(name=F, bold=True, color=_font_for(value).color) if bold else _font_for(value))
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def header(ws, row, labels, col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=lab)
        c.font = HEAD; c.fill = HFILL; c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def label(ws, ref, text, font=BLACK):
    ws[ref].value = text; ws[ref].font = font


def widths(ws, w):
    for i, x in enumerate(w, start=1):
        ws.column_dimensions[CL(i)].width = x


def write_workbook(raw: dict, res: dict, path: Path):
    wb = Workbook()
    C = res["claims"]; A = res["assumptions"]; D = res["deal"]; H = res["history"]

    # ------------------------------------------------------------------ Assumptions
    wa = wb.active; wa.title = "Assumptions"
    widths(wa, [44, 14, 90])
    label(wa, "A1", "UP + NS merger synergy stress test: assumptions", TITLE)
    label(wa, "A2", "Blue = hard-coded input (edit these); black = formula; green = link to another sheet. Yellow = key assumption.", SUB)
    rows = [
        (4, "Tax rate", A["tax_rate"], PCT, "UP Railroad 2025 R-1: Sch. 210 line 51 / line 46 = 22.9%"),
        (5, "Discount rate (synergy WACC)", A["wacc"], PCT, "Midpoint of Morgan Stanley's blended synergy WACC, 7.7%-8.5% (joint proxy, p.117)"),
        (6, "Terminal growth", A["terminal_growth"], PCT, "Analyst assumption"),
        (7, "Inflation applied to 2023-dollar claims", A["inflation"], PCT, "Analyst assumption; the STB Summary of Benefits is in 2023 dollars"),
        (8, "Closing year (synergy Year 1 = next year)", A["close_year"], "0", "STB record closes May 28, 2027; statutory decision ~Aug 26, 2027 (Decision No. 30)"),
        (9, "Valuation date (Jan 1 of)", A["valuation_year"], "0", "PV date"),
        (11, "Merger consideration per NS share ($)", D["price_per_share"], DOL2, "1 UP share + $88.82 cash, at UP's Jul 16, 2025 unaffected close (press release)"),
        (12, "NS unaffected share price ($)", D["ns_unaffected"], DOL2, "NS close Jul 16, 2025 (joint proxy, Morgan Stanley analysis)"),
        (13, "NS diluted shares (millions)", D["ns_diluted_shares_m"], USD1, "~225.4M UP shares to be issued or reserved at a 1:1 exchange ratio (joint proxy)"),
        (14, "Assumed concessions ($M EBITDA / yr)", C["concessions"], USD, "$2.75B gross synergies vs $2.0B 'management net synergies' (joint proxy p.109)"),
        (16, "NS intercompany markup, 2023 ($M)", 66, USD, "NS Railway R-1 2023, Sch. 200 note 'Related Parties' (fee from parent incl. markup)"),
        (17, "NS revenue-based licensing fee, 2023 ($M)", 180, USD, "Same note; intercompany charge for NS-owned intangibles"),
        (19, "STB ROI 2025: UP", res["returns"]["stb_roi"][2025]["UP"], "0.00%", "STB Revenue Adequacy 2025 Determination (EP 552 Sub-No. 30)"),
        (20, "STB ROI 2025: NS", res["returns"]["stb_roi"][2025]["NS"], "0.00%", "Same"),
        (21, "STB railroad cost of capital 2025", res["returns"]["stb_roi"][2025]["coc"], "0.00%", "Railroad Cost of Capital 2025"),
    ]
    for r, lab, val, fmt, note in rows:
        label(wa, f"A{r}", lab); put(wa, f"B{r}", val, fmt); label(wa, f"C{r}", note, SUB)
    for r in (4, 5, 14):
        wa[f"B{r}"].fill = KEY
    put(wa, "A23", "Scenarios", bold=True)
    header(wa, 24, ["Scenario", "Cost savings realized", "New-traffic revenue realized", "Concessions ($M)", "Delay (years)"], 1)
    wa.column_dimensions["D"].width = 16; wa.column_dimensions["E"].width = 12
    for i, s in enumerate(res["scenarios"]):
        r = 25 + i
        label(wa, f"A{r}", s["name"])
        put(wa, f"B{r}", s["f_cost"], PCT)
        if s["name"] == "Competitive response":
            put(wa, f"C{r}", "=Claims!B25/Claims!B24", PCT)
        else:
            put(wa, f"C{r}", s["f_rev"], PCT)
        put(wa, f"D{r}", "=$B$14" if s["concessions"] else 0, USD)
        put(wa, f"E{r}", s["delay"], "0")
        label(wa, f"F{r}", s["desc"], SUB)
    SC0 = 25

    # ------------------------------------------------------------------ Claims
    wc = wb.create_sheet("Claims")
    widths(wc, [40, 12, 12, 12, 100])
    label(wc, "A1", "The applicants' synergy claims (2023 $ millions)", TITLE)
    label(wc, "A2", "Revised STB application FD 36873 (Apr 30, 2026), App. B Summary of Benefits p.1-120, and the verified statements cited.", SUB)
    header(wc, 4, ["Cost-savings category (normal year)", "$M", "", "", "What it is"])
    for i, (name, amt, what) in enumerate(C["cost_categories"]):
        r = 5 + i
        label(wc, f"A{r}", name); put(wc, f"B{r}", amt, USD); label(wc, f"E{r}", what, SUB)
    label(wc, "A12", "Total operating cost savings", BOLD); put(wc, "B12", "=SUM(B5:B11)", USD, bold=True)
    header(wc, 14, ["Phase-in", "Year 1", "Year 2", "Year 3 / normal", "Note"])
    phase = [
        (15, "Operating cost savings", C["cost_phase"], "Sum of categories in Year 3"),
        (16, "Net revenue from new traffic (EBITDA)", C["netrev_phase"], "Gross revenue less URCS cost of handling"),
        (17, "Gross revenue from new traffic", C["grossrev_phase"], "Hunt VS; 84% from truck-to-rail"),
        (19, "Capital expenditure savings", C["capex_savings_phase"], "Infrastructure $90M + equipment $3M + technology $40M in the normal year"),
        (20, "One-time operating costs", C["onetime_opex"], "Costs to achieve"),
        (21, "One-time capital spending", C["onetime_capex"], "Includes ~$960M of capacity for the new traffic and ~$798M of IT integration"),
    ]
    for r, lab, vals, note in phase:
        label(wc, f"A{r}", lab)
        for j, x in enumerate(vals):
            put(wc, f"{CL(2+j)}{r}", x, USD)
        label(wc, f"E{r}", note, SUB)
    label(wc, "A18", "Cost of handling new traffic")
    for j in range(3):
        col = CL(2 + j); put(wc, f"{col}18", f"={col}17-{col}16", USD)
    label(wc, "E18", "Normal year $2,305M per Boyles/Mathur VS", SUB)
    label(wc, "A23", "Growth (capacity) capex inside one-time capex"); put(wc, "B23", C["growth_capex"], USD); label(wc, "E23", "Janke VS para. 12", SUB)
    label(wc, "A24", "Diversion revenue, base case ($M)"); put(wc, "B24", C["competitive_response"]["diversion_revenue_base"], USD)
    label(wc, "A25", "Diversion revenue if BNSF and CSX merge ($M)"); put(wc, "B25", C["competitive_response"]["diversion_revenue_bnsf_csx"], USD)
    label(wc, "E24", "Applicants' own sensitivity, Jul 27, 2026 supplement (Hunt Supp. VS)", SUB)
    label(wc, "A26", "Net new carloads/units per year (thousands)"); put(wc, "B26", C["net_diversions_k"], USD)
    label(wc, "A27", "Management positions cut: NS"); put(wc, "B27", C["positions_nonagreement_cut"]["NS"], USD)
    label(wc, "A28", "Management positions cut: UP"); put(wc, "B28", C["positions_nonagreement_cut"]["UP"], USD)
    label(wc, "A29", "Craft positions removed by the operating plan"); put(wc, "B29", C["positions_agreement_cut"], USD)
    label(wc, "E27", "Perkes VS pp.1-529 to 1-532 (NS base 4,174; UP base 4,912); Parkerson VS p.1-540", SUB)

    # ------------------------------------------------------------------ R-1 data
    wr = wb.create_sheet("R1 Data")
    pools = list(next(iter(H["UP"].values()))["pools"].keys())
    extra = ["admin_salaries", "it_cost", "crew_wages", "transport_ops", "ws_nonlabor", "equip_nonlabor", "materials", "purchased", "salaries"]
    cols = ["Railroad", "Year", "Revenue $M", "Opex $M", "Operating ratio", "NROI $M", "Revenue ton-miles (bn)", "Gross ton-miles (bn)",
            "Train-miles (m)", "Car-miles (m)", "Locomotives", "Route miles"] + [f"{p} $M" for p in pools] + \
           ["Mgmt & admin salaries $M", "IT cost $M", "Crew wages $M", "Train/yard ops ex-fuel $M", "MofW non-labor $M",
            "Equipment non-labor $M", "Materials $M", "Purchased services $M", "Salaries & wages $M"]
    label(wr, "A1", "STB Form R-1 extract (Schedules 210, 410, 700/710, 755)", TITLE)
    label(wr, "A2", "Source: STB Annual Report Financial Data. Dollar figures converted from $000. Pools regroup every Schedule 410 account (see pipeline/upns_merger.py).", SUB)
    header(wr, 4, cols)
    wr.row_dimensions[4].height = 45
    widths(wr, [9, 7] + [12] * (len(cols) - 2))
    rowmap = {}
    r = 5
    from upns_merger import metrics  # same metric definitions as the site
    for rr in ("UP", "NS", "BNSF", "CSX"):
        for yr in sorted(raw[rr]):
            m = metrics(raw[rr][yr])
            vals = [rr, int(yr), m["revenue"] / 1e3, m["opex"] / 1e3, None, m["nroi"] / 1e3, m["rtm"] / 1e9, m["gtm"] / 1e9,
                    m["trainmiles"] / 1e6, m["carmiles"] / 1e6, m["locos"], m["miles"]] + [m["pools"][p] / 1e3 for p in pools] + \
                   [m[k] / 1e3 for k in extra]
            for j, x in enumerate(vals):
                ref = f"{CL(1+j)}{r}"
                if j == 4:
                    put(wr, ref, f"=D{r}/C{r}", PCT)
                else:
                    put(wr, ref, x, USD1 if j in (6, 7, 8, 9) else (None if j < 2 else USD))
            rowmap[(rr, yr)] = r
            r += 1
    col_of = {name: CL(1 + i) for i, name in enumerate(cols)}
    def rd(rr, yr, name):
        return f"'R1 Data'!{col_of[name]}{rowmap[(rr, yr)]}"

    # ------------------------------------------------------------------ Cost pools benchmark
    wp = wb.create_sheet("Cost Benchmark")
    widths(wp, [30, 12, 12, 20, 16, 16, 14, 12, 14])
    label(wp, "A1", "What NS would spend at UP's unit costs (2025 R-1)", TITLE)
    label(wp, "A2", "Each pool is divided by the operating quantity that drives it, and NS's quantity is multiplied by UP's rate.", SUB)
    header(wp, 4, ["Cost pool", "UP $M", "NS $M", "Driver", "UP driver", "NS driver", "NS at UP rate $M", "NS excess $M", "Excess (adj.) $M"])
    drv_col = {"trainmiles": "Train-miles (m)", "gtm": "Gross ton-miles (bn)", "locos": "Locomotives", "carmiles": "Car-miles (m)",
               "miles": "Route miles", "revenue": "Revenue $M"}
    r = 5; first = r
    for b in res["bench"]:
        label(wp, f"A{r}", b["pool"])
        put(wp, f"B{r}", "=" + rd("UP", "2025", f"{b['pool']} $M"), USD)
        put(wp, f"C{r}", "=" + rd("NS", "2025", f"{b['pool']} $M"), USD)
        if b["driver"]:
            label(wp, f"D{r}", b["driver_label"])
            put(wp, f"E{r}", "=" + rd("UP", "2025", drv_col[b["driver"]]), USD1)
            put(wp, f"F{r}", "=" + rd("NS", "2025", drv_col[b["driver"]]), USD1)
            put(wp, f"G{r}", f"=B{r}/E{r}*F{r}", USD)
            put(wp, f"H{r}", f"=C{r}-G{r}", USD)
            if b["pool"] == "G&A and overhead":
                put(wp, f"I{r}", f"=H{r}-Assumptions!B16-Assumptions!B17", USD)
            else:
                put(wp, f"I{r}", f"=H{r}", USD)
        r += 1
    last = r - 1
    label(wp, f"A{r+1}", "NS excess cost (pools above UP's rate)", BOLD); put(wp, f"I{r+1}", f'=SUMIF(I{first}:I{last},">0")', USD, bold=True)
    label(wp, f"A{r+2}", "NS advantages (pools below UP's rate)"); put(wp, f"I{r+2}", f'=SUMIF(I{first}:I{last},"<0")', USD)
    label(wp, f"A{r+3}", "Net excess vs the $965M claimed cost savings", BOLD); put(wp, f"I{r+3}", f"=I{r+1}+I{r+2}", USD, bold=True)
    put(wp, f"I{r+4}", f"=I{r+3}/Claims!B12", MULT)
    label(wp, f"A{r+4}", "Net excess as a multiple of claimed cost savings")
    label(wp, f"A{r+6}", "G&A adjusted: strips NS's intercompany markup and licensing fee paid to its parent (Assumptions B16:B17). "
          "Pools with no clean driver (fringe, depreciation, taxes, casualties, IT, intermodal) are shown but not benchmarked.", SUB)
    BENCH_NET = f"'Cost Benchmark'!I{r+3}"

    # ------------------------------------------------------------------ Labor test
    wl = wb.create_sheet("Labor Test")
    widths(wl, [46, 14, 14, 70])
    label(wl, "A1", "Do the personnel savings match what the railroads actually pay?", TITLE)
    label(wl, "A2", "STB Wage Forms A & B, calendar 2024 (average employees; total compensation, $000). Fringe load from 2025 R-1.", SUB)
    header(wl, 4, ["", "UP", "NS", "Note"])
    W = res["labor"]["wage"]
    lab_rows = [
        (5, "Executives, officials & staff assistants (employees)", "exec_emp", USD),
        (6, "Average pay, executives ($000)", "exec_avg_k", USD1),
        (7, "Professional & administrative (employees)", "prof_emp", USD),
        (8, "Average pay, professional & administrative ($000)", "prof_avg_k", USD1),
        (9, "Train & engine employees", "te_emp", USD),
        (10, "Average pay, train & engine ($000)", "te_avg_k", USD1),
        (12, "All craft employees (groups 300-600)", "craft_emp", USD),
        (13, "Average pay, craft ($000)", "craft_avg_k", USD1),
    ]
    for rrow, lab, key, fmt in lab_rows:
        label(wl, f"A{rrow}", lab)
        put(wl, f"B{rrow}", W["UP"][key], fmt); put(wl, f"C{rrow}", W["NS"][key], fmt)
    label(wl, "A11", "Fringe load (R-1 fringe benefits / salaries & wages)")
    put(wl, "B11", "=" + rd("UP", "2025", "Fringe benefits $M") + "/" + rd("UP", "2025", "Salaries & wages $M"), PCT)
    put(wl, "C11", "=" + rd("NS", "2025", "Fringe benefits $M") + "/" + rd("NS", "2025", "Salaries & wages $M"), PCT)
    label(wl, "A15", "Loaded average cost, management ($000)", BOLD)
    put(wl, "B15", "=(B5*B6+B7*B8)/(B5+B7)*(1+B11)", USD1, bold=True); put(wl, "C15", "=(C5*C6+C7*C8)/(C5+C7)*(1+C11)", USD1, bold=True)
    label(wl, "A16", "Loaded average cost, executives ($000)")
    put(wl, "B16", "=B6*(1+B11)", USD1); put(wl, "C16", "=C6*(1+C11)", USD1)
    label(wl, "A17", "Combined loaded management payroll ($M)")
    put(wl, "B17", "=((B5+B7)*B15+(C5+C7)*C15)/1000", USD)
    label(wl, "A19", "Claimed management savings per position cut ($000)", BOLD)
    put(wl, "B19", "=Claims!B5*1000/(Claims!B27+Claims!B28)", USD1, bold=True, fill=KEY)
    label(wl, "D19", "$260M / (858 NS + 280 UP positions)", SUB)
    label(wl, "A20", "Premium over NS loaded management average"); put(wl, "B20", "=B19/C15-1", PCT)
    label(wl, "A21", "Claimed craft savings per position ($000)", BOLD)
    put(wl, "B21", "=Claims!B7*1000/Claims!B29", USD1, bold=True)
    label(wl, "D21", "$131M / 1,156 positions; compare with unloaded NS craft pay in C13", SUB)
    label(wl, "A22", "Management positions in the application vs Wage Form A (NS)")
    put(wl, "B22", C["positions_nonagreement_cut"]["NS_base"], USD); put(wl, "C22", "=C5+C7", USD)
    label(wl, "D22", "The ~540 gap is likely staff employed by parent Norfolk Southern Corp. (paid through the management fee)", SUB)

    # ------------------------------------------------------------------ Claim coverage
    wv = wb.create_sheet("Claim Coverage")
    widths(wv, [32, 14, 16, 14, 100])
    label(wv, "A1", "Each claimed saving as a share of the cost it must come from (2025 R-1)", TITLE)
    header(wv, 3, ["Category", "Claim $M", "Cost pool $M", "Claim / pool", "Pool definition"])
    def both(name):
        return "=" + rd("UP", "2025", name) + "+" + rd("NS", "2025", name)
    pool_formulas = {
        "Personnel (non-agreement)": "='Labor Test'!B17",
        "G&A / technology": both("IT cost $M"),
        "Personnel (agreement)": both("Crew wages $M"),
        "Rail operations": both("Train/yard ops ex-fuel $M"),
        "Procurement": "=" + rd("NS", "2025", "Materials $M") + "+" + rd("NS", "2025", "Purchased services $M"),
        "Rolling stock & engineering": both("MofW non-labor $M") + "+" + rd("UP", "2025", "Equipment non-labor $M") + "+" + rd("NS", "2025", "Equipment non-labor $M"),
        "Operating practices & technology": both("Locomotive fuel $M"),
    }
    claim_cells = {"Personnel (non-agreement)": "=Claims!B5", "Personnel (agreement)": "=Claims!B7", "Rail operations": "=Claims!B8",
                   "Procurement": "=Claims!B9", "Rolling stock & engineering": "=Claims!B10"}
    for i, cv in enumerate(res["coverage"]):
        r = 4 + i
        label(wv, f"A{r}", cv["cat"] + (f" ({cv['claim_label']})" if cv.get("claim_label") else ""))
        put(wv, f"B{r}", claim_cells.get(cv["cat"], cv["claim"]), USD1)
        put(wv, f"C{r}", pool_formulas[cv["cat"]], USD)
        put(wv, f"D{r}", f"=B{r}/C{r}", PCT)
        label(wv, f"E{r}", cv["pool"], SUB)
    label(wv, "A12", "Technology ($161M) and fuel ($46.5M) are the parts of their categories that have a clean R-1 pool (Janke VS).", SUB)

    # ------------------------------------------------------------------ Pro forma
    wf = wb.create_sheet("Pro Forma")
    widths(wf, [44] + [16] * 5)
    label(wf, "A1", "Pro forma combined railroad, normal year (2025 R-1 base, claims in 2023 $)", TITLE)
    label(wf, "A3", "Combined revenue 2025 ($M)"); put(wf, "B3", "=" + rd("UP", "2025", "Revenue $M") + "+" + rd("NS", "2025", "Revenue $M"), USD)
    label(wf, "A4", "Combined opex 2025 ($M)"); put(wf, "B4", "=" + rd("UP", "2025", "Opex $M") + "+" + rd("NS", "2025", "Opex $M"), USD)
    ns_cas = [rowmap[("NS", str(y))] for y in range(2014, 2023)]
    cascol = col_of["Casualties & insurance $M"]
    label(wf, "A5", "NS casualties: 2014-22 average less 2025 actual ($M)")
    put(wf, "B5", f"=AVERAGE('R1 Data'!{cascol}{ns_cas[0]}:{cascol}{ns_cas[-1]})-" + rd("NS", "2025", "Casualties & insurance $M"), USD)
    label(wf, "C5", "2025 includes East Palestine insurance recoveries; normalized here", SUB)
    label(wf, "A6", "Normalized combined opex ($M)"); put(wf, "B6", "=B4+B5", USD)
    label(wf, "A7", "Operating ratio: reported / normalized"); put(wf, "B7", "=B4/B3", PCT); put(wf, "C7", "=B6/B3", PCT)
    label(wf, "A8", "Combined NROI 2025 ($M)"); put(wf, "B8", "=" + rd("UP", "2025", "NROI $M") + "+" + rd("NS", "2025", "NROI $M"), USD)
    label(wf, "A9", "Implied STB net investment: UP / NS ($M)")
    put(wf, "B9", "=" + rd("UP", "2025", "NROI $M") + "/Assumptions!B19", USD); put(wf, "C9", "=" + rd("NS", "2025", "NROI $M") + "/Assumptions!B20", USD)
    label(wf, "A10", "Combined ROI before synergies"); put(wf, "B10", "=B8/(B9+C9)", PCT)
    header(wf, 12, ["Normal year"] + [s["name"] for s in res["scenarios"]])
    wf.row_dimensions[12].height = 30
    lines = [
        ("Cost savings realized", lambda c, k: f"=Assumptions!B{SC0+k}", PCT),
        ("New-traffic revenue realized", lambda c, k: f"=Assumptions!C{SC0+k}", PCT),
        ("Concessions ($M)", lambda c, k: f"=Assumptions!D{SC0+k}", USD),
        ("Cost savings ($M)", lambda c, k: f"=Claims!$D$15*{c}13", USD),
        ("New-traffic revenue ($M)", lambda c, k: f"=Claims!$D$17*{c}14", USD),
        ("Cost of handling new traffic ($M)", lambda c, k: f"=Claims!$D$18*{c}14", USD),
        ("Pro forma revenue ($M)", lambda c, k: f"=$B$3+{c}17", USD),
        ("Pro forma opex ($M)", lambda c, k: f"=$B$6-{c}16+{c}18+{c}15", USD),
        ("Pro forma operating ratio", lambda c, k: f"={c}20/{c}19", PCT),
        ("Change in operating income ($M)", lambda c, k: f"={c}16+{c}17-{c}18-{c}15", USD),
        ("Pro forma NROI ($M)", lambda c, k: f"=$B$8+{c}22*(1-Assumptions!$B$4)", USD),
        ("Investment base incl. one-time capex ($M)", lambda c, k: f"=$B$9+$C$9+SUM(Claims!$B$21:$D$21)-IF({c}14>0,0,Claims!$B$23)", USD),
        ("Pro forma ROI", lambda c, k: f"={c}23/{c}24", PCT),
        ("ROI less STB cost of capital", lambda c, k: f"={c}25-Assumptions!$B$21", PCT),
    ]
    for i, (lab, fn, fmt) in enumerate(lines):
        r = 13 + i
        label(wf, f"A{r}", lab, BOLD if lab.startswith("Pro forma operating") or lab == "Pro forma ROI" else BLACK)
        for k in range(len(res["scenarios"])):
            c = CL(2 + k)
            put(wf, f"{c}{r}", fn(c, k), fmt)

    # ------------------------------------------------------------------ Synergy DCF
    wd = wb.create_sheet("Synergy DCF")
    widths(wd, [40] + [13] * 7)
    label(wd, "A1", "Synergy value vs the premium paid ($M, nominal)", TITLE)
    label(wd, "A2", "After-tax synergy free cash flow, mid-year discounting to Jan 1 of the valuation year; Gordon-growth terminal value on Year 5.", SUB)
    label(wd, "A4", "Premium paid over NS unaffected price ($M)", BOLD)
    put(wd, "B4", "=(Assumptions!B11-Assumptions!B12)*Assumptions!B13", USD, bold=True)
    blocks = []
    top = 7

    def block(r0, title, fc, fr, conc, delay, synergy_only=None):
        """synergy_only: None = full scenario; 'syn' = synergy streams at 100%, no concessions/one-time; 'fixed' = concessions + one-time only"""
        label(wd, f"A{r0}", title, BOLD)
        header(wd, r0 + 1, ["", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "Terminal"])
        names = ["Calendar year", "Phase column", "Inflation index (2023 = 1)", "Cost savings", "Net revenue from new traffic",
                 "Capex savings", "Concessions", "One-time opex", "One-time capex", "After-tax free cash flow", "Discount factor", "Present value"]
        for i, n in enumerate(names):
            label(wd, f"A{r0+2+i}", n)
        R = {n: r0 + 2 + i for i, n in enumerate(names)}
        for i in range(5):
            c = CL(2 + i)
            put(wd, f"{c}{R['Calendar year']}", f"=Assumptions!$B$8+1+{delay}+{i}", "0")
            put(wd, f"{c}{R['Phase column']}", min(i, 2) + 1, "0")
            put(wd, f"{c}{R['Inflation index (2023 = 1)']}", f"=(1+Assumptions!$B$7)^({c}{R['Calendar year']}-2023)", "0.000")
            ph = lambda row: f"INDEX(Claims!$B${row}:$D${row},{c}{R['Phase column']})"
            idx = f"{c}{R['Inflation index (2023 = 1)']}"
            if synergy_only == "fixed":
                put(wd, f"{c}{R['Cost savings']}", 0, USD); put(wd, f"{c}{R['Net revenue from new traffic']}", 0, USD); put(wd, f"{c}{R['Capex savings']}", 0, USD)
            else:
                put(wd, f"{c}{R['Cost savings']}", f"={ph(15)}*{fc}*{idx}", USD)
                put(wd, f"{c}{R['Net revenue from new traffic']}", f"={ph(16)}*{fr}*{idx}", USD)
                put(wd, f"{c}{R['Capex savings']}", f"={ph(19)}*{fc}*{idx}", USD)
            if synergy_only == "syn":
                for n in ("Concessions", "One-time opex", "One-time capex"):
                    put(wd, f"{c}{R[n]}", 0, USD)
            else:
                put(wd, f"{c}{R['Concessions']}", f"={conc}*{idx}", USD)
                if i < 3:
                    put(wd, f"{c}{R['One-time opex']}", f"=INDEX(Claims!$B$20:$D$20,{i+1})*{idx}", USD)
                    put(wd, f"{c}{R['One-time capex']}", f"=INDEX(Claims!$B$21:$D$21,{i+1})*{idx}*IF({fr}>0,1,1-Claims!$B$23/SUM(Claims!$B$21:$D$21))", USD)
                else:
                    put(wd, f"{c}{R['One-time opex']}", 0, USD); put(wd, f"{c}{R['One-time capex']}", 0, USD)
            fcf = (f"=({c}{R['Cost savings']}+{c}{R['Net revenue from new traffic']}-{c}{R['Concessions']}-{c}{R['One-time opex']})"
                   f"*(1-Assumptions!$B$4)+{c}{R['Capex savings']}-{c}{R['One-time capex']}")
            put(wd, f"{c}{R['After-tax free cash flow']}", fcf, USD)
            put(wd, f"{c}{R['Discount factor']}", f"=(1+Assumptions!$B$5)^-({c}{R['Calendar year']}-Assumptions!$B$9+0.5)", "0.0000")
            put(wd, f"{c}{R['Present value']}", f"={c}{R['After-tax free cash flow']}*{c}{R['Discount factor']}", USD)
        put(wd, f"G{R['After-tax free cash flow']}", f"=F{R['After-tax free cash flow']}*(1+Assumptions!$B$6)/(Assumptions!$B$5-Assumptions!$B$6)", USD)
        put(wd, f"G{R['Discount factor']}", f"=F{R['Discount factor']}", "0.0000")
        put(wd, f"G{R['Present value']}", f"=G{R['After-tax free cash flow']}*G{R['Discount factor']}", USD)
        tot = r0 + 2 + len(names)
        label(wd, f"A{tot}", "Total present value", BOLD); put(wd, f"B{tot}", f"=SUM(B{R['Present value']}:G{R['Present value']})", USD, bold=True)
        return tot

    for k, s in enumerate(res["scenarios"]):
        sr = SC0 + k
        tot = block(top, f"Scenario: {s['name']}", f"Assumptions!$B${sr}", f"Assumptions!$C${sr}", f"Assumptions!$D${sr}", f"Assumptions!$E${sr}")
        label(wd, f"C{tot}", "Covers premium"); put(wd, f"D{tot}", f"=B{tot}/$B$4", MULT)
        blocks.append(tot)
        top = tot + 3
    syn_tot = block(top, "Break-even helper A: synergy streams at 100%, no concessions or one-time costs", 1, 1, 0, 0, "syn"); top = syn_tot + 3
    fix_tot = block(top, "Break-even helper B: concessions and one-time costs only (UP board case)", 1, 1, "Assumptions!$B$14", 0, "fixed")
    label(wd, "A5", "Break-even synergy realization (with concessions)", BOLD)
    put(wd, "B5", f"=($B$4-B{fix_tot})/B{syn_tot}", PCT, bold=True, fill=KEY)
    label(wd, "C5", "Share of claimed cost + revenue synergies needed for PV = premium (PV is linear in realization)", SUB)

    # ------------------------------------------------------------------ Summary (first sheet)
    ws = wb.create_sheet("Summary", 0)
    widths(ws, [52, 16, 16, 16, 16, 16])
    label(ws, "A1", "Union Pacific + Norfolk Southern: testing the synergy claims with STB regulatory data", TITLE)
    label(ws, "A2", "Every number traces to an STB Form R-1, STB Wage Form, the STB merger application, or the joint proxy. Edit blue inputs on Assumptions.", SUB)
    summ = [
        ("Combined 2025 revenue ($M)", "='Pro Forma'!B3", USD),
        ("Combined 2025 operating ratio, normalized", "='Pro Forma'!C7", PCT),
        ("Claimed operating cost savings ($M, normal year)", "=Claims!B12", USD),
        ("NS excess cost vs UP unit costs ($M)", "=" + BENCH_NET, USD),
        ("Claimed savings per management position ($000)", "='Labor Test'!B19", USD1),
        ("NS loaded management cost per position ($000)", "='Labor Test'!C15", USD1),
        ("Premium paid ($M)", "='Synergy DCF'!B4", USD),
        ("Break-even synergy realization", "='Synergy DCF'!B5", PCT),
    ]
    for i, (lab, f, fmt) in enumerate(summ):
        label(ws, f"A{4+i}", lab); put(ws, f"B{4+i}", f, fmt)
    header(ws, 13, ["Scenario", "Operating ratio", "ROI", "Synergy PV ($M)", "PV / premium"])
    for k, s in enumerate(res["scenarios"]):
        r = 14 + k; c = CL(2 + k)
        label(ws, f"A{r}", s["name"])
        put(ws, f"B{r}", f"='Pro Forma'!{c}21", PCT)
        put(ws, f"C{r}", f"='Pro Forma'!{c}25", PCT)
        put(ws, f"D{r}", f"='Synergy DCF'!B{blocks[k]}", USD)
        put(ws, f"E{r}", f"='Synergy DCF'!D{blocks[k]}", MULT)

    # ------------------------------------------------------------------ Sources
    wsrc = wb.create_sheet("Sources")
    widths(wsrc, [80, 120])
    label(wsrc, "A1", "Sources", TITLE)
    for i, sv in enumerate(res["sources"].values()):
        label(wsrc, f"A{3+i}", sv["name"]); label(wsrc, f"B{3+i}", sv["url"])
    for sh in wb.worksheets:
        sh.sheet_view.showGridLines = False
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return {"blocks": blocks}
