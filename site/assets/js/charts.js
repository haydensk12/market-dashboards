/* Market Dashboards: tiny dependency-free SVG chart kit shared by every dashboard.
   - lineChart(): 2px lines, hairline grid, dashed reference lines, crosshair + tooltip,
     keyboard support (focus the chart, then use the arrow keys).
   - meterHTML(): diverging 0-100 score meter, filled from the neutral 50 midpoint.
   - Theme toggle wiring.  */
(function (global) {
  "use strict";

  // ------------------------------------------------------------------ theme
  const THEME_KEY = "md-theme";
  function applyStoredTheme() {
    const t = localStorage.getItem(THEME_KEY);
    if (t) document.documentElement.setAttribute("data-theme", t);
  }
  function currentTheme() {
    const t = document.documentElement.getAttribute("data-theme");
    if (t) return t;
    return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function initThemeToggle(onChange) {
    const btn = document.querySelector(".theme-toggle");
    if (!btn) return;
    const label = () => (btn.textContent = currentTheme() === "dark" ? "Light mode" : "Dark mode");
    label();
    btn.addEventListener("click", () => {
      const next = currentTheme() === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem(THEME_KEY, next);
      label();
      onChange && onChange();
    });
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { label(); onChange && onChange(); });
  }
  applyStoredTheme();

  // ------------------------------------------------------------------ format
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const parseDate = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
  function fmtDate(s, style) {
    const d = parseDate(s);
    if (style === "long") return `${MONTHS[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`;
    if (style === "month") return `${MONTHS[d.getMonth()]} '${String(d.getFullYear()).slice(2)}`;
    return `${MONTHS[d.getMonth()]} ${d.getDate()}`;
  }
  function fmtNum(v, digits = 1) {
    if (v === null || v === undefined || !isFinite(v)) return "n/a";
    return Number(v).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------------ score helpers
  const BANDS = [
    { min: 0, max: 25, name: "Extreme Fear", cls: "fear-strong" },
    { min: 25, max: 45, name: "Fear", cls: "fear-soft" },
    { min: 45, max: 55, name: "Neutral", cls: "neutral" },
    { min: 55, max: 75, name: "Confidence", cls: "conf-soft" },
    { min: 75, max: 100, name: "Extreme Confidence", cls: "conf-strong" },
  ];
  function meterHTML(score, label) {
    if (score === null || score === undefined) {
      return `<div class="meter" role="img" aria-label="${esc(label || "Score")}: no data"><div class="meter-track"></div></div>`;
    }
    const s = Math.max(0, Math.min(100, score));
    const left = Math.min(s, 50), width = Math.abs(s - 50);
    const cls = s < 50 ? "fear" : "conf";
    return `<div class="meter" role="img" aria-label="${esc(label || "Score")}: ${fmtNum(s)} of 100">
      <div class="meter-track"></div><div class="meter-mid"></div>
      <div class="meter-fill ${cls}" style="left:${left}%;width:${width}%"></div>
      <div class="meter-dot ${cls}" style="left:${s}%"></div></div>`;
  }

  // ------------------------------------------------------------------ tooltip
  let tipEl = null;
  function tooltip() {
    if (!tipEl) {
      tipEl = document.createElement("div");
      tipEl.className = "viz-tooltip";
      tipEl.setAttribute("role", "status");
      tipEl.setAttribute("aria-live", "polite");
      document.body.appendChild(tipEl);
    }
    return tipEl;
  }
  function showTip(html, x, y) {
    const t = tooltip();
    t.innerHTML = html;
    t.classList.add("show");
    const r = t.getBoundingClientRect();
    let left = x + 14, top = y - r.height - 10;
    if (left + r.width > innerWidth - 8) left = x - r.width - 14;
    if (top < 8) top = y + 16;
    t.style.left = left + "px";
    t.style.top = top + "px";
  }
  const hideTip = () => tipEl && tipEl.classList.remove("show");

  // ------------------------------------------------------------------ scales
  function niceTicks(min, max, count = 5) {
    const span = max - min || 1;
    const step0 = span / count;
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= count) || 10 * mag;
    const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step;
    const ticks = [];
    for (let v = lo; v <= hi + step / 1e6; v += step) ticks.push(+v.toFixed(10));
    return ticks;
  }

  // ------------------------------------------------------------------ line chart
  /**
   * opts: {
   *   dates: ["YYYY-MM-DD", ...],
   *   series: [{ key, name, values, color: "var(--series-1)" }],
   *   y: [min, max] (optional; fixed domain) | undefined (auto, padded),
   *   height: 260, compact: false, endLabels: true,
   *   refLines: [{ y, label }],
   *   fmt: (v) => string,         // value formatter for ticks/tooltip
   *   ariaLabel: "..."
   * }
   */
  function lineChart(el, opts) {
    const o = Object.assign({ height: 260, compact: false, endLabels: true, refLines: [], fmt: (v) => fmtNum(v, 1) }, opts);
    const n = o.dates.length;
    let hoverIdx = null;

    function render() {
      const W = Math.max(el.clientWidth, 200);
      const H = o.height;
      const labelW = o.endLabels && !o.compact ? 132 : 0;
      const m = o.compact ? { t: 14, r: 50, b: 8, l: 4 } : { t: 12, r: 12 + labelW, b: 26, l: 40 };
      const pw = W - m.l - m.r, ph = H - m.t - m.b;

      const all = o.series.flatMap((s) => s.values).concat(o.refLines.map((r) => r.y)).filter((v) => v !== null && isFinite(v));
      let lo, hi;
      if (o.y) [lo, hi] = o.y;
      else {
        lo = Math.min(...all); hi = Math.max(...all);
        const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.1 || 1;
        lo -= pad; hi += pad;
      }
      const ticks = o.y && o.yTicks ? o.yTicks : niceTicks(lo, hi, o.compact ? 3 : 5);
      if (!o.y) { lo = Math.min(lo, ticks[0]); hi = Math.max(hi, ticks[ticks.length - 1]); }
      const x = (i) => m.l + (n <= 1 ? pw / 2 : (i / (n - 1)) * pw);
      const y = (v) => m.t + ph - ((v - lo) / (hi - lo)) * ph;

      let svg = `<svg viewBox="0 0 ${W} ${H}" height="${H}" tabindex="0" role="img" aria-label="${esc(o.ariaLabel || "Line chart")}">`;
      // grid + y ticks
      if (!o.compact) {
        for (const t of ticks) {
          if (t < lo - 1e-9 || t > hi + 1e-9) continue;
          svg += `<line x1="${m.l}" x2="${m.l + pw}" y1="${y(t)}" y2="${y(t)}" stroke="var(--grid)" stroke-width="1"/>`;
          svg += `<g class="tick"><text x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end">${esc(o.tickFmt ? o.tickFmt(t) : t)}</text></g>`;
        }
        // x ticks
        const spanDays = n > 1 ? (parseDate(o.dates[n - 1]) - parseDate(o.dates[0])) / 864e5 : 0;
        const style = spanDays > 300 ? "month" : "short";
        const count = Math.min(n, Math.max(2, Math.floor(pw / 110)));
        for (let k = 0; k < count; k++) {
          const i = Math.round((k / (count - 1 || 1)) * (n - 1));
          const anchor = k === 0 ? "start" : k === count - 1 ? "end" : "middle";
          svg += `<g class="tick"><text x="${x(i)}" y="${H - 6}" text-anchor="${anchor}">${esc(fmtDate(o.dates[i], style))}</text></g>`;
        }
        svg += `<line x1="${m.l}" x2="${m.l + pw}" y1="${m.t + ph}" y2="${m.t + ph}" stroke="var(--axis)" stroke-width="1"/>`;
      }
      // shaded bands (e.g. stress episodes), behind everything else in the plot
      for (const b of o.bands || []) {
        let i0 = o.dates.findIndex((d) => d >= b.start);
        let i1 = -1;
        for (let k = n - 1; k >= 0; k--) if (o.dates[k] <= b.end) { i1 = k; break; }
        if (i0 < 0 || i1 < 0 || i1 < i0) continue;
        const bx = x(i0), bw = Math.max(2, x(i1) - x(i0));
        svg += `<rect x="${bx}" y="${m.t}" width="${bw}" height="${ph}" fill="var(--band)"><title>${esc(b.label)}</title></rect>`;
      }
      // reference lines (full width, under data lines)
      for (const r of o.refLines) {
        if (r.y < lo || r.y > hi) continue;
        svg += `<line x1="${m.l}" x2="${m.l + pw}" y1="${y(r.y)}" y2="${y(r.y)}" stroke="var(--text-secondary)" stroke-width="1.5" stroke-dasharray="6 4"/>`;
        if (r.label) {
          // label sits inside the plot at the left end, just above the line
          const lx = m.l + 4, anchor = "start", ly = y(r.y) - 5;
          svg += `<text x="${lx}" y="${ly}" text-anchor="${anchor}" font-size="11" fill="var(--text-secondary)">${esc(r.label)}</text>`;
        }
      }
      // lines
      for (const s of o.series) {
        let d = "", pen = false;
        s.values.forEach((v, i) => {
          if (v === null || !isFinite(v)) { pen = false; return; }
          d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
          pen = true;
        });
        svg += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      }
      // end dots + direct end labels (dropped if they would collide)
      const ends = o.series.map((s) => {
        let i = s.values.length - 1;
        while (i >= 0 && (s.values[i] === null || !isFinite(s.values[i]))) i--;
        return i >= 0 ? { s, i, v: s.values[i], py: y(s.values[i]) } : null;
      }).filter(Boolean);
      for (const e of ends) {
        svg += `<circle cx="${x(e.i)}" cy="${e.py}" r="4" fill="${e.s.color}" stroke="var(--surface-1)" stroke-width="2"/>`;
      }
      if (o.endLabels && !o.compact) {
        const sorted = [...ends].sort((a, b) => a.py - b.py);
        const clear = sorted.every((e, k) => k === 0 || e.py - sorted[k - 1].py >= 16);
        if (clear) for (const e of ends) {
          svg += `<text x="${x(e.i) + 10}" y="${e.py + 4}" font-size="12" fill="var(--text-primary)"><tspan font-weight="600">${esc(o.fmt(e.v))}</tspan><tspan fill="var(--text-secondary)"> ${esc(e.s.short || e.s.name)}</tspan></text>`;
        }
      } else if (o.compact && ends.length === 1) {
        const e = ends[0];
        svg += `<text x="${x(e.i) + 8}" y="${e.py + 4}" font-size="11" font-weight="600" fill="var(--text-primary)">${esc(o.fmt(e.v))}</text>`;
      }
      // crosshair layer
      svg += `<g class="xhair" style="display:none"><line y1="${m.t}" y2="${m.t + ph}" stroke="var(--axis)" stroke-width="1"/>`;
      for (const s of o.series) svg += `<circle r="4" fill="${s.color}" stroke="var(--surface-1)" stroke-width="2"/>`;
      svg += `</g><rect class="hit" x="${m.l}" y="0" width="${pw}" height="${H}" fill="transparent"/></svg>`;
      el.innerHTML = svg;

      const root = el.querySelector("svg"), xh = root.querySelector(".xhair");
      const idxFromEvent = (ev) => {
        const r = root.getBoundingClientRect();
        const px = ((ev.clientX - r.left) / r.width) * W;
        return Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / pw) * (n - 1))));
      };
      const show = (i, cx, cy) => {
        hoverIdx = i;
        xh.style.display = "";
        const line = xh.querySelector("line");
        line.setAttribute("x1", x(i)); line.setAttribute("x2", x(i));
        xh.querySelectorAll("circle").forEach((c, k) => {
          const v = o.series[k].values[i];
          if (v === null || !isFinite(v)) { c.style.display = "none"; return; }
          c.style.display = ""; c.setAttribute("cx", x(i)); c.setAttribute("cy", y(v));
        });
        let html = `<div class="tt-date">${esc(fmtDate(o.dates[i], "long"))}</div>`;
        for (const s of o.series) {
          html += `<div class="tt-row"><span class="tt-key"><span class="tt-swatch" style="background:${s.color}"></span>${esc(s.name)}</span><strong>${esc(o.fmt(s.values[i]))}</strong></div>`;
        }
        for (const rl of o.refLines) if (rl.label) html += `<div class="tt-row"><span class="tt-key">${esc(rl.label)}</span><span>${esc(o.fmt(rl.y))}</span></div>`;
        for (const b of o.bands || []) if (o.dates[i] >= b.start && o.dates[i] <= b.end) html += `<div class="tt-row" style="margin-top:4px"><strong>${esc(b.label)}</strong></div>`;
        if (cx === undefined) {
          const r = root.getBoundingClientRect();
          cx = r.left + (x(i) / W) * r.width; cy = r.top + r.height * 0.3;
        }
        showTip(html, cx, cy);
      };
      const hide = () => { hoverIdx = null; xh.style.display = "none"; hideTip(); };
      root.addEventListener("pointermove", (ev) => show(idxFromEvent(ev), ev.clientX, ev.clientY));
      root.addEventListener("pointerleave", hide);
      root.addEventListener("blur", hide);
      root.addEventListener("keydown", (ev) => {
        if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
          ev.preventDefault();
          const step = ev.shiftKey ? 10 : 1;
          const i = hoverIdx === null ? n - 1 : Math.max(0, Math.min(n - 1, hoverIdx + (ev.key === "ArrowRight" ? step : -step)));
          show(i);
        } else if (ev.key === "Escape") hide();
      });
    }

    render();
    let raf;
    const ro = new ResizeObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(render); });
    ro.observe(el);
    return { render, update(next) { Object.assign(o, next); render(); } };
  }

  global.MD = { lineChart, meterHTML, fmtDate, fmtNum, esc, BANDS, initThemeToggle, parseDate };
})(window);
