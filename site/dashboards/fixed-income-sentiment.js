/* Fixed-Income Market Sentiment Index: page logic. Data: window.FI_SENTIMENT (written by the pipeline). */
(function () {
  "use strict";
  const { lineChart, meterHTML, fmtDate, fmtNum, esc, BANDS, initThemeToggle } = MD;
  const D = window.FI_SENTIMENT;
  const DUR = "Duration / Rates", CRED = "Credit / Risk Appetite";
  const charts = [];
  initThemeToggle(() => charts.forEach((c) => c.render()));

  if (!D) {
    document.querySelector("main").insertAdjacentHTML("afterbegin",
      '<div class="card section">Data file not found. Run <code>py pipeline/fixed_income_sentiment.py</code> to generate it.</div>');
    return;
  }

  // ------------------------------------------------------------ formatting per unit
  const UNIT_DIGITS = { bp: 0, "%": 2, x: 2, index: 1, "pct pts": 1, "$bn": 0, $: 2 };
  const fmtVal = (v, unit) => {
    if (v === null || v === undefined) return "n/a";
    const s = fmtNum(v, UNIT_DIGITS[unit] ?? 2);
    return unit === "index" ? s : unit === "$bn" ? `$${s}bn` : unit === "$" ? `$${s}` : unit === "%" ? `${s}%` : unit === "x" ? `${s}x` : `${s} ${unit}`;
  };
  const fmtZ = (z) => (z === null || z === undefined ? "n/a" : (z > 0 ? "+" : "") + fmtNum(z, 2));

  // ------------------------------------------------------------ header
  document.getElementById("asof").textContent = `Data as of the ${fmtDate(D.as_of, "long")} close.`;
  const gen = new Date(D.generated_at);
  document.getElementById("updated").textContent = `Updated ${gen.toLocaleDateString(undefined, { month: "short", day: "numeric" })}, ${gen.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}`;

  // ------------------------------------------------------------ composite hero
  const comp = D.composite;
  document.getElementById("comp-num").textContent = comp.score === null ? "--" : fmtNum(comp.score, 0);
  document.getElementById("comp-rating").textContent = comp.rating || "Insufficient data";
  const sc = comp.score ?? 50;
  document.getElementById("comp-scale").innerHTML = `
    <div class="scale-marker" style="left:${sc}%" aria-hidden="true"></div>
    <div class="scale-bar" role="img" aria-label="Composite ${fmtNum(comp.score, 1)} on a 0 to 100 scale, rated ${esc(comp.rating || "n/a")}">
      ${BANDS.map((b) => `<span class="${b.cls}" style="flex:${b.max - b.min}"></span>`).join("")}</div>
    <div class="scale-ticks">${[0, 25, 45, 55, 75, 100].map((t) => `<span style="left:${t}%">${t}</span>`).join("")}</div>
    <div class="scale-names">${BANDS.map((b) => `<span style="flex:${b.max - b.min}">${b.name.replace(" ", "<br>")}</span>`).join("")}</div>`;
  const dims = D.dimensions;
  const reporting = dims[DUR].reporting + dims[CRED].reporting, total = dims[DUR].total + dims[CRED].total;
  document.getElementById("comp-note").textContent =
    `50/50 blend of Duration / Rates and Credit / Risk Appetite. ${reporting} of ${total} indicators reporting.`;

  // ------------------------------------------------------------ dimension tiles
  const DIM_BLURB = {
    [DUR]: "Comfort holding interest-rate risk: rate vol, real yields, term premium, dealer takedown, foreign official demand.",
    [CRED]: "Comfort holding credit and liquidity risk: spreads, quality gap, safe-haven demand, funding stress, leveraged loans.",
  };
  function tile(id, name) {
    const d = dims[name];
    document.getElementById(id).innerHTML = `
      <p class="eyebrow">${esc(name)}</p>
      <div class="tile-num">${d.score === null ? "--" : fmtNum(d.score, 0)}</div>
      <div class="tile-rating">${esc(d.rating || "Insufficient data")}</div>
      ${meterHTML(d.score, name)}
      <div class="tile-foot">${esc(DIM_BLURB[name])}<br>${d.reporting} of ${d.total} indicators reporting &middot; weight ${fmtNum(d.weight * 100, 0)}%</div>`;
  }
  tile("tile-dur", DUR);
  tile("tile-cred", CRED);

  // ------------------------------------------------------------ history chart
  const H = D.history;
  const histSeries = [
    { key: "Composite", name: "Composite", color: "var(--series-1)" },
    { key: DUR, name: "Duration / Rates", color: "var(--series-2)" },
    { key: CRED, name: "Credit / Risk", color: "var(--series-3)" },
  ];
  document.getElementById("hist-legend").innerHTML = histSeries
    .map((s) => `<span class="key"><span class="line-key" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("");

  const RANGES = [["1M", 21], ["3M", 63], ["6M", 126], ["1Y", 252], ["3Y", 756], ["All", Infinity]];
  const n = H.dates.length;
  const available = RANGES.filter(([, len]) => len === Infinity || len < n);
  let range = "All";
  const histCfg = (len) => {
    const start = len === Infinity ? 0 : Math.max(0, n - len);
    return {
      dates: H.dates.slice(start),
      series: histSeries.map((s) => ({ ...s, values: (H[s.key] || []).slice(start) })),
      y: [0, 100], yTicks: [0, 25, 50, 75, 100], height: 300,
      refLines: [{ y: 50, label: "Neutral 50" }],
      fmt: (v) => fmtNum(v, 1),
      ariaLabel: "Composite and dimension scores over time, 0 to 100. Focus and use arrow keys to read values.",
    };
  };
  const histEl = document.getElementById("hist-chart");
  if (n > 1) {
    const hc = lineChart(histEl, histCfg(Infinity));
    charts.push(hc);
    const rangesEl = document.getElementById("ranges");
    rangesEl.innerHTML = available.map(([k]) => `<button type="button" data-r="${k}" aria-pressed="${k === range}">${k}</button>`).join("");
    rangesEl.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      range = b.dataset.r;
      rangesEl.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      hc.update(histCfg(RANGES.find(([k]) => k === range)[1]));
    });
  } else {
    histEl.innerHTML = '<p class="muted">Not enough history yet.</p>';
  }
  document.getElementById("hist-note").textContent = n
    ? `History begins ${fmtDate(H.dates[0], "long")}, the first day every indicator had a score. FRED serves only ~3 years of ICE BofA spread data, which the 365-day average plus at least a year of deviations need to warm up; the pipeline stores each day's data, so this history grows with every update.`
    : "";

  // ------------------------------------------------------------ benchmark (NFCI)
  const BM = D.benchmark;
  const benchEl = document.getElementById("benchmark");
  if (!BM) {
    benchEl.hidden = true;
  } else {
    const stat = (label, val, title) => `<span${title ? ` title="${esc(title)}"` : ""}>${esc(label)} <b>${val}</b></span>`;
    const comp = D.composite.score;
    document.getElementById("bench-stats").innerHTML = [
      stat("NFCI", `${BM.latest_value > 0 ? "+" : ""}${fmtNum(BM.latest_value, 2)}`, `Week ending ${fmtDate(BM.week_ending, "long")}. Positive = tighter than average, negative = looser.`),
      stat("As a score", `${fmtNum(BM.latest_score, 0)} (${esc(BM.rating)})`),
      stat("Our Composite", comp === null ? "n/a" : `${fmtNum(comp, 0)} (${esc(D.composite.rating)})`),
      BM.corr_backtest !== null && BM.corr_backtest !== undefined ? stat(`Correlation ${BM.backtest_span || "backtest"}`, fmtNum(BM.corr_backtest, 2), "Daily correlation of the backtested Composite with the NFCI score") : "",
      BM.auc_backtest !== undefined ? stat("Stress/calm AUC", `NFCI ${fmtNum(BM.auc_backtest, 3)} vs index ${fmtNum(BM.auc_index_backtest, 3)}`, "Backtest: probability a stress-episode day scores lower than a calm day") : "",
    ].filter(Boolean).join("");
    const benchSeries = [
      { key: "Composite", name: "Our Composite", color: "var(--series-1)" },
      { key: "NFCI score", name: "NFCI (as 0-100 score)", color: "var(--text-secondary)" },
    ];
    document.getElementById("bench-legend").innerHTML = benchSeries
      .map((s) => `<span class="key"><span class="line-key" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("");
    if (n > 1 && H["NFCI score"]) {
      charts.push(lineChart(document.getElementById("bench-chart"), {
        dates: H.dates, series: benchSeries.map((s) => ({ ...s, values: H[s.key] })),
        y: [0, 100], yTicks: [0, 25, 50, 75, 100], height: 240, refLines: [{ y: 50, label: "Neutral 50" }],
        fmt: (v) => fmtNum(v, 1), ariaLabel: "Composite index vs the NFCI converted to a 0 to 100 score",
      }));
    }
    const gap = comp !== null ? comp - BM.latest_score : null;
    document.getElementById("bench-note").textContent =
      (gap !== null && Math.abs(gap) >= 15
        ? `Today our index reads ${Math.abs(gap) >= 30 ? "much " : ""}${gap < 0 ? "more fearful" : "more confident"} than broad financial conditions. `
        : "Today our index and broad financial conditions roughly agree. ") +
      `The NFCI is weekly and is plotted from its publication date${BM.corr_live !== null && BM.corr_live !== undefined ? `; over the ${BM.corr_live_days} days shown, the two correlate ${fmtNum(BM.corr_live, 2)}` : ""}.`;
  }

  // ------------------------------------------------------------ indicators
  const STATUS = {
    stale: { cls: "warn", ico: "!", text: "Stale data" },
    "insufficient history": { cls: "warn", ico: "!", text: "Warming up" },
    "awaiting data": { cls: "crit", ico: "×", text: "Awaiting data" },
  };
  const statusChip = (s) => (STATUS[s] ? `<span class="status-chip ${STATUS[s].cls}"><span class="ico" aria-hidden="true">${STATUS[s].ico}</span>${STATUS[s].text}</span>` : "");

  function indicatorCard(ind) {
    const empty = ind.score === null;
    const body = empty
      ? `<div class="ind-empty">Not enough history for a full window yet.</div>`
      : `${meterHTML(ind.score, ind.name)}
         <div class="chart" data-mini="${ind.id}"></div>
         <div class="ind-stats"><span>Now <b>${esc(fmtVal(ind.value, ind.unit))}</b></span><span>MA <b>${esc(fmtVal(ind.moving_average, ind.unit))}</b></span><span>z <b>${fmtZ(ind.z)}</b></span><span title="Share of this indicator's past z-scores at or below today's">Pctile <b>${ind.percentile === null ? "n/a" : fmtNum(ind.percentile, 0) + "%"}</b></span></div>`;
    return `<article class="card ind-card" aria-labelledby="ind-${ind.id}">
      <div class="ind-top">
        <div><span class="chip">${ind.id}</span><div class="ind-name" id="ind-${ind.id}" style="margin-top:6px">${esc(ind.name)}</div></div>
        <div class="ind-score"><strong>${empty ? "--" : fmtNum(ind.score, 0)}</strong><span>${esc(ind.rating || "")}</span></div>
      </div>
      ${body}
      <div class="ind-meta"><span class="chip" title="${esc(ind.why)}">${esc(ind.direction)}</span>
        <span class="chip">${ind.window}-day MA</span>
        ${ind.method && ind.method !== "percentile" ? `<span class="status-chip warn" title="Fewer than ${D.method.pct_min} z-scores so far, so this score uses the normal curve until the percentile has enough history (${ind.history_obs} of ${D.method.pct_min})."><span class="ico" aria-hidden="true">!</span>Percentile warming up</span>` : ""}
        ${ind.last_observation ? `<span class="muted">Last obs ${fmtDate(ind.last_observation)}</span>` : ""}
        ${statusChip(ind.status)}</div>
    </article>`;
  }

  const cardsEl = document.getElementById("ind-cards");
  cardsEl.innerHTML = [DUR, CRED].map((dim) => {
    const list = D.indicators.filter((i) => i.dimension === dim);
    const d = dims[dim];
    return `<div class="dim-head"><h3>${esc(dim)}</h3><span class="muted">${d.score === null ? "" : fmtNum(d.score, 1) + " &middot; " + esc(d.rating)}</span></div>
      <div class="ind-grid">${list.map(indicatorCard).join("")}</div>`;
  }).join("");

  // mini charts: last ~1 year of the raw indicator with its current moving average as a reference line
  cardsEl.querySelectorAll("[data-mini]").forEach((el) => {
    const ind = D.indicators.find((i) => i.id === el.dataset.mini);
    const take = 252;
    const dates = ind.history.dates.slice(-take), vals = ind.history.values.slice(-take);
    charts.push(lineChart(el, {
      dates, series: [{ key: ind.id, name: ind.name, values: vals, color: "var(--series-1)" }],
      height: 96, compact: true, endLabels: false,
      refLines: ind.moving_average === null ? [] : [{ y: ind.moving_average, label: "MA" }],
      fmt: (v) => fmtVal(v, ind.unit),
      ariaLabel: `${ind.name}, last ${dates.length} observations, with its current moving average`,
    }));
  });

  // table view (every value reachable without hover)
  const rows = D.indicators.map((i) => `<tr>
      <td>${i.id}</td><td>${esc(i.name)}</td><td>${esc(i.dimension)}</td><td>${esc(i.direction)}</td>
      <td class="num">${esc(fmtVal(i.value, i.unit))}</td><td class="num">${esc(fmtVal(i.moving_average, i.unit))}</td>
      <td class="num">${i.std_of_deviation === null ? "n/a" : fmtNum(i.std_of_deviation, 2)}</td>
      <td class="num">${fmtZ(i.z)}</td><td class="num">${i.percentile === null ? "n/a" : fmtNum(i.percentile, 1) + "%"}</td><td class="num">${i.score === null ? "n/a" : fmtNum(i.score, 1)}</td>
      <td>${esc(i.rating || "n/a")}</td><td>${i.last_observation || "n/a"}</td><td>${esc(i.status)}${i.method && i.method !== "percentile" ? " (percentile warming up)" : ""}</td></tr>`).join("");
  document.getElementById("ind-table").innerHTML = `<table class="data">
    <caption class="sr-only">All indicator values and scores</caption>
    <thead><tr><th>ID</th><th>Indicator</th><th>Dimension</th><th>Direction</th><th class="num">Value</th><th class="num">Moving avg</th>
    <th class="num">Std dev of deviation</th><th class="num">z</th><th class="num">Percentile</th><th class="num">Score</th><th>Rating</th><th>Last obs</th><th>Status</th></tr></thead>
    <tbody>${rows}</tbody></table>`;

  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    const table = b.dataset.view === "table";
    document.getElementById("ind-cards").hidden = table;
    document.getElementById("ind-table").hidden = !table;
    document.querySelectorAll("[data-view]").forEach((x) => x.setAttribute("aria-pressed", x === b));
    if (!table) charts.forEach((c) => c.render());
  }));

  // ------------------------------------------------------------ sources table
  document.getElementById("sources").innerHTML = `<table class="data">
    <thead><tr><th>ID</th><th>Indicator</th><th>Calculation</th><th>Source</th><th>Window</th><th>Direction</th><th>Why it matters</th></tr></thead>
    <tbody>${D.indicators.map((i) => `<tr><td>${i.id}</td><td>${esc(i.name)}</td><td>${esc(i.calculation)}</td>
      <td>${esc(i.source)}<br><span class="muted">${esc(i.series)}</span></td><td>${i.window}</td><td>${esc(i.direction)}</td><td>${esc(i.why)}</td></tr>`).join("")}</tbody></table>`;
})();
