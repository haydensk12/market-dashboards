/* Nasdaq-100 DCF dashboard: top 3s, company search and the per-company model walkthrough. */
(function () {
  "use strict";
  const D = window.NDX_DCF;
  const $ = (id) => document.getElementById(id);
  const esc = MD.esc;
  MD.initThemeToggle(() => { if (current) renderCompany(current); });
  $("yr").textContent = new Date().getFullYear();

  const pct = (v, d = 1) => (v === null || v === undefined || !isFinite(v) ? "n/a" : `${(v * 100).toFixed(d)}%`);
  const spct = (v, d = 0) => (v === null || v === undefined || !isFinite(v) ? "n/a" : `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v * 100).toFixed(d)}%`);
  const money = (v, d = 2) => (v === null || v === undefined || !isFinite(v) ? "n/a" : `${v < 0 ? "\u2212" : ""}$${Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d })}`);
  const bn = (v) => {
    if (v === null || v === undefined || !isFinite(v)) return "n/a";
    const a = Math.abs(v), s = v < 0 ? "\u2212" : "";
    if (a >= 1000) return `${s}$${(a / 1000).toFixed(2)}tn`;
    if (a >= 10) return `${s}$${a.toFixed(1)}bn`;
    if (a >= 1) return `${s}$${a.toFixed(2)}bn`;
    return `${s}$${(a * 1000).toFixed(0)}m`;
  };
  const num = (v, d = 2) => (v === null || v === undefined || !isFinite(v) ? "n/a" : v.toFixed(d));
  const cls = (v) => (v > 0 ? "up" : v < 0 ? "down" : "");
  const confLabel = { high: "High", medium: "Medium", low: "Low", none: "Not modeled" };
  const confChip = (c) => `<span class="conf ${esc(c || "none")}">${esc(confLabel[c] || "n/a")}</span>`;

  if (!D) {
    $("under").innerHTML = $("over").innerHTML = '<p class="muted">Data unavailable.</p>';
    return;
  }
  const byT = Object.fromEntries(D.companies.map((c) => [c.ticker, c]));
  const P = D.params;

  // ------------------------------------------------------------------ header
  $("asof").textContent = `Prices as of ${MD.fmtDate(D.as_of, "long")}.`;
  $("head-chips").innerHTML = [
    `10-yr Treasury ${pct(P.rf, 2)}`, `Equity risk premium ${pct(P.erp, 2)}`, `${D.counts.modeled} of ${D.counts.total} modeled`,
  ].map((t) => `<span class="chip">${esc(t)}</span>`).join("");

  // ------------------------------------------------------------------ top 3s
  function picks(list, el, sign) {
    const maxAbs = Math.max(...list.map((t) => Math.abs(byT[t].upside)), 0.01);
    el.innerHTML = list.map((t, i) => {
      const c = byT[t];
      const w = Math.min(100, (Math.abs(c.upside) / maxAbs) * 100);
      return `<div class="pick" role="button" tabindex="0" data-t="${esc(t)}" aria-label="Open ${esc(c.company)} model">
        <span class="pick-rank">${i + 1}</span>
        <span><span class="pick-name">${esc(t)} &middot; ${esc(c.company)}</span></span>
        <span class="pick-up ${cls(c.upside)}">${spct(c.upside)}</span>
        <span class="pick-sub">Price ${money(c.price)} &rarr; DCF value ${money(c.value)} &middot; ${esc(c.industry)} ${confChip(c.confidence)}</span>
        <span class="pick-bar"><span style="width:${w}%;background:${sign > 0 ? "var(--conf-mark)" : "var(--fear-mark)"}"></span></span>
      </div>`;
    }).join("") || '<p class="muted">No company qualifies.</p>';
  }
  picks(D.ranking.under, $("under"), 1);
  picks(D.ranking.over, $("over"), -1);
  $("rank-note").textContent = `Ranked by upside (DCF value per share \u00f7 price \u2212 1) among ${D.ranking.n_ranked} companies with high or medium confidence. ` +
    `Low-confidence results (loss-makers, new listings, extreme outcomes) are listed below but not ranked. Click a company for its full model.`;
  document.addEventListener("click", (e) => {
    const p = e.target.closest("[data-t]");
    if (p) select(p.dataset.t, true);
  });
  document.addEventListener("keydown", (e) => {
    const p = e.target.closest && e.target.closest(".pick[data-t], tr[data-t]");
    if (p && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); select(p.dataset.t, true); }
  });

  // ------------------------------------------------------------------ table of all companies
  let sortKey = "upside", sortDir = -1;
  const cols = [
    { k: "ticker", h: "Ticker" }, { k: "company", h: "Company" }, { k: "industry", h: "Industry" },
    { k: "price", h: "Price", num: true, f: (c) => money(c.price) }, { k: "value", h: "DCF value", num: true, f: (c) => money(c.value) },
    { k: "upside", h: "Upside", num: true, f: (c) => `<span class="${cls(c.upside)}">${spct(c.upside)}</span>` },
    { k: "implied_growth", h: "Price implies growth", num: true, f: (c) => pct(c.implied_growth) },
    { k: "g1", h: "Model growth", num: true, f: (c) => pct(c.g1) }, { k: "wacc", h: "WACC", num: true, f: (c) => pct(c.wacc) },
    { k: "market_cap_bn", h: "Market cap", num: true, f: (c) => bn(c.market_cap_bn) },
    { k: "confidence", h: "Confidence", f: (c) => confChip(c.confidence) },
  ];
  const confRank = { high: 3, medium: 2, low: 1, none: 0 };
  function renderTable() {
    const rows = [...D.companies].sort((a, b) => {
      let x = a[sortKey], y = b[sortKey];
      if (sortKey === "confidence") { x = confRank[x]; y = confRank[y]; }
      if (x === null || x === undefined) return 1;
      if (y === null || y === undefined) return -1;
      return (typeof x === "string" ? x.localeCompare(y) : x - y) * sortDir;
    });
    let h = '<table class="data"><thead><tr>' + cols.map((c) =>
      `<th class="sortable${c.num ? " num" : ""}" data-k="${c.k}" aria-sort="${sortKey === c.k ? (sortDir > 0 ? "ascending" : "descending") : "none"}">${esc(c.h)}${sortKey === c.k ? (sortDir > 0 ? " \u25b2" : " \u25bc") : ""}</th>`).join("") + "</tr></thead><tbody>";
    for (const r of rows) {
      const ok = r.value !== null && r.value !== undefined;
      h += `<tr class="${ok ? "click" : "sub"}" ${ok ? `data-t="${esc(r.alias_of || r.ticker)}" tabindex="0"` : ""}>` + cols.map((c) =>
        `<td class="${c.num ? "num" : ""}">${c.f ? c.f(r) : esc(r[c.k] || "")}</td>`).join("") + "</tr>";
    }
    $("all-table").innerHTML = h + "</tbody></table>";
    $("all-table").querySelectorAll("th.sortable").forEach((th) => th.addEventListener("click", () => {
      const k = th.dataset.k;
      if (sortKey === k) sortDir = -sortDir; else { sortKey = k; sortDir = ["ticker", "company", "industry"].includes(k) ? 1 : -1; }
      renderTable();
    }));
  }
  renderTable();
  $("count-note").textContent = `${D.counts.modeled} companies modeled (${D.counts.high} high, ${D.counts.medium} medium, ${D.counts.low} low confidence)`;

  // ------------------------------------------------------------------ search combobox
  const input = $("search"), list = $("search-list");
  let opts = [], active = -1;
  const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  function filter(q) {
    q = norm(q.trim());
    const all = D.companies.filter((c) => c.value !== null && c.value !== undefined);
    if (!q) return all.sort((a, b) => a.ticker.localeCompare(b.ticker));
    const score = (c) => {
      const t = norm(c.ticker), n = norm(c.company);
      if (t === q) return 0;
      if (t.startsWith(q)) return 1;
      if (n.startsWith(q)) return 2;
      if (n.split(/\s+/).some((w) => w.startsWith(q))) return 3;
      if (n.includes(q) || norm(c.industry).includes(q)) return 4;
      return 9;
    };
    return all.map((c) => [score(c), c]).filter(([s]) => s < 9).sort((a, b) => a[0] - b[0] || a[1].ticker.localeCompare(b[1].ticker)).map(([, c]) => c);
  }
  function openList() {
    opts = filter(input.value).slice(0, 60);
    active = opts.length ? 0 : -1;
    list.innerHTML = opts.map((c, i) => `<li role="option" id="opt-${i}" data-i="${i}" aria-selected="${i === active}">
      <span><span class="t">${esc(c.ticker)}</span> ${esc(c.company)}</span><span class="r ${cls(c.upside)}">${spct(c.upside)}</span></li>`).join("") ||
      '<li class="muted" aria-disabled="true">No match among modeled companies</li>';
    list.hidden = false; input.setAttribute("aria-expanded", "true");
    input.setAttribute("aria-activedescendant", active >= 0 ? `opt-${active}` : "");
  }
  function closeList() { list.hidden = true; input.setAttribute("aria-expanded", "false"); }
  function move(d) {
    if (!opts.length) return;
    active = (active + d + opts.length) % opts.length;
    list.querySelectorAll("li").forEach((li, i) => li.setAttribute("aria-selected", i === active));
    const el = $(`opt-${active}`); if (el) el.scrollIntoView({ block: "nearest" });
    input.setAttribute("aria-activedescendant", `opt-${active}`);
  }
  input.addEventListener("input", openList);
  input.addEventListener("focus", openList);
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); list.hidden ? openList() : move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter") { e.preventDefault(); if (active >= 0 && opts[active]) choose(opts[active]); }
    else if (e.key === "Escape") closeList();
  });
  list.addEventListener("mousedown", (e) => {
    const li = e.target.closest("li[data-i]");
    if (li) { e.preventDefault(); choose(opts[+li.dataset.i]); }
  });
  input.addEventListener("blur", () => setTimeout(closeList, 120));
  function choose(c) { input.value = `${c.ticker} \u00b7 ${c.company}`; closeList(); select(c.alias_of || c.ticker, true); }

  // ------------------------------------------------------------------ company walkthrough
  const cache = {};
  let current = null;
  async function select(t, scroll) {
    const s = byT[t];
    if (!s || s.value === null || s.value === undefined) return;
    if (s.alias_of) t = s.alias_of;
    history.replaceState(null, "", `#${t}`);
    const sec = $("company");
    sec.hidden = false;
    if (!cache[t]) {
      sec.innerHTML = `<div class="card loading">Loading ${esc(t)} model\u2026</div>`;
      try {
        const r = await fetch(`../data/dcf/${encodeURIComponent(t)}.json?v=${encodeURIComponent(D.generated_at || D.as_of)}`);
        if (!r.ok) throw new Error(r.status);
        cache[t] = await r.json();
      } catch (e) {
        sec.innerHTML = `<div class="card">Could not load the ${esc(t)} model (${esc(e.message)}).</div>`;
        return;
      }
    }
    current = cache[t];
    renderCompany(current);
    if (scroll) sec.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderCompany(c) {
    const i = c.inputs, sec = $("company");
    const proj = c.projection, last = proj[proj.length - 1];
    const tvShare = c.terminal.pv_tv / (c.pv_sum_bn + c.terminal.pv_tv);
    const yr = (n) => `Y${n}`;
    const rep10k = (c.reports || []).find((r) => /^(10-K|20-F|40-F)/.test(r.form));
    const rep10q = (c.reports || []).find((r) => /^10-Q/.test(r.form));
    const prof = c.profile || {};

    let h = "";
    // ---- header card
    h += `<div class="card">
      <div class="co-head">
        <div>
          <p class="eyebrow">${esc(c.industry)}${c.icb ? ` &middot; ${esc(c.icb)}` : ""}</p>
          <h2>${esc(c.company)} <span class="muted" style="font-weight:500">${esc(c.ticker)}</span></h2>
        </div>
        <div>${confChip(c.confidence)} <span class="muted" style="font-size:13px">confidence</span></div>
      </div>
      <div class="co-kpis">
        <div class="kpi"><div class="k">DCF value / share</div><div class="v">${money(c.value)}</div><div class="s">Base case</div></div>
        <div class="kpi"><div class="k">Share price</div><div class="v">${money(c.price)}</div><div class="s">${esc(MD.fmtDate(c.price_date, "long"))}</div></div>
        <div class="kpi"><div class="k">Upside / downside</div><div class="v ${cls(c.upside)}">${spct(c.upside)}</div><div class="s">${c.upside > 0 ? "Undervalued by the model" : "Overvalued by the model"}</div></div>
        <div class="kpi"><div class="k">Price implies</div><div class="v">${pct(c.implied_growth)}</div><div class="s">revenue growth for ${i.high_years} yrs (model: ${pct(i.g1)})</div></div>
      </div>
      ${c.flags && c.flags.length ? `<ul class="flags">${c.flags.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}
    </div>`;

    // ---- price vs DCF value, 5 years
    const vh = valueSeries(c);
    h += `<div class="card section"><div class="card-head"><h3>Share price vs DCF value, last 5 years</h3><span class="muted" style="font-size:13px">Weekly; the DCF value updates on each earnings report</span></div>
      ${vh ? `<div class="spread-stats">${vh.stats}</div>
      <div class="legend" style="margin-bottom:8px"><span class="key"><span class="line-key" style="background:var(--text-primary)"></span>Share price</span><span class="key"><span class="line-key" style="background:var(--conf-mark)"></span>DCF value per share</span></div>
      <div class="chart" id="vh-chart"></div>
      <p class="note">Each point on the DCF line is the same model re-run with what was known when that report came out: that period's financials (as later reported), the 10-year Treasury yield and Damodaran's implied equity risk premium on the filing date, and the share price then (for the debt and equity weights). Industry data and assumptions are today's, and workbook overrides apply only to today's value. Share counts are adjusted for stock splits.${vh.offScale ? ` ${vh.offScale} weeks with a DCF value above ${money(vh.cap, 0)} (5\u00d7 the highest price) are off the chart; these come mostly from 2021-22, when 10-year yields near 1.5% gave very low discount rates.` : ""}${vh.skipped ? " Some periods are left out where the filings' share count could not be reconciled." : ""}</p>`
      : `<p class="muted">Not enough reporting history yet for a 5-year comparison (${c.value_history && c.value_history.length ? "only the current report" : "no past reports"}).</p>`}
    </div>`;

    // ---- model map
    const step = (title, big, text, extra = "") => `<div class="step ${extra}"><h4>${title}</h4><div class="big">${big}</div><p>${text}</p></div>`;
    h += `<div class="card section"><div class="card-head"><h3>DCF model map</h3><span class="muted" style="font-size:13px">Follow the steps from revenue to value per share. Money in USD.</span></div>
      <div class="map">
        ${step("Revenue today", bn(i.rev0_bn), `Last 12 months to ${esc(MD.fmtDate(c.base_period, "long"))}, from SEC filings.`)}
        ${step("Revenue growth", `${pct(i.g1)} \u2192 ${pct(i.gT)}`, `${pct(i.g1)} a year for ${i.high_years} years, fading to ${pct(i.gT)} by year ${i.years}. Year-${i.years} revenue: ${bn(last.revenue)}.`)}
        ${step("Operating margin", `${pct(i.m_start ?? i.m0)} \u2192 ${pct(i.mT)}`, `${i.m_start !== undefined && i.m_start !== i.m0 ? "Normalised starting margin (last 12 months: " + pct(i.m0) + ")" : "Today's margin"} moves to the target by year ${i.years}. Year-${i.years} operating income: ${bn(last.ebit)}.`)}
        ${step("Taxes", `${pct(i.tax_eff)} \u2192 ${pct(i.tax_marg)}`, `Effective rate today, marginal rate by year ${i.years}. Year-${i.years} after-tax operating income: ${bn(last.nopat)}.`)}
        ${step("Reinvestment", `$${num(i.s2c)} / $1`, `Revenue added per $1 of new capital. Year-1 reinvestment: ${bn(proj[0].reinvestment)}.`)}
        ${step("Free cash flow", `${bn(proj[0].fcff)} \u2192 ${bn(last.fcff)}`, `After-tax operating income minus reinvestment, year 1 to year ${i.years}.`)}
        ${step("Discount rate (WACC)", `${pct(i.wacc)} \u2192 ${pct(i.wacc_st)}`, `Cost of equity ${pct(i.ke)}, after-tax cost of debt ${pct(i.kd_at)}, debt ${pct(i.wd, 0)} of capital. Drifts to the mature rate in years ${i.high_years + 1}-${i.years}.`)}
        ${step("Present value of cash flows", bn(c.pv_sum_bn), `Years 1-${i.years}, each discounted back at the cumulative WACC.`)}
        ${step("Terminal value", bn(c.terminal.pv_tv), `Value of all cash flows after year ${i.years} (${bn(c.terminal.tv)} in year ${i.years}), growing ${pct(i.gT)} forever; discounted to today. ${pct(tvShare, 0)} of the total.`)}
        ${step("Enterprise value", bn(c.ev_bn), "Value of the operating business: present value of cash flows + terminal value.")}
        ${step("Equity value", bn(c.equity_bn), `Enterprise value \u2212 debt ${bn(i.debt_bn)} \u2212 minority interests ${bn(i.minority_bn)} + cash ${bn(i.cash_bn)}.`)}
        ${step("Value per share", money(c.value), `Equity value \u00f7 ${num(i.shares_m / 1000, 3)}bn shares. Price ${money(c.price)}: ${spct(c.upside)}.`, "result")}
      </div></div>`;

    // ---- cost of capital + assumptions
    const row = (k, v, note = "") => `<tr><td>${k}</td><td class="num"><b>${v}</b></td><td class="muted" style="font-size:12px">${note}</td></tr>`;
    h += `<div class="section two-col">
      <div class="card"><h3 style="margin-top:0">Cost of capital</h3>
        <table class="data build"><tbody>
          ${row("Risk-free rate", pct(i.rf, 2), "10-year Treasury yield (FRED)")}
          ${row("Industry unlevered beta", num(i.beta_u), `${esc(c.industry)}, Damodaran (cash-adjusted)`)}
          ${row("Debt / equity (market)", num(i.de), `Debt ${bn(i.debt_bn)} \u00f7 market cap ${bn(c.market_cap_bn)}`)}
          ${row("Levered beta", num(i.beta), `\u03b2U \u00d7 (1 + (1 \u2212 ${pct(i.tax_marg, 0)}) \u00d7 D/E)${i.beta_reg !== null ? `; 2-yr weekly regression beta: ${num(i.beta_reg)}` : ""}`)}
          ${row("Equity risk premium", pct(i.erp, 2), "Damodaran implied ERP, S&P 500")}
          ${i.crp ? row("Country risk premium", pct(i.crp, 2), `${esc(i.country)} vs the U.S. (Damodaran)`) : ""}
          ${row("<b>Cost of equity</b>", pct(i.ke, 2), "Risk-free + beta \u00d7 ERP" + (i.crp ? " + country premium" : ""))}
          ${row("Interest coverage", i.coverage === null ? "no debt cost" : `${num(i.coverage, 1)}x`, `Operating income \u00f7 interest expense ${bn(i.interest_bn)}`)}
          ${row("Synthetic rating", esc(i.rating), `Default spread ${pct(i.spread, 2)}`)}
          ${row("Pre-tax cost of debt", pct(i.kd, 2), "Risk-free + default spread")}
          ${row("After-tax cost of debt", pct(i.kd_at, 2), `\u00d7 (1 \u2212 ${pct(i.tax_marg, 0)})`)}
          ${row("Weights", `${pct(i.we, 0)} / ${pct(i.wd, 0)}`, "Equity / debt, market equity and book debt")}
          <tr class="total"><td>WACC (years 1-${i.high_years})</td><td class="num">${pct(i.wacc, 2)}</td><td class="muted" style="font-size:12px">Mature WACC ${pct(i.wacc_st, 2)} (beta ${num(i.beta_st)})</td></tr>
        </tbody></table>
        <div class="eq">WACC = ${pct(i.we, 1)} \u00d7 ${pct(i.ke, 2)} + ${pct(i.wd, 1)} \u00d7 ${pct(i.kd_at, 2)} = ${pct(i.wacc, 2)}</div>
      </div>
      <div class="card"><h3 style="margin-top:0">Core assumptions</h3>
        <table class="data build"><tbody>
          <tr class="sub"><td colspan="3"><b>Revenue growth, years 1-${i.high_years}</b></td></tr>
          ${row("Last 12 months", pct(i.g_recent), `weight ${pct(P.w_recent, 0)}`)}
          ${row(`${i.g_hist_years}-year average`, pct(i.g_hist), `weight ${pct(P.w_hist, 0)}`)}
          ${row("Industry consensus, next 5 yrs", pct(i.g_ind), `weight ${pct(P.w_ind, 0)} (Damodaran)`)}
          ${row("Used", pct(i.g1), `Blend ${pct(i.g_blend)}, kept within ${pct(P.g_floor, 0)} to ${pct(P.g_ceiling, 0)}`)}
          ${row("Terminal growth", pct(i.gT), `Lower of the Treasury yield and ${pct(P.g_cap, 0)}`)}
          <tr class="sub"><td colspan="3"><b>Operating margin</b></td></tr>
          ${row("Today", pct(i.m0))}
          ${row("Company, median of last 3 fiscal years", pct(i.m_hist))}
          ${row("Industry", pct(i.m_ind), esc(c.industry))}
          ${row("Target (year " + i.years + ")", pct(i.mT), `${pct(P.w_margin, 0)} company, ${pct(1 - P.w_margin, 0)} industry`)}
          <tr class="sub"><td colspan="3"><b>Reinvestment and returns</b></td></tr>
          ${row("Sales-to-capital", num(i.s2c), `Company ${num(i.s2c_co)}, industry ${num(i.s2c_ind)}`)}
          ${row("Return on capital today", pct(i.roic_now), "After-tax operating income \u00f7 (equity + debt \u2212 cash)")}
          ${row("Terminal return on capital", pct(i.roic_T), `Industry ${pct(i.roic_ind)}, kept between the mature WACC and ${pct(P.roic_cap, 0)}`)}
          ${row("Effective tax rate", pct(i.tax_eff), "3-year average")}
        </tbody></table>
      </div>
    </div>`;

    // ---- projection table
    const prow = (label, key, f, cl = "") => `<tr class="${cl}"><td>${label}</td><td class="num">${key === "revenue" ? bn(i.rev0_bn) : key === "margin" ? pct(i.m0) : key === "ebit" ? bn(i.ebit0_bn) : ""}</td>` +
      proj.map((p) => `<td class="num">${f(p[key])}</td>`).join("") + `<td class="num">${f(c.terminal[key === "reinvestment" ? "_" : key] ?? termVal(key))}</td></tr>`;
    const termVal = (key) => ({ growth: i.gT, margin: i.mT, tax_rate: i.tax_marg, wacc: i.wacc_st }[key] ?? null);
    const b = (v) => (v === null || v === undefined ? "" : bn(v));
    const p1 = (v) => (v === null || v === undefined ? "" : pct(v));
    h += `<div class="card section"><div class="card-head"><h3>10-year projection</h3><span class="muted" style="font-size:13px">USD; terminal column is year ${i.years + 1}</span></div>
      <div class="table-scroll"><table class="data proj"><thead><tr><th></th><th class="num">Today</th>${proj.map((p) => `<th class="num">${yr(p.year)}</th>`).join("")}<th class="num">Terminal</th></tr></thead><tbody>
      ${prow("Revenue growth", "growth", p1)}
      ${prow("Revenue", "revenue", b)}
      ${prow("Operating margin", "margin", p1)}
      ${prow("Operating income (EBIT)", "ebit", b)}
      ${prow("Tax rate", "tax_rate", p1)}
      ${prow("After-tax operating income", "nopat", b)}
      <tr><td>\u2212 Reinvestment</td><td></td>${proj.map((p) => `<td class="num">${b(p.reinvestment)}</td>`).join("")}<td class="num">${pct(c.terminal.reinvestment_rate)} of income</td></tr>
      <tr class="total"><td>Free cash flow (FCFF)</td><td></td>${proj.map((p) => `<td class="num">${b(p.fcff)}</td>`).join("")}<td class="num">${b(c.terminal.fcff)}</td></tr>
      ${prow("Discount rate (WACC)", "wacc", p1)}
      <tr><td>Discount factor</td><td></td>${proj.map((p) => `<td class="num">${num(p.discount, 3)}</td>`).join("")}<td></td></tr>
      <tr><td>Present value</td><td></td>${proj.map((p) => `<td class="num">${b(p.pv)}</td>`).join("")}<td class="num">TV ${b(c.terminal.tv)}</td></tr>
      </tbody></table></div>
      <div class="eq">Terminal value = FCFF<sub>${i.years + 1}</sub> \u00f7 (WACC \u2212 g) = ${bn(c.terminal.fcff)} \u00f7 (${pct(i.wacc_st, 2)} \u2212 ${pct(i.gT, 2)}) = ${bn(c.terminal.tv)}; reinvestment rate = g \u00f7 ROIC = ${pct(i.gT, 1)} \u00f7 ${pct(i.roic_T, 1)}</div>
    </div>`;

    // ---- bridge + sensitivity + scenarios
    const sens = c.sensitivity;
    let st = `<table class="data sens"><thead><tr><th>WACC shift \u2193 / terminal growth \u2192</th>${sens.g_shift.map((g) => `<th class="num">${pct(i.gT + g, 2)}</th>`).join("")}</tr></thead><tbody>`;
    sens.values.forEach((line, r) => {
      st += `<tr><td>${sens.wacc_shift[r] === 0 ? "Base" : spct(sens.wacc_shift[r], 1).replace("%", " pts")} (${pct(i.wacc + sens.wacc_shift[r], 1)})</td>` + line.map((v, k) => {
        const base = sens.wacc_shift[r] === 0 && sens.g_shift[k] === 0;
        const up = v === null ? null : v / c.price - 1;
        const bg = up === null ? "" : `background:color-mix(in srgb, ${up > 0 ? "var(--conf-mark)" : "var(--fear-mark)"} ${Math.min(45, Math.abs(up) * 60).toFixed(0)}%, transparent)`;
        return `<td class="num ${base ? "base" : ""}" style="${bg}" title="${up === null ? "" : spct(up) + " vs price"}">${v === null ? "n/a" : money(v)}</td>`;
      }).join("") + "</tr>";
    });
    st += "</tbody></table>";
    const sc = c.scenarios || {};
    const tvColor = "var(--conf-soft)", pvColor = "var(--conf-strong)";
    h += `<div class="section two-col">
      <div class="card"><h3 style="margin-top:0">From enterprise value to value per share</h3>
        <table class="data"><tbody>
          <tr><td>Present value of cash flows, years 1-${i.years}</td><td class="num">${bn(c.pv_sum_bn)}</td></tr>
          <tr><td>+ Present value of terminal value</td><td class="num">${bn(c.terminal.pv_tv)}</td></tr>
          <tr class="total"><td>Enterprise value</td><td class="num">${bn(c.ev_bn)}</td></tr>
          <tr><td>\u2212 Debt (financial debt ${bn(i.debt_fin_bn)} + leases ${bn(i.fin_lease_bn)})</td><td class="num">${bn(-i.debt_bn)}</td></tr>
          <tr><td>\u2212 Minority interests</td><td class="num">${bn(-i.minority_bn)}</td></tr>
          <tr><td>+ Cash and short-term investments</td><td class="num">${bn(i.cash_bn)}</td></tr>
          <tr class="total"><td>Equity value</td><td class="num">${bn(c.equity_bn)}</td></tr>
          <tr><td>\u00f7 Diluted shares${i.adr && i.adr !== 1 ? ` (in ADS; 1 ADS = ${i.adr} shares)` : ""}</td><td class="num">${num(i.shares_m / 1000, 3)}bn</td></tr>
          <tr class="total"><td>Value per share</td><td class="num">${money(c.value)}</td></tr>
        </tbody></table>
        <div class="tv-split" aria-hidden="true"><span style="width:${Math.max(0, (1 - tvShare) * 100)}%;background:${pvColor}"></span><span style="width:${Math.max(0, tvShare * 100)}%;background:${tvColor}"></span></div>
        <div class="legend"><span class="key"><span class="line-key" style="background:${pvColor};height:8px;width:12px"></span>Years 1-${i.years}: ${pct(1 - tvShare, 0)}</span><span class="key"><span class="line-key" style="background:${tvColor};height:8px;width:12px"></span>Terminal value: ${pct(tvShare, 0)}</span></div>
        <p class="note">Balance sheet as of ${esc(MD.fmtDate(i.balance_date, "long"))}. ${esc(i.shares_src || "")}.${i.op_lease_bn ? ` Operating leases of ${bn(i.op_lease_bn)} are not counted as debt.` : ""}</p>
      </div>
      <div class="card"><h3 style="margin-top:0">How sensitive is the answer?</h3>
        <div class="scen">
          <div><div class="dim-label muted" style="font-size:12px">Bear</div><div class="v">${money(sc.bear)}</div><div class="muted" style="font-size:12px">Growth \u00d70.5, margin \u00d70.8</div></div>
          <div><div class="muted" style="font-size:12px">Base</div><div class="v">${money(c.value)}</div><div class="muted" style="font-size:12px">As modeled</div></div>
          <div><div class="muted" style="font-size:12px">Bull</div><div class="v">${money(sc.bull)}</div><div class="muted" style="font-size:12px">Growth \u00d71.5, margin \u00d71.2</div></div>
          <div><div class="muted" style="font-size:12px">Price</div><div class="v">${money(c.price)}</div><div class="muted" style="font-size:12px">Implies ${pct(c.implied_growth)} growth</div></div>
        </div>
        <h4 style="margin:18px 0 6px">Value per share by WACC and terminal growth</h4>
        <div class="table-scroll">${st}</div>
        <p class="note">Shading compares each value with today's price (blue above, red below). Reverse DCF: holding every other assumption, the price is justified by ${pct(c.implied_growth)} revenue growth a year for ${i.high_years} years.</p>
      </div>
    </div>`;

    // ---- history
    h += `<div class="card section"><div class="card-head"><h3>Financial history</h3><span class="muted" style="font-size:13px">Fiscal years and last 12 months, USD billions, from SEC filings</span></div>
      <h4 style="margin:0 0 6px">Revenue and operating margin</h4><div class="chart bars" id="hist-bars" style="max-width:760px"></div>
      <div class="table-scroll" style="margin-top:14px">${histTable(c.history)}</div>
      <p class="note">*Before amortisation of acquired intangibles, which is non-cash; the model counts acquisitions as reinvestment instead. Operating margin uses the same figure.</p>
    </div>`;

    // ---- company + industry
    const ind = c.industry_data || {};
    const irow = (k, co, idv, f) => `<tr><td>${k}</td><td class="num">${f(co)}</td><td class="num">${f(idv)}</td></tr>`;
    h += `<div class="section two-col">
      <div class="card about"><h3 style="margin-top:0">About the company</h3>
        ${c.about && c.about.text ? `<p>${esc(c.about.text)}</p><p class="note">Summary: <a href="${esc(c.about.url)}" target="_blank" rel="noopener">Wikipedia</a></p>` : ""}
        <table class="data"><tbody>
          ${prof.name ? `<tr><td>SEC registrant</td><td>${esc(prof.name)}</td></tr>` : ""}
          ${prof.sic_desc ? `<tr><td>SEC industry (SIC ${esc(prof.sic)})</td><td>${esc(prof.sic_desc)}</td></tr>` : ""}
          ${prof.city ? `<tr><td>Headquarters</td><td>${esc(prof.city)}${prof.region ? ", " + esc(prof.region) : ""}</td></tr>` : ""}
          ${prof.state_inc ? `<tr><td>Incorporated</td><td>${esc(prof.state_inc)}</td></tr>` : ""}
          ${prof.fiscal_year_end ? `<tr><td>Fiscal year ends</td><td>${esc(fye(prof.fiscal_year_end))}</td></tr>` : ""}
          ${c.currency && c.currency !== "USD" ? `<tr><td>Reporting currency</td><td>${esc(c.currency)}</td></tr>` : ""}
          <tr><td>Market cap</td><td>${bn(c.market_cap_bn)}</td></tr>
          <tr><td>Latest filings</td><td>${[rep10k, rep10q].filter(Boolean).map((r) => `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.form)} (${esc(MD.fmtDate(r.period || r.filed, "long"))})</a>`).join(" &middot; ") || "n/a"}</td></tr>
        </tbody></table>
      </div>
      <div class="card"><h3 style="margin-top:0">Company vs industry</h3>
        <p class="muted" style="font-size:13px;margin-top:0">${esc(c.industry)}: ${ind.n_firms ? ind.n_firms.toFixed(0) : "n/a"} U.S. companies (Damodaran, January update).</p>
        <table class="data"><thead><tr><th></th><th class="num">${esc(c.ticker)}</th><th class="num">Industry</th></tr></thead><tbody>
          ${irow("Operating margin", i.m0, ind.op_margin, pct)}
          ${irow("Revenue growth (company: last 12 months; industry: next 5 yrs)", i.g_recent, ind.rev_growth_next5, pct)}
          ${irow("Revenue growth, past (company 3 yrs; industry 5 yrs)", i.g_hist, ind.rev_cagr_5y, pct)}
          ${irow("Unlevered beta (company: industry value used)", i.beta_u, ind.beta_unlevered_cash, (v) => num(v))}
          ${irow("Debt / equity", i.de, ind.de_ratio, (v) => num(v))}
          ${irow("Sales / invested capital", i.s2c_co, ind.sales_to_capital, (v) => num(v))}
          ${irow("Return on capital", i.roic_now, ind.roc, pct)}
          ${irow("Cost of capital", i.wacc, ind.cost_of_capital, pct)}
          ${irow("R&D / revenue", (c.ttm_extra || {}).rnd_pct, ind.rd_sales, pct)}
          ${irow("Stock-based pay / revenue", (c.ttm_extra || {}).sbc_pct, ind.sbc_sales, pct)}
        </tbody></table>
      </div>
    </div>`;

    // ---- outlook
    h += `<div class="card section"><h3 style="margin-top:0">Outlook</h3>
      <ul class="outlook">${(c.outlook || []).map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
      <p class="note">Generated from the model and the filings. For management's own view of the business, risks and guidance, read the MD&amp;A section of the ${rep10k ? `<a href="${esc(rep10k.url)}" target="_blank" rel="noopener">latest ${esc(rep10k.form)}</a>` : "latest annual report"}${rep10q ? ` and <a href="${esc(rep10q.url)}" target="_blank" rel="noopener">latest 10-Q</a>` : ""}.</p>
    </div>`;

    sec.innerHTML = h;
    drawBars($("hist-bars"), c.history);
    if (vh) {
      MD.lineChart($("vh-chart"), {
        dates: vh.dates, height: 300,
        series: [
          { name: "Share price", short: "Price", color: "var(--text-primary)", values: vh.price },
          { name: "DCF value", short: "DCF", color: "var(--conf-mark)", values: vh.value },
        ],
        y: vh.yRange, fmt: (v) => money(v), tickFmt: (v) => (v < 0 ? `−$${-v}` : `$${v}`),
        ariaLabel: `${c.ticker} weekly share price and DCF value per share over the last 5 years`,
      });
    }
  }

  // weekly price and step-wise DCF value (each value holds from its report's filing date until the next)
  function valueSeries(c) {
    const ph = c.price_history, pts = (c.value_history || []).filter((p) => p.value !== null && p.value !== undefined);
    if (!ph || ph.dates.length < 2 || pts.length < 2) return null;
    const dates = ph.dates, value = [];
    let k = -1;
    for (const d of dates) {
      while (k + 1 < pts.length && pts[k + 1].from <= d) k++;
      value.push(k >= 0 ? pts[k].value : null);
    }
    const last = value.length - 1;
    value[last] = c.value;   // end on today's model
    // values far above anything the stock traded at (e.g. 2021, when near-zero rates gave tiny discount rates)
    // would flatten the chart: take them off the scale and say so
    const cap = 5 * Math.max(...ph.close.filter((v) => v !== null));
    const offScale = value.filter((v) => v !== null && Math.abs(v) > cap).length;
    for (let i = 0; i < value.length; i++) if (value[i] !== null && Math.abs(value[i]) > cap) value[i] = null;
    const both = dates.map((_, i) => [ph.close[i], value[i]]).filter(([p, v]) => p !== null && v !== null);
    if (both.length < 10) return null;
    const above = both.filter(([p, v]) => p > v).length / both.length;
    const gaps = both.map(([p, v]) => v / p - 1).sort((a, b) => a - b);
    const med = gaps[Math.floor(gaps.length / 2)];
    const first = both[0];
    const stat = (v, s) => `<div><div class="v">${v}</div><div class="s">${s}</div></div>`;
    const stats = stat(pct(above, 0), "of weeks the share price was above the DCF value") +
      stat(spct(med), "typical gap (median, DCF value vs price)") +
      stat(spct(c.upside), `gap today (${spct(first[1] / first[0] - 1)} at the start of the chart)`);
    // flag dropped periods: quarterly reporters should have about one point every 91 days
    const span = (Date.parse(dates[last]) - Date.parse(pts[0].from)) / 864e5;
    const annual = (c.flags || []).some((f) => f.startsWith("Annual figures only"));
    const expected = annual ? span / 365 : span / 91;
    const allv = both.flat();
    const lo = Math.min(0, ...allv), hi = Math.max(...allv);
    const yRange = [lo < 0 ? lo - (hi - lo) * 0.05 : 0, hi + (hi - lo) * 0.08];
    return { dates, price: ph.close, value, stats, yRange, offScale, cap, skipped: pts.length < expected * 0.8 };
  }

  function fye(s) {
    const m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    return s && s.length === 4 ? `${m[+s.slice(0, 2) - 1]} ${+s.slice(2)}` : s;
  }

  function histTable(hist) {
    if (!hist || !hist.length) return "";
    const rows = [["Revenue", "revenue", "b"], ["Revenue growth", "growth", "p"], ["Gross profit", "gross_profit", "b"], ["Operating income*", "ebit", "b"], ["Amortisation of acquired intangibles", "amort", "b"],
      ["Operating margin", "margin", "p"], ["Net income", "net_income", "b"], ["R&D", "rnd", "b"], ["Stock-based pay", "sbc", "b"],
      ["Depreciation & amortisation", "da", "b"], ["Operating cash flow", "ocf", "b"], ["Capital expenditure", "capex", "b"], ["Free cash flow (OCF \u2212 capex)", "fcf", "b"],
      ["Buybacks", "buybacks", "b"], ["Dividends", "dividends", "b"]];
    const f = (v, t) => (v === null || v === undefined ? "" : t === "p" ? pct(v) : v.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 }));
    return `<table class="data hist"><thead><tr><th>USD billions</th>${hist.map((x) => `<th class="num">${esc(x.period)}</th>`).join("")}</tr></thead><tbody>` +
      rows.filter(([, k]) => hist.some((x) => x[k] !== null && x[k] !== undefined)).map(([l, k, t]) =>
        `<tr><td>${l}</td>${hist.map((x) => `<td class="num">${f(x[k], t)}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
  }

  // revenue bars + operating-margin line (separate panels: one axis each)
  function drawBars(el, hist) {
    const data = (hist || []).filter((x) => x.revenue !== null && x.revenue !== undefined);
    if (!data.length) { el.innerHTML = '<p class="muted">No history.</p>'; return; }
    const W = Math.max(el.clientWidth, 260), H1 = 150, H2 = 80, gap = 18, m = { l: 46, r: 8, t: 10, b: 22 };
    const pw = W - m.l - m.r, n = data.length, bw = Math.min(46, (pw / n) * 0.62);
    const maxR = Math.max(...data.map((d) => d.revenue)) * 1.08;
    const xs = (k) => m.l + (pw / n) * (k + 0.5);
    let s = `<svg viewBox="0 0 ${W} ${H1 + H2 + gap + m.b}" role="img" aria-label="Revenue by fiscal year with operating margin below">`;
    const ticks = niceTicks(0, maxR);
    for (const t of ticks) {
      const y = m.t + (H1 - m.t) * (1 - t / maxR);
      if (t > maxR) continue;
      s += `<line x1="${m.l}" x2="${W - m.r}" y1="${y}" y2="${y}" stroke="var(--grid)"/><text x="${m.l - 6}" y="${y + 4}" text-anchor="end">${t >= 1000 ? (t / 1000).toFixed(1) + "tn" : t}</text>`;
    }
    data.forEach((d, k) => {
      const y = m.t + (H1 - m.t) * (1 - d.revenue / maxR), x = xs(k) - bw / 2, hgt = H1 - y;
      const ttm = d.period.startsWith("TTM");
      s += `<path d="M${x},${H1} V${y + 4} q0,-4 4,-4 h${bw - 8} q4,0 4,4 V${H1} Z" fill="${ttm ? "var(--conf-soft)" : "var(--conf-mark)"}"><title>${esc(d.period)}: revenue $${d.revenue.toFixed(1)}bn</title></path>`;
      s += `<text x="${xs(k)}" y="${H1 + H2 + gap + 16}" text-anchor="middle">${esc(d.period.startsWith("TTM") ? "TTM" : "FY" + d.end.slice(2, 4))}</text>`;
    });
    s += `<line x1="${m.l}" x2="${W - m.r}" y1="${H1}" y2="${H1}" stroke="var(--axis)"/>`;
    // margin panel
    const ms = data.map((d) => d.margin).filter((v) => v !== null && v !== undefined);
    if (ms.length) {
      let lo = Math.min(0, ...ms), hi = Math.max(...ms, 0.01);
      const pad = (hi - lo) * 0.15; hi += pad; lo = lo < 0 ? lo - pad : 0;
      const top = H1 + gap, y = (v) => top + H2 * (1 - (v - lo) / (hi - lo));
      s += `<text x="${m.l - 6}" y="${y(hi) + 10}" text-anchor="end">${pct(hi, 0)}</text><text x="${m.l - 6}" y="${y(lo) + 4}" text-anchor="end">${pct(lo, 0)}</text>`;
      s += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(0)}" y2="${y(0)}" stroke="var(--axis)"/>`;
      let d = "";
      data.forEach((r, k) => { if (r.margin !== null && r.margin !== undefined) d += `${d ? "L" : "M"}${xs(k)},${y(r.margin)}`; });
      s += `<path d="${d}" fill="none" stroke="var(--text-primary)" stroke-width="2"/>`;
      data.forEach((r, k) => {
        if (r.margin === null || r.margin === undefined) return;
        s += `<circle cx="${xs(k)}" cy="${y(r.margin)}" r="4" fill="var(--text-primary)" stroke="var(--surface-1)" stroke-width="2"><title>${esc(r.period)}: operating margin ${pct(r.margin)}</title></circle>`;
      });
      const lastK = data.length - 1;
      if (data[lastK].margin !== null) s += `<text x="${Math.min(xs(lastK) + 8, W - 40)}" y="${y(data[lastK].margin) - 8}" style="fill:var(--text-primary);font-weight:600">${pct(data[lastK].margin)}</text>`;
      s += `<text x="${m.l + 2}" y="${top - 4}">Operating margin</text>`;
    }
    el.innerHTML = s + "</svg>";
  }
  function niceTicks(lo, hi) {
    const span = hi - lo, step0 = span / 4, mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map((k) => k * mag).find((s) => s >= step0) || mag * 10;
    const out = [];
    for (let v = 0; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
    return out;
  }

  let rz;
  window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => current && renderCompany(current), 200); });

  // deep link (#NVDA) or default to the top undervalued company
  const start = decodeURIComponent(location.hash.slice(1)).toUpperCase();
  if (start && byT[start]) select(start, true);
  else if (D.ranking.under[0]) select(D.ranking.under[0], false);
})();
