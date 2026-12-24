/* UP + NS merger synergy stress test: renders window.UPNS (built by pipeline/upns_merger.py). */
(function () {
  "use strict";
  const D = window.UPNS;
  const esc = MD.esc;
  const $ = (id) => document.getElementById(id);
  const fmtB = (m, d = 1) => "$" + (m / 1000).toFixed(d) + "B";
  const fmtM = (m) => "$" + Math.round(m).toLocaleString("en-US") + "M";
  const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
  const UPC = "var(--series-1)", NSC = "var(--series-2)";

  MD.initThemeToggle();
  $("yr").textContent = new Date().getFullYear();
  $("asof").textContent = "Data: STB R-1 filings 2014-2025 · model built " + D.generated;

  // ------------------------------------------------------------------ tooltip
  let tip;
  function showTip(html, x, y) {
    if (!tip) { tip = document.createElement("div"); tip.className = "viz-tooltip"; document.body.appendChild(tip); }
    tip.innerHTML = html; tip.classList.add("show");
    const r = tip.getBoundingClientRect();
    let left = x + 14, top = y + 14;
    if (left + r.width > window.innerWidth - 8) left = x - r.width - 14;
    if (top + r.height > window.innerHeight - 8) top = y - r.height - 14;
    tip.style.left = left + "px"; tip.style.top = top + "px";
  }
  const hideTip = () => tip && tip.classList.remove("show");
  const ttRow = (k, v, color) => `<div class="tt-row"><span class="tt-key">${color ? `<span class="tt-swatch" style="background:${color};height:8px;width:8px;border-radius:2px"></span>` : ""}${esc(k)}</span><strong>${esc(v)}</strong></div>`;
  function legend(el, items) {
    el.innerHTML = items.map((it) => `<span class="key">${it.line ? `<span class="line-key" style="background:${it.color}${it.dash ? ";background:repeating-linear-gradient(90deg," + it.color + " 0 4px,transparent 4px 7px)" : ""}"></span>` : `<span class="sq" style="background:${it.color}"></span>`}${esc(it.name)}</span>`).join("");
    el.classList.add("legend");
  }
  function onResize(el, fn) { fn(); let raf; new ResizeObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(fn); }).observe(el); }

  // ------------------------------------------------------------------ annual line chart (category x axis)
  function annualLines(el, o) {
    onResize(el, () => {
      const W = Math.max(el.clientWidth, 260), H = el.clientHeight || 280;
      const m = { t: 14, r: 110, b: 26, l: 46 }, pw = W - m.l - m.r, ph = H - m.t - m.b;
      const n = o.labels.length;
      const x = (i) => m.l + (i / (n - 1)) * pw;
      const y = (v) => m.t + ph - ((v - o.y[0]) / (o.y[1] - o.y[0])) * ph;
      let s = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${esc(o.aria)}">`;
      for (const t of o.ticks) {
        s += `<line x1="${m.l}" x2="${m.l + pw}" y1="${y(t)}" y2="${y(t)}" stroke="var(--grid)"/>`;
        s += `<g class="tick"><text x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end">${esc(o.tickFmt(t))}</text></g>`;
      }
      const every = pw < 420 ? 3 : pw < 640 ? 2 : 1;
      o.labels.forEach((lab, i) => {
        if (i % every && i !== n - 1) return;
        s += `<g class="tick"><text x="${x(i)}" y="${H - 6}" text-anchor="middle">${esc(lab)}</text></g>`;
      });
      s += `<line x1="${m.l}" x2="${m.l + pw}" y1="${m.t + ph}" y2="${m.t + ph}" stroke="var(--axis)"/>`;
      for (const se of o.series) {
        let d = "", dd = "", pen = false;
        se.values.forEach((v, i) => {
          if (v == null) { pen = false; return; }
          const pt = `${x(i).toFixed(1)},${y(v).toFixed(1)}`;
          if (se.dashFrom != null && i > se.dashFrom) { dd += `L${pt}`; return; }
          d += `${pen ? "L" : "M"}${pt}`; pen = true;
          if (se.dashFrom != null && i === se.dashFrom) dd = `M${pt}`;
        });
        s += `<path d="${d}" fill="none" stroke="${se.color}" stroke-width="2" stroke-linejoin="round"/>`;
        if (dd) s += `<path d="${dd}" fill="none" stroke="${se.color}" stroke-width="2" stroke-dasharray="5 4"/>`;
        const li = se.values.length - 1 - [...se.values].reverse().findIndex((v) => v != null);
        s += `<circle cx="${x(li)}" cy="${y(se.values[li])}" r="4" fill="${se.color}" stroke="var(--surface-1)" stroke-width="2"/>`;
        s += `<text x="${x(li) + 9}" y="${y(se.values[li]) + 4 + (se.labelDy || 0)}" font-size="12" fill="var(--text-primary)"><tspan font-weight="600">${esc(o.fmt(se.values[li]))}</tspan><tspan fill="var(--text-secondary)"> ${esc(se.short)}</tspan></text>`;
      }
      s += `<g class="xh" style="display:none"><line y1="${m.t}" y2="${m.t + ph}" stroke="var(--axis)"/></g>`;
      s += `<rect x="${m.l}" y="0" width="${pw}" height="${H}" fill="transparent" class="hit"/></svg>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg"), xh = svg.querySelector(".xh"), ln = xh.querySelector("line");
      svg.addEventListener("pointermove", (ev) => {
        const r = svg.getBoundingClientRect();
        const i = Math.max(0, Math.min(n - 1, Math.round((((ev.clientX - r.left) / r.width) * W - m.l) / pw * (n - 1))));
        xh.style.display = ""; ln.setAttribute("x1", x(i)); ln.setAttribute("x2", x(i));
        let h = `<div class="tt-date">${esc(o.labels[i])}</div>`;
        for (const se of o.series) if (se.values[i] != null) h += ttRow(se.name, o.fmt(se.values[i]), se.color);
        if (o.extraTip) h += o.extraTip(i);
        showTip(h, ev.clientX, ev.clientY);
      });
      svg.addEventListener("pointerleave", () => { xh.style.display = "none"; hideTip(); });
    });
  }

  // ------------------------------------------------------------------ horizontal bars (1 or 2 series per row)
  function hbars(el, o) {
    onResize(el, () => {
      const W = Math.max(el.clientWidth, 260);
      const stacked = W < 560;                       // narrow screens: label sits above its bar
      const labelW = stacked ? 2 : Math.min(o.labelW || 190, W * 0.42), valW = o.valW || 70;
      const nS = o.series.length, barH = 9, gap = 2, rowH = nS * barH + (nS - 1) * gap + 16 + (stacked ? 16 : 0);
      const m = { t: o.ref != null ? 20 : 6, b: 22 }, H = m.t + m.b + rowH * o.rows.length;
      const pw = W - labelW - valW - 8;
      const max = o.max || Math.max(...o.rows.flatMap((r) => r.values), o.ref || 0) * 1.02;
      const x = (v) => labelW + (Math.max(0, v) / max) * pw;
      let s = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${esc(o.aria)}">`;
      for (const t of o.ticks || []) {
        s += `<line x1="${x(t)}" x2="${x(t)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--grid)"/>`;
        s += `<g class="tick"><text x="${x(t)}" y="${H - 6}" text-anchor="middle">${esc(o.tickFmt(t))}</text></g>`;
      }
      o.rows.forEach((r, k) => {
        let y0 = m.t + k * rowH + 8;
        if (stacked) {
          s += `<text class="row-label" x="${labelW}" y="${y0 + 4}">${esc(r.label)}</text>`;
          y0 += 12;
        } else {
          const lab = r.label.length > 34 && labelW < 170 ? r.label.slice(0, 32) + "…" : r.label;
          s += `<text class="row-label" x="${labelW - 10}" y="${y0 + (rowH - 16) / 2 + 4}" text-anchor="end">${esc(lab)}</text>`;
        }
        r.values.forEach((v, j) => {
          const yy = y0 + j * (barH + gap), w = Math.max(2, x(v) - labelW);
          s += `<path d="M${labelW},${yy}h${w - 4}a4,4 0 0 1 4,4v${barH - 8}a4,4 0 0 1 -4,4h${-(w - 4)}z" fill="${o.series[j].color}"/>`;
          s += `<text class="val${j ? " sec" : ""}" x="${labelW + w + 6}" y="${yy + barH - 1}">${esc(o.fmt(v, j, r))}</text>`;
        });
        s += `<rect x="0" y="${y0 - 6}" width="${W}" height="${rowH}" fill="transparent" data-k="${k}"/>`;
      });
      s += `<line x1="${labelW}" x2="${labelW}" y1="${m.t}" y2="${H - m.b}" stroke="var(--axis)"/>`;
      if (o.ref != null) {
        s += `<line x1="${x(o.ref)}" x2="${x(o.ref)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--text-primary)" stroke-width="1.5" stroke-dasharray="5 4"/>`;
        s += `<text x="${x(o.ref) + 4}" y="12" font-size="11" fill="var(--text-secondary)">${esc(o.refLabel)}</text>`;
      }
      s += `</svg>`;
      el.innerHTML = s;
      el.querySelectorAll("rect[data-k]").forEach((rc) => {
        rc.addEventListener("pointermove", (ev) => showTip(o.tip(o.rows[+rc.dataset.k]), ev.clientX, ev.clientY));
        rc.addEventListener("pointerleave", hideTip);
      });
    });
  }

  // ------------------------------------------------------------------ KPIs & verdict
  const V = D.value, BS = D.bench_summary, L = D.labor, RT = D.revenue_test, C = D.claims, S = D.scenarios;
  const scen = (n) => S.find((s) => s.name === n);
  $("k-prem").textContent = fmtB(V.premium);
  $("k-prem-sub").textContent = `$${V.per_share_premium.toFixed(2)}/share (${pct(V.premium_pct, 0)}) over NS's unaffected $${D.deal.ns_unaffected} price, on ${D.deal.ns_diluted_shares_m}M shares`;
  $("k-syn-sub").textContent = "$1.0B cost + $1.75B revenue by Year 3, as announced. STB application: $965M opex savings + $1,784M net revenue";
  $("k-gap").textContent = fmtB(BS.net_excess, 2);
  $("k-gap-sub").textContent = `vs $965M of claimed cost savings: the cost side is achievable on paper (${(BS.net_excess / 965).toFixed(1)}x coverage)`;
  $("k-be").textContent = pct(V.breakeven_realization, 0);
  $("k-be-sub").textContent = `of all claimed synergies, after the $750M/yr of concessions UP's board assumed (${pct(V.breakeven_no_concessions, 0)} with none)`;

  const cov = [...D.coverage].sort((a, b) => b.pct - a.pct);
  $("verdict").innerHTML = [
    `<strong>The cost savings are credible.</strong> NS spends about ${fmtB(BS.net_excess, 1)} a year more than it would at UP's unit costs, mostly in overhead, which is more than the $965M the applicants claim. Five of the seven cost categories ask for 5% or less of the cost pool they come from.`,
    `<strong>Two cost lines are aggressive:</strong> technology (${pct(cov[0].pct, 0)} of the two railroads' combined IT spend) and management cuts, at $${Math.round(L.per_mgmt_position_k)}K saved per job against an average loaded cost of $${Math.round(L.wage.NS.mgmt_avg_loaded_k)}K at NS. That only works if the cuts are concentrated among senior staff.`,
    `<strong>The revenue synergies carry the deal, and they are the weak link.</strong> They need ${pct(RT.new_rev_share_of_base, 0)} more revenue (${pct(RT.implied_annual_growth, 1)} a year for three years) from two railroads whose combined ton-miles fell ${pct(-RT.rtm_change_2014_2025, 0)} since 2014. The applicants' own analysis shows a BNSF-CSX merger response would cut that new revenue by ${pct(RT.competitive_cut, 0)}.`,
    `<strong>Cost savings alone do not cover the premium once concessions are paid.</strong> At UP's board assumptions the synergies are worth ${fmtB(scen("UP board case").pv)} (${scen("UP board case").covers_premium.toFixed(1)}x the premium); in the applicants' competitive-response case ${fmtB(scen("Competitive response").pv)}; with cost savings only, ${fmtB(scen("Cost only").pv)}. Break-even needs ${pct(V.breakeven_realization, 0)} of the claimed synergies, and every year of delay costs about ${fmtB(V.delay_cost_per_year)} of value.`,
  ].map((t) => `<li>${t}</li>`).join("");

  // ------------------------------------------------------------------ Starting point: OR history
  const years = Object.keys(D.history.UP).sort();
  legend($("or-legend"), [{ name: "Union Pacific", color: UPC, line: true }, { name: "Norfolk Southern", color: NSC, line: true }]);
  annualLines($("or-chart"), {
    labels: years, y: [0.55, 0.85], ticks: [0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85], tickFmt: (t) => pct(t, 0), fmt: (v) => pct(v, 1),
    aria: "Operating ratio 2014-2025, Union Pacific vs Norfolk Southern",
    series: [{ name: "Union Pacific", short: "UP", color: UPC, values: years.map((y) => D.history.UP[y].OR) },
             { name: "Norfolk Southern", short: "NS", color: NSC, values: years.map((y) => D.history.NS[y].OR) }],
    extraTip: (i) => ttRow("Gap", (100 * (D.history.NS[years[i]].OR - D.history.UP[years[i]].OR)).toFixed(1) + " pts"),
  });
  const h25 = (rr) => D.history[rr]["2025"];
  const rows25 = [
    ["Revenue ($B)", (h) => (h.revenue / 1000).toFixed(1)],
    ["Operating ratio (R-1)", (h) => pct(h.OR)],
    ["Revenue ton-miles (bn)", (h) => h.rtm_b.toFixed(0)],
    ["Cost per 1,000 gross ton-miles", (h) => "$" + h.opex_per_kgtm.toFixed(2)],
    ["Revenue per 1,000 revenue ton-miles", (h) => "$" + h.rev_per_krtm.toFixed(2)],
    ["Average train weight (gross tons)", (h) => Math.round(h.train_length_gt).toLocaleString()],
    ["Locomotives", (h) => Math.round(h.locos).toLocaleString()],
    ["Route miles operated", (h) => Math.round(h.miles).toLocaleString()],
    ["G&A and overhead ($M)", (h) => Math.round(h.ga).toLocaleString()],
  ];
  const roi = D.returns.stb_roi["2025"];
  $("t-2025").innerHTML = `<thead><tr><th>2025</th><th class="num">UP</th><th class="num">NS</th><th class="num">BNSF</th><th class="num">CSX</th></tr></thead><tbody>` +
    rows25.map(([lab, f]) => `<tr><td>${esc(lab)}</td>${["UP", "NS", "BNSF", "CSX"].map((r) => `<td class="num">${esc(f(h25(r)))}</td>`).join("")}</tr>`).join("") +
    `<tr><td>STB return on investment (cost of capital ${pct(roi.coc, 2)})</td>${["UP", "NS", "BNSF", "CSX"].map((r) => `<td class="num">${pct(roi[r], 2)}</td>`).join("")}</tr></tbody>`;

  // ------------------------------------------------------------------ Test 1: benchmark
  const bench = D.bench.filter((b) => b.NS_at_UP != null).map((b) => ({ ...b, nsShown: b.NS_adj != null ? b.NS_adj : b.NS }));
  legend($("bench-legend"), [{ name: "NS actual cost", color: NSC }, { name: "NS at UP's unit cost", color: UPC }]);
  hbars($("bench-chart"), {
    aria: "NS actual cost vs NS at UP unit costs by cost pool, 2025",
    series: [{ color: NSC }, { color: UPC }],
    rows: bench.map((b) => ({ label: b.pool + (b.NS_adj != null ? "*" : ""), values: [b.nsShown, b.NS_at_UP], b })),
    ticks: [0, 500, 1000, 1500], tickFmt: (t) => "$" + t.toLocaleString() + "M",
    fmt: (v, j, r) => j === 0 ? fmtM(v) : fmtM(v), labelW: 200, valW: 64,
    tip: (r) => `<div class="tt-date">${esc(r.b.pool)} (${esc(r.b.driver_label)})</div>` + ttRow("NS actual", fmtM(r.b.nsShown), NSC) +
      ttRow("NS at UP's rate", fmtM(r.b.NS_at_UP), UPC) + ttRow(r.b.nsShown - r.b.NS_at_UP >= 0 ? "NS excess" : "NS advantage", fmtM(Math.abs(r.b.nsShown - r.b.NS_at_UP))),
  });
  const ga = D.bench.find((b) => b.pool === "G&A and overhead");
  $("bench-finding").innerHTML = `<strong>NS's excess is overwhelmingly overhead.</strong> At UP's ratio of overhead to revenue, NS would spend ${fmtM(ga.NS_at_UP)} on G&A instead of ${fmtM(ga.NS_adj)}, an excess of ${fmtM(ga.gap_adj)} even after removing intercompany charges. Car hire adds ${fmtM(bench.find((b) => b.pool.startsWith("Car hire")).gap)}. On crews, fuel, locomotives and dispatching NS is already at or below UP's unit cost (${fmtM(-BS.ns_advantages)} better in total), so there is little operating fat. The net excess of ${fmtB(BS.net_excess, 2)} exceeds the $965M claimed, which makes the cost side achievable, provided UP really can run NS's overhead at its own ratio.`;
  $("t-bench").innerHTML = `<thead><tr><th>Cost pool</th><th>Driver</th><th class="num">UP $M</th><th class="num">NS $M</th><th class="num">NS at UP rate</th><th class="num">NS excess</th></tr></thead><tbody>` +
    D.bench.map((b) => `<tr><td>${esc(b.pool)}</td><td>${esc(b.driver_label || "not benchmarked")}</td><td class="num">${Math.round(b.UP).toLocaleString()}</td><td class="num">${Math.round(b.NS).toLocaleString()}${b.NS_adj != null ? ` (${Math.round(b.NS_adj).toLocaleString()} adj.)` : ""}</td><td class="num">${b.NS_at_UP != null ? Math.round(b.NS_at_UP).toLocaleString() : ""}</td><td class="num">${b.gap != null ? Math.round(b.gap_adj != null ? b.gap_adj : b.gap).toLocaleString() : ""}</td></tr>`).join("") + "</tbody>";
  $("bench-note").innerHTML = `* NS Railway, the regulated subsidiary, pays its parent Norfolk Southern Corp. a management fee ($819M in 2023, including a $66M markup) plus a revenue-based licensing fee ($180M in 2023), booked in R-1 account 618 (“other” G&A). The adjusted figure removes the markup and licensing fee (${fmtM(BS.intercompany_removed)}) because they are intercompany profit rather than economic cost; the rest of the fee pays for real management work and stays in. Some of that management work may be operations UP books outside G&A, so the overhead excess is an upper bound. Train crews are benchmarked per train-mile: NS trains average ${Math.round(BS.ns_train_gt).toLocaleString()} gross tons vs UP's ${Math.round(BS.up_train_gt).toLocaleString()}, which is why NS's cost per gross ton-mile ($${BS.ns_opex_per_kgtm.toFixed(2)} per thousand vs $${BS.up_opex_per_kgtm.toFixed(2)}) overstates the operating gap.`;

  // ------------------------------------------------------------------ Test 2: coverage
  hbars($("cov-chart"), {
    aria: "Claimed savings as a share of the matching cost pool",
    series: [{ color: "var(--accent)" }],
    rows: cov.map((c) => ({ label: c.cat, values: [c.pct], c })),
    max: 0.35, ticks: [0, 0.1, 0.2, 0.3], tickFmt: (t) => pct(t, 0), fmt: (v, j, r) => pct(v), labelW: 210, valW: 50,
    tip: (r) => `<div class="tt-date">${esc(r.c.cat)}</div>` + ttRow("Claimed", r.c.claim_label || fmtM(r.c.claim)) + ttRow("Cost pool", fmtM(r.c.pool_value)) + ttRow("Share of pool", pct(r.c.pct)),
  });
  $("l-mgmt").textContent = "$" + Math.round(L.per_mgmt_position_k) + "K";
  $("l-avg").textContent = "$" + Math.round(L.wage.NS.mgmt_avg_loaded_k) + "K";
  $("l-craft").textContent = "$" + Math.round(L.per_craft_position_k) + "K";
  $("l-craftavg").textContent = "$" + Math.round(L.wage.NS.craft_avg_k) + "K";
  $("labor-note").textContent = `2024 Wage Form A: NS had ${Math.round(L.wage.NS.exec_emp).toLocaleString()} executives and staff assistants (average pay $${Math.round(L.wage.NS.exec_avg_k)}K) and ${Math.round(L.wage.NS.prof_emp).toLocaleString()} professional and administrative staff ($${Math.round(L.wage.NS.prof_avg_k)}K); benefits add ${pct(L.wage.NS.fringe_load, 0)} (R-1 fringe benefits / wages). The application counts ${L.ns_mgmt_application.toLocaleString()} NS management positions vs ${Math.round(L.ns_mgmt_wageform).toLocaleString()} on the railroad's wage form; the difference is likely parent-company staff.`;
  const tech = D.coverage.find((c) => c.cat.startsWith("G&A"));
  $("cov-finding").innerHTML = `<strong>Most claims are small slices of large pools.</strong> Rail operations, procurement, rolling stock and fuel each ask for about 2% of their pool, and union labor for 5%, all modest for an end-to-end merger. The outliers are technology, at ${pct(tech.pct, 0)} of combined IT spend (equivalent to retiring about half of NS's IT cost base), and management, where the $260M implies ${pct(L.per_mgmt_position_k / L.wage.NS.mgmt_avg_loaded_k - 1, 0)} more per job than NS's average loaded management cost. The union-labor figure ($${Math.round(L.per_craft_position_k)}K per job) is in line with actual craft pay before benefits, so it looks conservative.`;
  $("t-cov").innerHTML = `<thead><tr><th>Category</th><th class="num">Claim</th><th class="num">Pool</th><th class="num">Share</th><th>Pool definition</th></tr></thead><tbody>` +
    D.coverage.map((c) => `<tr><td>${esc(c.cat)}</td><td class="num">${esc(c.claim_label || fmtM(c.claim))}</td><td class="num">${fmtM(c.pool_value)}</td><td class="num">${pct(c.pct)}</td><td>${esc(c.pool)}</td></tr>`).join("") + "</tbody>";

  // ------------------------------------------------------------------ Test 3: revenue
  const cy = Object.keys(RT.combined).sort();
  const r0 = RT.combined["2014"];
  const revIdx = cy.map((y) => (RT.combined[y].revenue / r0.revenue) * 100);
  const rtmIdx = cy.map((y) => (RT.combined[y].rtm_b / r0.rtm_b) * 100);
  const labels = cy.concat(["Year 3"]);
  const target = revIdx[revIdx.length - 1] * (1 + RT.new_rev_share_of_base);
  legend($("rev-legend"), [{ name: "Combined revenue", color: UPC, line: true }, { name: "Combined revenue ton-miles", color: NSC, line: true }, { name: "Revenue with claimed new traffic", color: UPC, line: true, dash: true }]);
  annualLines($("rev-chart"), {
    labels, y: [70, 120], ticks: [70, 80, 90, 100, 110, 120], tickFmt: (t) => t, fmt: (v) => v.toFixed(0),
    aria: "Combined UP+NS revenue and revenue ton-miles, indexed to 2014 = 100, with the claimed Year 3 revenue",
    series: [{ name: "Revenue (2014 = 100)", short: "revenue", color: UPC, values: revIdx.concat([target]), dashFrom: revIdx.length - 1, labelDy: -4 },
             { name: "Ton-miles (2014 = 100)", short: "ton-miles", color: NSC, values: rtmIdx.concat([null]) }],
    extraTip: (i) => i === labels.length - 1 ? ttRow("New-traffic revenue", fmtM(C.grossrev_phase[2])) : ttRow("Revenue", fmtB(RT.combined[labels[i]].revenue)),
  });
  $("rev-stats").innerHTML = [
    [pct(RT.rtm_change_2014_2025, 0), "Change in combined revenue ton-miles, 2014-2025"],
    ["+" + pct(RT.new_rev_share_of_base, 1), `New revenue the plan adds (${fmtB(C.grossrev_phase[2])}), on 2025's ${fmtB(D.base.revenue)}`],
    ["-" + pct(RT.competitive_cut, 0), "Cut to that revenue in the applicants' own BNSF-CSX competitive-response case"],
  ].map(([n, l]) => `<div class="stat"><div class="s-num">${esc(n)}</div><div class="s-label">${esc(l)}</div></div>`).join("");
  $("rev-finding").innerHTML = `<strong>The plan asks for a growth spurt neither railroad has had in a decade.</strong> Combined revenue grew only ${pct(RT.rev_cagr_2014_2025, 1)} a year since 2014: price increases offset a 19% fall in volume. The new traffic is assumed to earn a ${pct(RT.new_traffic_margin, 0)} margin over its URCS handling cost, close to the combined railroad's ${pct(RT.base_ebitda_margin, 0)} R-1 EBITDA margin, even though ${Math.round((C.diversions_mix_k.Intermodal / C.net_diversions_k) * 100)}% of the new units are intermodal, the industry's most truck-competitive and lowest-yield business. Each new unit brings about $${Math.round(RT.rev_per_net_unit).toLocaleString()} of revenue against $${Math.round(RT.cost_per_net_unit).toLocaleString()} of cost.`;

  // ------------------------------------------------------------------ Test 4: value
  hbars($("pv-chart"), {
    aria: "Present value of synergies by scenario vs premium paid",
    series: [{ color: "var(--accent)" }],
    rows: S.map((s) => ({ label: s.name, values: [s.pv], s })),
    ref: V.premium, refLabel: "Premium " + fmtB(V.premium), ticks: [0, 10000, 20000, 30000], tickFmt: (t) => "$" + t / 1000 + "B",
    fmt: (v, j, r) => `${fmtB(v)} · ${r.s.covers_premium.toFixed(2)}x`, labelW: 170, valW: 96,
    tip: (r) => `<div class="tt-date">${esc(r.s.name)}</div><div style="max-width:260px;color:var(--text-secondary);margin-bottom:4px">${esc(r.s.desc)}</div>` +
      ttRow("Synergy PV", fmtB(r.s.pv)) + ttRow("Premium", fmtB(V.premium)) + ttRow("Normal-year EBITDA synergy", fmtM(r.s.ebitda_synergy)),
  });
  $("t-scen").innerHTML = `<thead><tr><th>Scenario</th><th class="num">Cost savings</th><th class="num">New revenue</th><th class="num">Concessions</th><th class="num">Pro forma OR</th><th class="num">ROI</th><th class="num">Synergy PV</th><th class="num">PV / premium</th></tr></thead><tbody>` +
    `<tr><td>No merger (2025, normalized)</td><td></td><td></td><td></td><td class="num">${pct(D.base.OR_norm)}</td><td class="num">${pct(D.returns.combined_roi_2025)}</td><td></td><td></td></tr>` +
    S.map((s) => `<tr${s.name === "UP board case" ? ' class="hl"' : ""}><td title="${esc(s.desc)}">${esc(s.name)}</td><td class="num">${pct(s.f_cost, 0)}</td><td class="num">${pct(s.f_rev, 0)}</td><td class="num">${s.concessions ? fmtM(s.concessions) : "-"}</td><td class="num">${pct(s.OR)}</td><td class="num">${pct(s.roi)}</td><td class="num">${fmtB(s.pv)}</td><td class="num">${s.covers_premium.toFixed(2)}x</td></tr>`).join("") + "</tbody>";
  const cb = scen("UP board case");
  $("pv-finding").innerHTML = `<strong>The deal pays if most of the revenue story comes true.</strong> The applicants' full case (${fmtB(scen("Applicants' case").pv)}) is consistent with UP's “>$30B of value creation” claim, and the board case (${fmtB(cb.pv)}) sits close to Morgan Stanley's synergy value of ${fmtB(V.ms_synergy_value_b[0] * 1000, 0)}-${fmtB(V.ms_synergy_value_b[1] * 1000, 0)}, which is a useful check on this model. On its own the cost side is worth about ${fmtB(cb.pv_cost_part)}, roughly the premium, but the $750M of concessions UP's board assumed would consume most of it. Pro forma, the combined railroad's STB return on investment rises to ${pct(cb.roi)} vs a ${pct(D.returns.coc_2025, 2)} cost of capital, so the merged company stays comfortably revenue-adequate in every scenario.`;

  // ------------------------------------------------------------------ method & sources
  const A = D.assumptions;
  $("method-list").innerHTML = [
    "R-1 data: Schedules 200, 210, 410, 700/710 and 755 for UP and NS (2014-2025) and for BNSF and CSX (2024-2025), parsed from the STB's Excel filings with STB-posted revisions applied. Every year's Schedule 410 total ties to the Schedule 210 operating expenses.",
    "Cost pools: all ~220 Schedule 410 accounts are assigned to 13 pools (crews, fuel, locomotives, car hire, track, dispatch and yards, intermodal, other equipment and IT, G&A, fringe benefits, depreciation, taxes, casualties). Only pools with a clear volume driver are benchmarked.",
    `Normalization: NS's 2025 casualty and insurance costs (which include East Palestine insurance recoveries) are replaced with their 2014-2022 average (${fmtM(D.base.ns_casualty_norm)}) in the pro forma operating ratio.`,
    `Returns: implied net investment = R-1 net railway operating income / the STB's 2025 ROI for each railroad; pro forma ROI adds after-tax synergies to income and the $2.0B of one-time capital to the base. STB adjustments to income are not replicated, so the ROI figures are approximate.`,
    `Valuation: claims are in 2023 dollars and escalated at ${pct(A.inflation, 0)} a year; tax ${pct(A.tax_rate, 0)} (UP's 2025 R-1 effective rate); discount rate ${pct(A.wacc, 1)}; terminal growth ${pct(A.terminal_growth, 0)}; Year 1 = ${A.close_year + 1}. Premium = ($320.00 - $260.32) x 225.4M shares at deal announcement. The value of UP shares paid will move with UP's stock price.`,
    "Not modeled: the $649M a year of depreciation from writing up NS's assets (purchase accounting), financing costs of the ~$20B cash portion, and any divestitures the STB may order from the 21 responsive applications.",
  ].map((t) => `<li>${esc(t)}</li>`).join("");
  $("src-list").innerHTML = Object.values(D.sources).map((s) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a></li>`).join("");
})();
