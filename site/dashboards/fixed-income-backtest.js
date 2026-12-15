/* Backtest page. Data: window.FI_BACKTEST (written by pipeline/backtest_fixed_income.py). */
(function () {
  "use strict";
  const { lineChart, fmtDate, fmtNum, esc, initThemeToggle } = MD;
  const B = window.FI_BACKTEST;
  const charts = [];
  initThemeToggle(() => charts.forEach((c) => c.render()));
  if (!B) { document.querySelector("main").insertAdjacentHTML("afterbegin", '<div class="card section">Backtest data not found.</div>'); return; }

  const DUR = "Duration / Rates", CRED = "Credit / Risk Appetite";
  const V = B.variants, O = V.V0, A = V.V3;
  const f3 = (x) => (x === null || x === undefined || Number.isNaN(x) ? "n/a" : fmtNum(x, 3));
  const f1 = (x) => (x === null || x === undefined ? "n/a" : fmtNum(x, 1));

  document.getElementById("sub").textContent =
    `${fmtDate(B.eval_start, "long")} to ${fmtDate(B.eval_end, "long")}: ${B.eval_days.toLocaleString()} trading days, ${B.episodes.length} labeled stress episodes, ${B.calm.length} calm periods. No look-ahead: every statistic uses only data available on that day.`;

  // ---------------------------------------------------------------- tiles
  const tiles = [
    ["Episodes caught", `${A.composite.hit_fear} of ${A.composite.episodes}`, "Adopted method: Composite fell below 45 (Fear) in every episode"],
    ["False alarms", `${A.composite.false_extreme_calm}%`, "Calm-period days in Extreme Fear (adopted)"],
    ["Separation (AUC)", `${f3(A.composite.auc_vs_calm)}`, `Adopted, vs ${f3(O.composite.auc_vs_calm)} for the original method`],
    ["Pinned scores", `${A.saturation_pct}%`, `Indicator-days at 0 or 100 (adopted), vs ${O.saturation_pct}% original`],
  ];
  document.getElementById("tiles").innerHTML = tiles.map(([l, v, s]) =>
    `<div class="card tile"><p class="eyebrow">${esc(l)}</p><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");

  // ---------------------------------------------------------------- findings (numbers read from the data)
  const W = Object.fromEntries(B.window_sensitivity.map((r) => [r.id, r]));
  const allCaught = Object.values(V).every((v) => v.composite.hit_fear === v.composite.episodes);
  const noFalse = Object.values(V).every((v) => v.composite.false_extreme_calm === 0);
  const findings = [
    `${allCaught ? "Every method tested" : "Most methods"} pushed the Composite into Fear (below 45) during ${allCaught ? "all" : "most"} ${B.episodes.length} stress episodes${noFalse ? ", and none put a single calm-period day in Extreme Fear" : ""}. In practice the index works under any of them.`,
    `The original method separated stress from calm best: AUC ${f3(O.composite.auc_vs_calm)} vs ${f3(A.composite.auc_vs_calm)} for the adopted one. The gap holds when any one episode is dropped (leave-one-out ${f3(O.composite.auc_loo_min)}&ndash;${f3(O.composite.auc_loo_max)} vs ${f3(A.composite.auc_loo_min)}&ndash;${f3(A.composite.auc_loo_max)}).`,
    `The trade-off: the adopted method pins indicator scores at 0 or 100 far less often (${A.saturation_pct}% of indicator-days vs ${O.saturation_pct}%), so it keeps telling "bad" from "very bad". But fewer episodes reach Extreme Fear (${A.composite.hit_extreme} of ${A.composite.episodes} vs ${O.composite.hit_extreme}).`,
    `Taken one at a time, each change cost some separation: the 3-year std window (AUC ${f3(O.composite.auc_vs_calm)} &rarr; ${f3(V.V1.composite.auc_vs_calm)}), percentile scoring (&rarr; ${f3(V.V2.composite.auc_vs_calm)}), and moving safe-haven and funding to 125 days (${f3(V.V4.composite.auc_vs_calm)} &rarr; ${f3(A.composite.auc_vs_calm)}).`,
    `Credit / Risk Appetite is the strong side under every method (AUC ${f3(A.credit.auc_vs_calm)} adopted). Duration / Rates is the weak side (${f3(A.duration.auc_vs_calm)} adopted, ${f3(O.duration.auc_vs_calm)} original).`,
    `The 5s30s curve indicator works against the index: at its 1000-day window its AUC is ${f3(W.D3.auc["1000"])}, meaning it reads more confident during stress than in calm periods. Removing it lifts the adopted method's AUC to ${f3(V.V5.composite.auc_vs_calm)}.`,
    `Windows: safe-haven demand (AUC ${f3(W.C4.auc["125"])} at 125 days vs ${f3(W.C4.auc["365"])} at 365) and funding stress (${f3(W.C5.auc["125"])} vs ${f3(W.C5.auc["365"])}) both did better with longer windows than the 125 days now in use. MOVE peaked around ${W.D1.best} days; term premium and auction demand did best at ${W.D4.best} days.`,
  ];
  document.getElementById("findings").innerHTML = findings.map((t) => `<li>${t}</li>`).join("");

  // ---------------------------------------------------------------- charts
  const C = B.chart;
  const bands = B.episodes.map((e) => ({ start: e.start, end: e.end, label: `${e.name} (${fmtDate(e.start, "month")})` }));
  const series = (col) => [
    { key: "V3", name: "Adopted", values: C[`V3|${col}`], color: "var(--series-1)" },
    { key: "V0", name: "Original", values: C[`V0|${col}`], color: "var(--series-2)" },
  ];
  document.getElementById("legend-main").innerHTML =
    `<span class="key"><span class="line-key" style="background:var(--series-1)"></span>Adopted method</span>
     <span class="key"><span class="line-key" style="background:var(--series-2)"></span>Original method</span>
     <span class="key"><span class="key-swatch"></span>Stress episode</span>`;
  const base = { dates: C.dates, y: [0, 100], yTicks: [0, 25, 50, 75, 100], bands, refLines: [{ y: 45, label: "Fear below 45" }], fmt: (v) => f1(v) };
  charts.push(lineChart(document.getElementById("chart-main"), { ...base, series: series("Composite"), height: 320, endLabels: false,
    ariaLabel: "Composite index 2013 to 2026, adopted vs original method, with stress episodes shaded" }));
  charts.push(lineChart(document.getElementById("chart-dur"), { ...base, series: series(DUR), height: 220, endLabels: false,
    ariaLabel: "Duration / Rates dimension, adopted vs original" }));
  charts.push(lineChart(document.getElementById("chart-cred"), { ...base, series: series(CRED), height: 220, endLabels: false,
    ariaLabel: "Credit / Risk Appetite dimension, adopted vs original" }));

  // ---------------------------------------------------------------- variants table
  const order = ["V0", "V1", "V2", "V4", "V3", "V5", "S1", "S2"].filter((k) => V[k]);
  document.getElementById("variants").innerHTML = `<table class="data"><thead><tr>
      <th>Method</th><th class="num">AUC</th><th class="num">Leave-one-out range</th><th class="num">Episodes &lt;45</th><th class="num">Episodes &lt;25</th>
      <th class="num">Calm days &lt;25</th><th class="num">Pinned scores</th><th class="num">Duration AUC</th><th class="num">Credit AUC</th>
      <th class="num">Avg days to Fear</th><th class="num">Corr. w/ VIX</th><th class="num">Today</th></tr></thead><tbody>
    ${order.map((k) => { const v = V[k], c = v.composite; return `<tr class="${k === "V3" ? "hl" : ""}">
      <td>${esc(v.label)}${k === "V3" ? " (live)" : ""}<br><span class="muted" style="font-weight:400">${esc(v.desc)}</span></td>
      <td class="num">${f3(c.auc_vs_calm)}</td><td class="num">${f3(c.auc_loo_min)}&ndash;${f3(c.auc_loo_max)}</td>
      <td class="num">${c.hit_fear}/${c.episodes}</td><td class="num">${c.hit_extreme}/${c.episodes}</td><td class="num">${c.false_extreme_calm}%</td>
      <td class="num">${v.saturation_pct}%</td><td class="num">${f3(v.duration.auc_vs_calm)}</td><td class="num">${f3(v.credit.auc_vs_calm)}</td>
      <td class="num">${f1(c.avg_days_to_fear)}</td><td class="num">${fmtNum(v.corr_vix, 2)}</td><td class="num">${f1(v.latest.Composite)}</td></tr>`; }).join("")}
    </tbody></table>`;

  // ---------------------------------------------------------------- episodes table
  const o = Object.fromEntries(O.composite.episode_rows.map((e) => [e.episode, e]));
  document.getElementById("episodes").innerHTML = `<table class="data"><thead><tr>
      <th>Episode</th><th>Dates</th><th>Type</th><th class="num">Original low</th><th class="num">Original avg</th>
      <th class="num">Adopted low</th><th class="num">Adopted avg</th><th>Adopted low on</th><th class="num">Business days to Fear</th></tr></thead><tbody>
    ${A.composite.episode_rows.map((e) => `<tr><td>${esc(e.episode)}</td><td>${fmtDate(e.start)} &ndash; ${fmtDate(e.end, "long")}</td><td>${esc(e.kind)}</td>
      <td class="num">${f1(o[e.episode].min)}</td><td class="num">${f1(o[e.episode].mean)}</td>
      <td class="num">${f1(e.min)}</td><td class="num">${f1(e.mean)}</td><td>${e.min_date ? fmtDate(e.min_date, "long") : "n/a"}</td>
      <td class="num">${e.days_to_fear ?? "never"}</td></tr>`).join("")}
    </tbody></table>`;

  // ---------------------------------------------------------------- window sensitivity
  document.getElementById("windows").innerHTML = `<table class="data"><thead><tr><th>ID</th><th>Indicator</th>
      ${B.windows.map((w) => `<th class="num">${w}d</th>`).join("")}</tr></thead><tbody>
    ${B.window_sensitivity.map((r) => `<tr><td>${r.id}</td><td>${esc(r.name)}</td>
      ${B.windows.map((w) => `<td class="num ${w === r.best ? "best" : ""} ${w === r.current ? "cur" : ""}">${f3(r.auc[String(w)])}</td>`).join("")}</tr>`).join("")}
    </tbody></table>`;

  // ---------------------------------------------------------------- how + proxy
  const pc = B.production_vs_backtest_credit;
  const how = [
    "Eight versions of the scoring method are run on identical data. Each produces daily indicator, dimension and Composite scores for 2004&ndash;2026, and they are compared from 2013, when every method has enough history.",
    "Stress episodes are labeled from well-known events (taper tantrum, energy selloff, COVID, the 2022 rate shocks, SVB, the 2023 term-premium selloff, the 2024 carry unwind, the 2025 tariff shock, and others). Calm periods: H1 2014, 2017, late 2019, mid-2021. Results depend on these labels.",
    "Duration episodes test the Duration dimension, credit episodes test the Credit dimension, and the Composite is tested on all of them.",
    "FRED serves only about 3 years of ICE BofA spread data, so the three credit-spread indicators use long-history stand-ins: Moody's Baa minus 10Y (investment grade), Moody's Baa minus Aaa (quality spread), and the 63-day return of HYG minus IEF (high yield). The table below shows how closely they track the ICE series.",
    pc ? `Over the ${pc.n} days where both exist, the backtest's Credit dimension correlates ${fmtNum(pc.corr, 2)} with the live (ICE-based) one, but averages ${fmtNum(pc.mean_gap, 1)} points higher, so the live index reads more fearful on credit than the stand-ins do.` : "",
    "SOFR begins in April 2018, so the funding-stress indicator joins the backtest in 2019. Before then a dimension averages the indicators that exist (at least 3 required).",
    "Windows and labels were not tuned to make any method win. The window-sensitivity table shows what tuning would suggest, but picking from it would fit the past rather than test it.",
  ].filter(Boolean);
  document.getElementById("how").innerHTML = how.map((t) => `<li>${t}</li>`).join("");
  document.getElementById("proxy").innerHTML = `<table class="data"><thead><tr><th>ICE series (live index)</th><th>Backtest stand-in</th>
      <th class="num">Correlation (levels)</th><th class="num">Correlation (20-day changes)</th><th class="num">Days</th></tr></thead><tbody>
    ${B.proxy_check.map((p) => `<tr><td>${esc(p.ice)}</td><td>${esc(p.proxy)}</td><td class="num">${fmtNum(p.corr, 2)}</td>
      <td class="num">${p.corr20 === null ? "n/a" : fmtNum(p.corr20, 2)}</td><td class="num">${p.n}</td></tr>`).join("")}</tbody></table>`;
})();
