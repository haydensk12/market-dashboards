/* AI Debt Health: page logic. Data: window.AI_DEBT (written by pipeline/ai_debt_health.py). */
(function () {
  "use strict";
  const { lineChart, meterHTML, fmtDate, fmtNum, esc, BANDS, initThemeToggle } = MD;
  const D = window.AI_DEBT;
  const charts = [];
  initThemeToggle(() => charts.forEach((c) => c.render()));
  document.getElementById("yr").textContent = new Date().getFullYear();
  if (!D) {
    document.querySelector("main").insertAdjacentHTML("afterbegin", '<div class="card section">Data not found. Run <code>py pipeline/ai_debt_health.py</code>.</div>');
    return;
  }

  const ALL = "All AI";
  const TIERS = [ALL, ...Object.keys(D.tiers).filter((t) => t !== ALL)];
  const SHORT = { [ALL]: "All AI", "Hyperscalers / AI providers": "Hyperscalers", Neoclouds: "Neoclouds", "Data-center REITs": "Data centers" };
  const n0 = (x) => (x === null || x === undefined ? "n/a" : fmtNum(x, 0));
  const n1 = (x) => (x === null || x === undefined ? "n/a" : fmtNum(x, 1));
  const n2 = (x) => (x === null || x === undefined ? "n/a" : fmtNum(x, 2));
  const bp = (x) => (x === null || x === undefined ? "n/a" : `${fmtNum(x, 0)} bp`);
  const sbp = (x) => (x === null || x === undefined ? "n/a" : `${x > 0 ? "+" : ""}${fmtNum(x, 0)} bp`);
  const pct = (x) => (x === null || x === undefined ? "n/a" : `${fmtNum(x * 100, 0)}%`);
  const xr = (x) => (x === null || x === undefined ? "n/a" : x >= 99 ? "n/m" : `${fmtNum(x, 1)}x`);

  document.getElementById("asof").textContent = `Data as of the ${fmtDate(D.as_of, "long")} close.`;
  const gen = new Date(D.generated_at);
  document.getElementById("updated").textContent = `Updated ${gen.toLocaleDateString(undefined, { month: "short", day: "numeric" })}, ${gen.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}`;

  let tier = ALL;
  const tiersEl = document.getElementById("tiers");
  tiersEl.innerHTML = TIERS.map((t) => `<button type="button" data-t="${esc(t)}" aria-pressed="${t === tier}">${esc(SHORT[t] || t)}</button>`).join("");
  tiersEl.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    tier = b.dataset.t;
    tiersEl.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    render();
  });

  const inTier = (c) => c.include && (tier === ALL || c.tier === tier);
  const weightOf = (c) => (c.include && c.debt_bn ? c.debt_bn : 0);
  function wavg(list, get) {
    let num = 0, den = 0;
    list.forEach((c) => { const v = get(c), w = weightOf(c); if (v !== null && v !== undefined && w > 0) { num += v * w; den += w; } });
    return den > 0 ? num / den : null;
  }
  function median(vals) {
    const v = vals.filter((x) => x !== null && x !== undefined).sort((a, b) => a - b);
    if (!v.length) return null;
    const m = Math.floor(v.length / 2);
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }
  function niceMax(vals, floor) {
    const m = Math.max(floor, ...vals.filter((v) => v !== null && Number.isFinite(v)));
    const step = m > 1000 ? 500 : m > 400 ? 200 : m > 150 ? 100 : 50;
    return Math.ceil(m / step) * step;
  }
  const tick = (max, k = 4) => Array.from({ length: k + 1 }, (_, i) => Math.round((max / k) * i));

  function tile(id, eyebrow, score, rating, foot) {
    document.getElementById(id).innerHTML = `
      <p class="eyebrow">${esc(eyebrow)}</p>
      <div class="tile-num">${score === null || score === undefined ? "--" : fmtNum(score, 0)}</div>
      <div class="tile-rating">${esc(rating || "Insufficient data")}</div>
      ${meterHTML(score, eyebrow)}
      <div class="tile-foot">${foot}</div>`;
  }

  // ------------------------------------------------------------ charts (created once, updated per tier)
  const H = D.history;
  let sprChart = null, histChart = null;
  const RANGES = [["1Y", 252], ["3Y", 756], ["5Y", 1260], ["All", Infinity]];
  let range = "3Y";
  const rangesEl = document.getElementById("ranges");
  rangesEl.innerHTML = RANGES.map(([k]) => `<button type="button" data-r="${k}" aria-pressed="${k === range}">${k}</button>`).join("");
  rangesEl.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    range = b.dataset.r;
    rangesEl.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    renderHistory();
  });
  const histSeries = [
    { suffix: "Composite", name: "AI debt health", color: "var(--series-1)" },
    { suffix: "Market", name: "Market-implied credit", color: "var(--series-2)" },
    { suffix: "Balance sheet", name: "Balance-sheet health", color: "var(--series-3)" },
  ];
  document.getElementById("hist-legend").innerHTML = histSeries
    .map((s) => `<span class="key"><span class="line-key" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("");

  function renderHistory() {
    const len = RANGES.find(([k]) => k === range)[1];
    const n = H.dates.length, start = len === Infinity ? 0 : Math.max(0, n - len);
    const cfg = {
      dates: H.dates.slice(start),
      series: histSeries.map((s) => ({ key: s.suffix, name: s.name, color: s.color, values: (H[`${tier} | ${s.suffix}`] || []).slice(start) })),
      y: [0, 100], yTicks: [0, 25, 50, 75, 100], height: 280, refLines: [{ y: 50, label: "Neutral 50" }],
      fmt: (v) => fmtNum(v, 1), ariaLabel: `${tier}: AI debt health score history, 0 to 100`,
    };
    if (histChart) histChart.update(cfg); else { histChart = lineChart(document.getElementById("hist-chart"), cfg); charts.push(histChart); }
    document.getElementById("hist-note").textContent =
      "Balance-sheet scores step when new quarterly filings arrive; market scores move daily. Group membership changes over time as companies list (CoreWeave in 2025, for example).";
  }

  function renderSpreads(T) {
    const n = H.dates.length, start = Math.max(0, n - 756);
    const own = (H[`${tier} | Implied spread (bp)`] || []).slice(start);
    const ig = (H["IG OAS (bp)"] || []).slice(start), hy = (H["HY OAS (bp)"] || []).slice(start);
    const series = [
      { key: "own", name: `${SHORT[tier] || tier} implied spread`, short: SHORT[tier] || tier, values: own, color: "var(--series-1)" },
      { key: "ig", name: "Investment grade (ICE IG OAS)", short: "IG", values: ig, color: "var(--series-2)" },
      { key: "hy", name: "High yield (ICE HY OAS)", short: "HY", values: hy, color: "var(--series-3)" },
    ];
    document.getElementById("spr-legend").innerHTML = series
      .map((s) => `<span class="key"><span class="line-key" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("");
    const max = niceMax([...own, ...ig, ...hy], 100);
    const cfg = { dates: H.dates.slice(start), series, y: [0, max], yTicks: tick(max), height: 260, fmt: (v) => `${fmtNum(v, 0)} bp`,
      ariaLabel: `${tier} implied credit spread vs investment-grade and high-yield spreads, last 3 years, basis points` };
    if (sprChart) sprChart.update(cfg); else { sprChart = lineChart(document.getElementById("spr-chart"), cfg); charts.push(sprChart); }
    const B = D.benchmarks;
    document.getElementById("spread-stats").innerHTML = [
      ["Implied spread", bp(T.spread), `Debt-weighted, ${SHORT[tier] || tier}`],
      ["vs investment grade", sbp(T.vs_ig), `IG OAS today: ${bp(B.ig_oas)}`],
      ["vs high yield", sbp(T.vs_hy), `HY OAS today: ${bp(B.hy_oas)}`],
    ].map(([l, v, s]) => `<div><p class="eyebrow">${esc(l)}</p><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");
    document.getElementById("spr-note").textContent =
      (T.vs_hy !== null && T.vs_hy > 0 ? "This group's implied spread is wider than the high-yield index: the stock market is pricing junk-level credit risk. "
        : T.vs_ig !== null && T.vs_ig > 0 ? "This group's implied spread sits between investment grade and high yield. "
        : "This group's implied spread is tighter than the average investment-grade company. ") +
      "Implied spreads are modeled from stock prices, not traded; read the direction more than the exact level.";
  }

  function render() {
    const T = D.tiers[tier];
    const list = D.companies.filter(inTier);
    document.getElementById("tier-members").textContent = `${list.length} companies, $${fmtNum(T.debt_bn, 0)}bn debt incl. leases`;

    // hero
    const sc = T.composite;
    document.getElementById("comp-num").textContent = sc === null ? "--" : fmtNum(sc, 0);
    document.getElementById("comp-rating").textContent = T.rating || "Insufficient data";
    const s = sc ?? 50;
    document.getElementById("comp-scale").innerHTML = `
      <div class="scale-marker" style="left:${s}%" aria-hidden="true"></div>
      <div class="scale-bar" role="img" aria-label="Score ${fmtNum(sc, 1)} on a 0 to 100 scale, rated ${esc(T.rating || "n/a")}">
        ${BANDS.map((b) => `<span class="${b.cls}" style="flex:${b.max - b.min}"></span>`).join("")}</div>
      <div class="scale-ticks">${[0, 25, 45, 55, 75, 100].map((t) => `<span style="left:${t}%">${t}</span>`).join("")}</div>
      <div class="scale-names">${BANDS.map((b) => `<span style="flex:${b.max - b.min}">${b.name.replace(" ", "<br>")}</span>`).join("")}</div>`;
    document.getElementById("comp-note").textContent =
      `50/50 blend of market-implied credit and balance-sheet health, weighted by debt. ${T.n_scored} of ${list.length} companies scored.`;

    tile("tile-mkt", "Market-implied credit", T.market, T.market === null ? null : MD_rating(T.market),
      "Implied spreads vs IG and HY, distance to default, stock drawdown. Daily.");
    tile("tile-bs", "Balance-sheet health", T.balance, T.balance === null ? null : MD_rating(T.balance),
      "Leverage, interest coverage, capex funding, debt growth, near-term maturities. Quarterly.");
    const pace = T.pace_score;
    document.getElementById("tile-pace").innerHTML = `
      <p class="eyebrow">Borrowing pace</p>
      <div class="tile-num">${pace === null || pace === undefined ? "--" : fmtNum(pace, 0)}</div>
      <div class="tile-rating">${pace === null || pace === undefined ? "Insufficient history" : pace >= 80 ? "Borrowing boom" : pace >= 60 ? "Busy" : pace >= 40 ? "Normal" : "Quiet"}</div>
      <div class="pace-bar" style="height:8px;border-radius:4px;background:var(--surface-2);position:relative;overflow:hidden" role="img" aria-label="Borrowing pace ${n0(pace)} of 100">
        <span style="position:absolute;left:0;top:0;bottom:0;width:${pace ?? 0}%;background:var(--text-secondary);border-radius:4px"></span></div>
      <div class="tile-foot">${T.pace_count ?? "n/a"} new-debt filings in the last 90 days, ranked against this group's history. Not part of the score: a boom is a vulnerability.</div>`;

    renderSpreads(T);
    renderHistory();

    // indicators table
    const IND = D.indicators;
    const valueOf = (c, id) => {
      const map = { M1: c.spread, M2: c.vs_ig, M3: c.vs_hy, M4: c.dd, M5: c.drawdown };
      return id.startsWith("M") ? map[id] : c.ratios ? c.ratios[id] : null;
    };
    const fmtVal = (id, v) => (v === null || v === undefined ? "n/a" : id === "M1" ? bp(v) : id === "M2" || id === "M3" ? sbp(v)
      : id === "M4" ? n1(v) : id === "M5" ? `${n1(v)}%` : id === "B3" || id === "B4" ? pct(v) : id === "B5" ? n2(v) : xr(v));
    const scoreOf = (c, id) => (id.startsWith("M") ? c.m_scores[id] : c.bs_scores ? c.bs_scores[id] : null);
    let dimPrev = "";
    document.getElementById("ind-table").innerHTML = `<table class="data"><thead><tr><th>ID</th><th>Indicator</th><th>Direction</th>
        <th class="num">Typical value</th><th class="num">Score (debt-weighted)</th><th>Scoring</th></tr></thead><tbody>
      ${IND.map((ind) => {
        const head = ind.dimension !== dimPrev ? `<tr><td colspan="6" class="dim-label">${esc(ind.dimension)}</td></tr>` : "";
        dimPrev = ind.dimension;
        const scr = wavg(list, (c) => scoreOf(c, ind.id));
        const typical = median(list.map((c) => valueOf(c, ind.id)));
        const rule = ind.strong !== null ? `100 at ${fmtVal(ind.id, ind.strong)}, 0 at ${fmtVal(ind.id, ind.weak)}` : "Historical percentile";
        return `${head}<tr><td>${ind.id}</td><td>${esc(ind.name)}<br><span class="muted" style="font-size:12px">${esc(ind.why || "")}</span></td>
          <td>${esc(ind.direction)}</td><td class="num">${fmtVal(ind.id, typical)}</td><td class="num"><b>${n0(scr)}</b></td><td class="muted">${esc(rule)}</td></tr>`;
      }).join("")}</tbody></table>`;

    // companies table
    const rows = D.companies.filter((c) => tier === ALL || c.tier === tier).slice().sort((a, b) => (b.debt_bn || 0) - (a.debt_bn || 0));
    document.getElementById("co-table").innerHTML = `<table class="data"><thead><tr>
        <th>Company</th>${tier === ALL ? "<th>Group</th>" : ""}<th class="num">Debt incl. leases</th><th class="num">of which leases</th>
        <th class="num">Implied spread</th><th class="num">vs IG</th><th class="num">vs HY</th><th class="num">Dist. to default</th>
        <th class="num">Net debt / EBITDA</th><th class="num">Interest cover</th><th class="num">Capex / OCF</th><th class="num">Debt growth</th>
        <th class="num">Market</th><th class="num">Balance sheet</th><th class="num">Score</th></tr></thead><tbody>
      ${rows.map((c) => { const r = c.ratios || {}; return `<tr class="${c.include ? "" : "off"}">
        <td><b>${esc(c.company)}</b> <span class="muted">${esc(c.ticker)}</span>${c.include ? "" : ' <span class="chip">excluded</span>'}<br>
          <span class="muted" style="font-size:12px">${esc(c.note || "")}${c.fin_end ? ` &middot; financials to ${fmtDate(c.fin_end, "long")}` : ""}${c.fin_end && (new Date(D.as_of) - new Date(c.fin_end)) / 864e5 > 200 ? ` <strong title="SEC XBRL data has no newer quarter for this company; balance-sheet ratios may be out of date">(stale)</strong>` : ""}</span></td>
        ${tier === ALL ? `<td>${esc(SHORT[c.tier] || c.tier)}</td>` : ""}
        <td class="num">${c.debt_bn === null ? "n/a" : `$${n1(c.debt_bn)}bn`}</td>
        <td class="num">${c.debt_bn && c.leases_bn !== null ? pct(c.leases_bn / c.debt_bn) : "n/a"}</td>
        <td class="num">${bp(c.spread)}</td><td class="num">${sbp(c.vs_ig)}</td><td class="num">${sbp(c.vs_hy)}</td><td class="num">${n1(c.dd)}</td>
        <td class="num">${r.B1 !== undefined && r.B1 < 0 ? "net cash" : xr(r.B1)}</td><td class="num">${r.B2 >= 999 ? "no interest" : xr(r.B2)}</td>
        <td class="num">${r.B3 >= 9.99 ? "n/m" : pct(r.B3)}</td><td class="num">${r.B4 >= 9.99 ? "n/m" : pct(r.B4)}</td>
        <td class="num">${n0(c.market)}</td><td class="num">${n0(c.balance)}</td><td class="num score"><b>${n0(c.score)}</b></td></tr>`; }).join("")}
      </tbody></table>`;
    document.getElementById("co-note").textContent =
      "Sorted by debt. n/m = not meaningful (negative EBITDA or operating cash flow). Group scores weight each company by its debt, so the largest borrowers count most. Change the list or Include flags in the workbook's AI Universe sheet.";
  }

  function MD_rating(v) {
    const bands = [[75, "Extreme Confidence"], [55, "Confidence"], [45, "Neutral"], [25, "Fear"], [0, "Extreme Fear"]];
    return bands.find(([lo]) => v >= lo)[1];
  }

  render();
})();
