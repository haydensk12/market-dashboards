/* Backtest page. Data: window.FI_BACKTEST (written by pipeline/backtest_fixed_income.py). */
(function () {
  "use strict";
  const { lineChart, fmtDate, fmtNum, esc, initThemeToggle } = MD;
  const B = window.FI_BACKTEST;
  const charts = [];
  initThemeToggle(() => charts.forEach((c) => c.render()));
  if (!B) { document.querySelector("main").insertAdjacentHTML("afterbegin", '<div class="card section">Backtest data not found.</div>'); return; }

  const DUR = "Duration / Rates", CRED = "Credit / Risk Appetite";
  const V = B.variants, O = V.V0, A = V.LIVE;
  const f3 = (x) => (x === null || x === undefined || Number.isNaN(x) ? "n/a" : fmtNum(x, 3));
  const f1 = (x) => (x === null || x === undefined ? "n/a" : fmtNum(x, 1));

  document.getElementById("sub").textContent =
    `${fmtDate(B.eval_start, "long")} to ${fmtDate(B.eval_end, "long")}: ${B.eval_days.toLocaleString()} trading days, ${B.episodes.length} labeled stress episodes, ${B.calm.length} calm periods. No look-ahead: every statistic uses only data available on that day.`;

  // ---------------------------------------------------------------- tiles
  const tiles = [
    ["Episodes caught", `${A.composite.hit_fear} of ${A.composite.episodes}`, `Live method: Composite fell below 45 (Fear) in ${A.composite.hit_fear === A.composite.episodes ? "every" : "these"} episode${A.composite.hit_fear === A.composite.episodes ? "" : "s"}`],
    ["False alarms", `${A.composite.false_extreme_calm}%`, "Calm-period days in Extreme Fear (live)"],
    ["Separation (AUC)", `${f3(A.composite.auc_vs_calm)}`, `Live, vs ${f3(O.composite.auc_vs_calm)} for the original method`],
    ["Pinned scores", `${A.saturation_pct}%`, `Indicator-days at 0 or 100 (live), vs ${O.saturation_pct}% original`],
  ];
  document.getElementById("tiles").innerHTML = tiles.map(([l, v, s]) =>
    `<div class="card tile"><p class="eyebrow">${esc(l)}</p><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");

  // ---------------------------------------------------------------- findings (numbers read from the data)
  const W = Object.fromEntries(B.window_sensitivity.map((r) => [r.id, r]));
  const allCaught = Object.values(V).every((v) => v.composite.hit_fear === v.composite.episodes);
  const noFalse = Object.values(V).every((v) => v.composite.false_extreme_calm === 0);
  const R2 = V.R2, NF = B.benchmark, gap = O.composite.auc_vs_calm - A.composite.auc_vs_calm;
  const yrs = B.holdout_split.slice(0, 4);
  const findings = [
    `${allCaught ? "Every method tested" : "Most methods"} pushed the Composite into Fear (below 45) during ${allCaught ? "all" : "most"} ${B.episodes.length} stress episodes${noFalse ? ", and none put a single calm-period day in Extreme Fear" : ""}.${NF ? ` The outside benchmark, the Chicago Fed NFCI, reached Fear in only ${NF.composite.hit_fear} of ${NF.composite.episodes}.` : ""}`,
    `The live method separates stress from calm about as well as the original: AUC ${f3(A.composite.auc_vs_calm)} vs ${f3(O.composite.auc_vs_calm)}${gap > 0 ? `, a gap of ${f3(gap)}` : ""}. Their leave-one-episode-out ranges overlap (${f3(A.composite.auc_loo_min)}&ndash;${f3(A.composite.auc_loo_max)} vs ${f3(O.composite.auc_loo_min)}&ndash;${f3(O.composite.auc_loo_max)}), and the live method pins far fewer scores at 0 or 100 (${A.saturation_pct}% vs ${O.saturation_pct}%).`,
    `The newest changes strengthened the weak side. Against revision 2 (AUC ${f3(R2.composite.auc_vs_calm)}), Duration / Rates rose from ${f3(R2.duration.auc_vs_calm)} to ${f3(A.duration.auc_vs_calm)} and Credit from ${f3(R2.credit.auc_vs_calm)} to ${f3(A.credit.auc_vs_calm)}. The Composite ${Math.abs(A.composite.auc_vs_calm - R2.composite.auc_vs_calm) < 0.005 ? "barely moved" : (A.composite.auc_vs_calm > R2.composite.auc_vs_calm ? "rose" : "fell")} to ${f3(A.composite.auc_vs_calm)}, and it held up ${A.composite.auc_late >= R2.composite.auc_late ? "better" : "worse"} after ${yrs}: ${f3(A.composite.auc_late)} vs ${f3(R2.composite.auc_late)}.`,
    `One at a time: swapping bid-to-cover for dealer takedown lifted the Composite to ${f3(V.A1.composite.auc_vs_calm)}, and adding foreign official holdings lifted it to ${f3(V.A2.composite.auc_vs_calm)}. Adding leveraged loans left it at ${f3(V.A3.composite.auc_vs_calm)} overall but improved the years after ${yrs} (${f3(V.A3.composite.auc_late)} vs ${f3(R2.composite.auc_late)}).`,
    `Leveraged loans are measured by BKLN's traded price, not its total return. Floating coupons (8&ndash;9% a year lately) make the total-return line climb even in calm markets, so it sat above its own average on most days and read falsely confident. With total return, the live index scores ${f3(V.P3.composite.auc_vs_calm)} (${f3(V.P3.composite.auc_late)} after ${yrs}); with price, ${f3(A.composite.auc_vs_calm)} (${f3(A.composite.auc_late)}).`,
    `Caution: on their own, dealer takedown (AUC ${f3(W.D4.auc["365"])}) and foreign holdings (${f3(W.D5.auc["365"])}) are weak signals. They help in combination with the other Duration indicators, and with only about 6 rate episodes that evidence is thin. Leveraged loans is strong on its own (${f3(W.C6.auc["365"])}).`,
    NF ? `Against the NFCI: its AUC is ${f3(NF.composite.auc_vs_calm)} (${f3(NF.composite.auc_early)} before ${yrs}, ${f3(NF.composite.auc_late)} after), and our Composite correlates ${fmtNum(A.corr_nfci, 2)} with it. The two should not match closely: the NFCI tracks broad financial conditions, while this index reacts to bond-market stress, including rate shocks the NFCI barely registers.` : "",
    `Removed so far: the 5s30s curve indicator (AUC ${f3(W.X1.auc["1000"])} at its 1000-day window, reading confident during stress) and auction bid-to-cover (${f3(W.X2.auc["365"])}). Revision 1's 125-day windows for safe-haven and funding were reverted to 365, and leveraged loans moved from total return to price.`,
    `Not adopted: a version with MOVE and term premium at 504 days scores ${f3(V.S2.composite.auc_vs_calm)}, but those windows were picked from the sensitivity table below, so that number fits the past rather than tests it.`,
  ].filter(Boolean);
  document.getElementById("findings").innerHTML = findings.map((t) => `<li>${t}</li>`).join("");

  // ---------------------------------------------------------------- charts
  const C = B.chart;
  const bands = B.episodes.map((e) => ({ start: e.start, end: e.end, label: `${e.name} (${fmtDate(e.start, "month")})` }));
  const series = (col) => [
    { key: "LIVE", name: "Live", values: C[`LIVE|${col}`], color: "var(--series-1)" },
    { key: "V0", name: "Original", values: C[`V0|${col}`], color: "var(--series-2)" },
    ...(col === "Composite" && C.NFCI ? [{ key: "NFCI", name: "NFCI", values: C.NFCI, color: "var(--text-secondary)" }] : []),
  ];
  document.getElementById("legend-main").innerHTML =
    `<span class="key"><span class="line-key" style="background:var(--series-1)"></span>Live method</span>
     <span class="key"><span class="line-key" style="background:var(--series-2)"></span>Original method</span>
     ${C.NFCI ? '<span class="key"><span class="line-key" style="background:var(--text-secondary)"></span>NFCI benchmark (0&ndash;100)</span>' : ""}
     <span class="key"><span class="key-swatch"></span>Stress episode</span>`;
  const base = { dates: C.dates, y: [0, 100], yTicks: [0, 25, 50, 75, 100], bands, refLines: [{ y: 45, label: "Fear below 45" }], fmt: (v) => f1(v) };
  charts.push(lineChart(document.getElementById("chart-main"), { ...base, series: series("Composite"), height: 320, endLabels: false,
    ariaLabel: "Composite index 2013 to 2026, live vs original method and the NFCI benchmark, with stress episodes shaded" }));
  charts.push(lineChart(document.getElementById("chart-dur"), { ...base, series: series(DUR), height: 220, endLabels: false,
    ariaLabel: "Duration / Rates dimension, live vs original" }));
  charts.push(lineChart(document.getElementById("chart-cred"), { ...base, series: series(CRED), height: 220, endLabels: false,
    ariaLabel: "Credit / Risk Appetite dimension, live vs original" }));

  // ---------------------------------------------------------------- variants table
  const order = ["V0", "V1", "V2", "V3", "V4", "V5", "R2", "A1", "A2", "A3", "P3", "LIVE", "S1", "S2"].filter((k) => V[k]);
  document.getElementById("variants").innerHTML = `<table class="data"><thead><tr>
      <th>Method</th><th class="num">AUC</th><th class="num">Leave-one-out range</th><th class="num">Episodes &lt;45</th><th class="num">Episodes &lt;25</th>
      <th class="num">Calm days &lt;25</th><th class="num">Pinned scores</th><th class="num">Duration AUC</th><th class="num">Credit AUC</th>
      <th class="num">Avg days to Fear</th><th class="num">AUC before / after ${B.holdout_split.slice(0, 4)}</th><th class="num">Corr. w/ NFCI</th><th class="num">Today</th></tr></thead><tbody>
    ${order.map((k) => { const v = V[k], c = v.composite; return `<tr class="${k === "LIVE" ? "hl" : ""}">
      <td>${esc(v.label)}<br><span class="muted" style="font-weight:400">${esc(v.desc)}</span></td>
      <td class="num">${f3(c.auc_vs_calm)}</td><td class="num">${f3(c.auc_loo_min)}&ndash;${f3(c.auc_loo_max)}</td>
      <td class="num">${c.hit_fear}/${c.episodes}</td><td class="num">${c.hit_extreme}/${c.episodes}</td><td class="num">${c.false_extreme_calm}%</td>
      <td class="num">${v.saturation_pct}%</td><td class="num">${f3(v.duration.auc_vs_calm)}</td><td class="num">${f3(v.credit.auc_vs_calm)}</td>
      <td class="num">${f1(c.avg_days_to_fear)}</td><td class="num">${f3(c.auc_early)} / ${f3(c.auc_late)}</td><td class="num">${fmtNum(v.corr_nfci, 2)}</td><td class="num">${f1(v.latest.Composite)}</td></tr>`; }).join("")}
    ${B.benchmark ? (() => { const c = B.benchmark.composite; return `<tr class="muted"><td><em>${esc(B.benchmark.label)}</em><br><span style="font-weight:400">${esc(B.benchmark.desc)}</span></td>
      <td class="num">${f3(c.auc_vs_calm)}</td><td class="num">${f3(c.auc_loo_min)}&ndash;${f3(c.auc_loo_max)}</td><td class="num">${c.hit_fear}/${c.episodes}</td><td class="num">${c.hit_extreme}/${c.episodes}</td>
      <td class="num">${c.false_extreme_calm}%</td><td class="num">&ndash;</td><td class="num">&ndash;</td><td class="num">&ndash;</td><td class="num">${f1(c.avg_days_to_fear)}</td>
      <td class="num">${f3(c.auc_early)} / ${f3(c.auc_late)}</td><td class="num">&ndash;</td><td class="num">&ndash;</td></tr>`; })() : ""}
    </tbody></table>`;

  // ---------------------------------------------------------------- episodes table
  const o = Object.fromEntries(O.composite.episode_rows.map((e) => [e.episode, e]));
  const nb = B.benchmark ? Object.fromEntries(B.benchmark.composite.episode_rows.map((e) => [e.episode, e])) : {};
  document.getElementById("episodes").innerHTML = `<table class="data"><thead><tr>
      <th>Episode</th><th>Dates</th><th>Type</th><th class="num">Original low</th><th class="num">Original avg</th>
      <th class="num">Live low</th><th class="num">Live avg</th><th>Live low on</th><th class="num">Business days to Fear</th><th class="num">NFCI low</th></tr></thead><tbody>
    ${A.composite.episode_rows.map((e) => `<tr><td>${esc(e.episode)}</td><td>${fmtDate(e.start)} &ndash; ${fmtDate(e.end, "long")}</td><td>${esc(e.kind)}</td>
      <td class="num">${f1(o[e.episode].min)}</td><td class="num">${f1(o[e.episode].mean)}</td>
      <td class="num">${f1(e.min)}</td><td class="num">${f1(e.mean)}</td><td>${e.min_date ? fmtDate(e.min_date, "long") : "n/a"}</td>
      <td class="num">${e.days_to_fear ?? "never"}</td><td class="num">${nb[e.episode] ? f1(nb[e.episode].min) : "n/a"}</td></tr>`).join("")}
    </tbody></table>`;

  // ---------------------------------------------------------------- window sensitivity
  document.getElementById("windows").innerHTML = `<table class="data"><thead><tr><th>ID</th><th>Indicator</th>
      ${B.windows.map((w) => `<th class="num">${w}d</th>`).join("")}</tr></thead><tbody>
    ${B.window_sensitivity.map((r) => `<tr class="${r.current === null ? "muted" : ""}"><td>${r.id}</td><td>${esc(r.name)}</td>
      ${B.windows.map((w) => `<td class="num ${w === r.best ? "best" : ""} ${w === r.current ? "cur" : ""}">${f3(r.auc[String(w)])}</td>`).join("")}</tr>`).join("")}
    </tbody></table>`;

  // ---------------------------------------------------------------- how + proxy
  const pc = B.production_vs_backtest_credit;
  const how = [
    `${({9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve", 13: "Thirteen", 14: "Fourteen"})[Object.keys(V).length] || Object.keys(V).length} versions of the scoring method are run on identical data. Each produces daily indicator, dimension and Composite scores for 2004&ndash;2026, and they are compared from 2013, when every method has enough history. Each version uses the indicators that were live at the time (for example, the original includes 5s30s and bid-to-cover).`,
    "Stress episodes are labeled from well-known events (taper tantrum, energy selloff, COVID, the 2022 rate shocks, SVB, the 2023 term-premium selloff, the 2024 carry unwind, the 2025 tariff shock, and others). Calm periods: H1 2014, 2017, late 2019, mid-2021. Results depend on these labels.",
    "Duration episodes test the Duration dimension, credit episodes test the Credit dimension, and the Composite is tested on all of them.",
    "FRED serves only about 3 years of ICE BofA spread data, so the three credit-spread indicators use long-history stand-ins: Moody's Baa minus 10Y (investment grade), Moody's Baa minus Aaa (quality spread), and the 63-day return of HYG minus IEF (high yield). The table below shows how closely they track the ICE series.",
    pc ? `Over the ${pc.n} days where both exist, the backtest's Credit dimension correlates ${fmtNum(pc.corr, 2)} with the live (ICE-based) one, but averages ${fmtNum(pc.mean_gap, 1)} points higher, so the live index reads more fearful on credit than the stand-ins do.` : "",
    "The leveraged-loan ETF (BKLN) starts in 2011, so it joins in 2013 and uses the normal curve until mid-2014. Foreign custody holdings are dated by publication (Thursday) and the NFCI by its Wednesday release, so neither peeks ahead.",
    "SOFR begins in April 2018, so the funding-stress indicator joins the backtest in 2019. Before then a dimension averages the indicators that exist (at least 3 required).",
    `Stability check: AUC is also computed separately for episodes before and after ${B.holdout_split.slice(0, 4)}. A method that only works in one era would show it there.`,
    "The NFCI benchmark is converted to the same 0&ndash;100 scale (historical percentile since 1971, flipped) and scored on the same episodes. It is not part of the index.",
    "Windows and labels were not tuned to make any method win. The window-sensitivity table shows what tuning would suggest, but picking from it would fit the past rather than test it.",
  ].filter(Boolean);
  document.getElementById("how").innerHTML = how.map((t) => `<li>${t}</li>`).join("");
  document.getElementById("proxy").innerHTML = `<table class="data"><thead><tr><th>ICE series (live index)</th><th>Backtest stand-in</th>
      <th class="num">Correlation (levels)</th><th class="num">Correlation (20-day changes)</th><th class="num">Days</th></tr></thead><tbody>
    ${B.proxy_check.map((p) => `<tr><td>${esc(p.ice)}</td><td>${esc(p.proxy)}</td><td class="num">${fmtNum(p.corr, 2)}</td>
      <td class="num">${p.corr20 === null ? "n/a" : fmtNum(p.corr20, 2)}</td><td class="num">${p.n}</td></tr>`).join("")}</tbody></table>`;
})();
