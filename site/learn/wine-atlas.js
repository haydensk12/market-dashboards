/* World Wine Atlas: map, drill-down (world > country > region > wine), grape view, type filter, search.
   Data: window.WORLD_MAP (world-map.js) and window.WINE_ATLAS (wine-grapes.js, wine-europe.js, wine-world.js).
   Location lives in the URL hash, e.g. #/france/bordeaux/sauternes?type=sweet or #/grape/pinot-noir,
   so the browser's back button, shared links and the breadcrumb all work the same way. */
(function () {
  "use strict";
  const A = window.WINE_ATLAS, M = window.WORLD_MAP, esc = MD.esc;
  MD.initThemeToggle();
  document.getElementById("yr").textContent = new Date().getFullYear();

  const NS = "http://www.w3.org/2000/svg";
  const TYPE_ORDER = ["red", "white", "rose", "sparkling", "orange", "sweet", "fortified"];
  const slugify = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const fold = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const tdot = (t) => `<span class="tdot" style="background:var(--t-${t})" aria-hidden="true"></span>`;
  const tlabel = (t) => `<span class="tlabel">${tdot(t)}${esc(A.types[t].label)}</span>`;
  const grapeName = (g) => (A.grapes[g] ? A.grapes[g].name : g.replace(/-/g, " ").replace(/\b\w/g, (m) => m.toUpperCase()));

  // ---- projection (Natural Earth I, same constants as the generated map)
  function proj(lon, lat) {
    const lam = lon * Math.PI / 180, phi = lat * Math.PI / 180, p2 = phi * phi, p4 = p2 * p2;
    const x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)));
    const y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)));
    return [M.ox + x * M.k, M.oy - y * M.k];
  }

  // ---- index the data
  const countryById = {}, countryBySlug = {}, regionsByGrape = {};
  let nRegions = 0, nWines = 0;
  for (const c of A.countries) {
    countryById[c.id] = c; countryBySlug[c.slug] = c;
    for (const r of c.regions) {
      nRegions++;
      r.country = c;
      [r.x, r.y] = proj(r.lon, r.lat);
      r.types = TYPE_ORDER.filter((t) => r.wines.some((w) => w.type === t));
      r.grapeList = [...new Set(r.wines.flatMap((w) => w.grapes))];
      r.wines.forEach((w, i) => { nWines++; w.region = r; w.slug = slugify(w.name); w.i = i; });
      r.grapeList.forEach((g) => (regionsByGrape[g] = regionsByGrape[g] || []).push(r));
    }
    c.types = TYPE_ORDER.filter((t) => c.regions.some((r) => r.types.includes(t)));
  }
  const usedGrapes = Object.keys(A.grapes).filter((g) => regionsByGrape[g]);

  // ---- state from the URL hash
  let S = {};
  function parseHash() {
    const raw = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
    const [path, query] = raw.split("?");
    const parts = path.split("/").filter(Boolean);
    const type = new URLSearchParams(query || "").get("type");
    const s = { type: A.types[type] ? type : null };
    if (parts[0] === "grape" && regionsByGrape[parts[1]]) { s.grape = parts[1]; return s; }
    const c = countryBySlug[parts[0]];
    if (!c) return s;
    s.country = c;
    const r = c.regions.find((x) => x.slug === parts[1]);
    if (!r) return s;
    s.region = r;
    const w = r.wines.find((x) => x.slug === parts[2]);
    if (w) s.wine = w;
    return s;
  }
  function href(o) {
    const type = o.type !== undefined ? o.type : S.type;
    let p = "#/";
    if (o.grape) p += "grape/" + o.grape;
    else if (o.wine) p += `${o.wine.region.country.slug}/${o.wine.region.slug}/${o.wine.slug}`;
    else if (o.region) p += `${o.region.country.slug}/${o.region.slug}`;
    else if (o.country) p += o.country.slug;
    return p + (type ? "?type=" + type : "");
  }
  const go = (o) => { location.hash = href(o); };
  function up() {
    if (S.wine) go({ region: S.region });
    else if (S.region) go({ country: S.country });
    else if (S.country || S.grape) go({});
  }
  const matches = (w) => !S.type || w.type === S.type;
  const regionOn = (r) => !S.type || r.types.includes(S.type);
  const countryOn = (c) => !S.type || c.types.includes(S.type);

  // ---- build the map
  const svg = document.getElementById("map"), wrap = document.getElementById("map-wrap"), tip = document.getElementById("tip");
  const gLand = document.createElementNS(NS, "g"), gPins = document.createElementNS(NS, "g");
  svg.append(gLand, gPins);
  const pathById = {};
  for (const c of M.countries) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", c.d);
    p.setAttribute("class", "c" + (countryById[c.id] ? " wine" : ""));
    p.dataset.id = c.id;
    gLand.appendChild(p);
    pathById[c.id] = p;
  }
  const boxById = Object.fromEntries(M.countries.map((c) => [c.id, c.frame || c.box]));   // landmass + adjacent islands

  // ---- viewBox handling
  let vb = { x: 0, y: 0, w: M.w, h: M.h }, anim = null;
  const aspect = () => { const r = svg.getBoundingClientRect(); return r.width > 0 ? r.height / r.width : 0.52; };
  function fit(box, pad, minPad = 0, minW = 70) {
    let [x0, y0, x1, y1] = box;
    const pw = Math.max((x1 - x0) * pad, minPad), ph = Math.max((y1 - y0) * pad, minPad);
    x0 -= pw; x1 += pw; y0 -= ph; y1 += ph;
    let w = x1 - x0, h = y1 - y0;
    if (w < minW) { x0 -= (minW - w) / 2; w = minW; }
    const a = aspect();
    if (h / w > a) { const nw = h / a; x0 -= (nw - w) / 2; w = nw; } else { const nh = w * a; y0 -= (nh - h) / 2; h = nh; }
    return { x: x0, y: y0, w, h };
  }
  function worldBox() { const a = aspect(), h = M.w * a; return { x: 0, y: (M.h - h) / 2, w: M.w, h }; }
  function setVB(v) {
    vb = v;
    svg.setAttribute("viewBox", `${v.x.toFixed(2)} ${v.y.toFixed(2)} ${v.w.toFixed(2)} ${v.h.toFixed(2)}`);
    sizePins();
  }
  let animDone = null;
  function animateTo(t, ms = 650) {
    cancelAnimationFrame(anim);
    clearTimeout(animDone);
    const f = { ...vb }, t0 = performance.now();
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    hideLabels();
    const finish = () => { cancelAnimationFrame(anim); clearTimeout(animDone); setVB(t); placeLabels(); };
    if (reduce) { finish(); return; }
    const step = (now) => {
      const k = Math.min(1, (now - t0) / ms), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      if (k >= 1) { finish(); return; }
      setVB({ x: f.x + (t.x - f.x) * e, y: f.y + (t.y - f.y) * e, w: f.w + (t.w - f.w) * e, h: f.h + (t.h - f.h) * e });
      anim = requestAnimationFrame(step);
    };
    anim = requestAnimationFrame(step);
    // Backup: if animation frames are paused or throttled (background tab, embedded viewer), land on the target anyway.
    animDone = setTimeout(finish, ms + 120);
  }
  function targetBox() {
    if (S.grape) {
      const rs = regionsByGrape[S.grape];
      const xs = rs.map((r) => r.x), ys = rs.map((r) => r.y);
      return rs.length > 1 ? fit([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)], 0.1, 28) : fit([xs[0] - 40, ys[0] - 25, xs[0] + 40, ys[0] + 25], 0);
    }
    if (S.country) {
      const cb = countryBox(S.country);
      if (!S.region) return cb;
      // Region: zoom in around its pin, keeping some of the neighboring regions in view for context.
      const r = S.region, half = Math.max(9, cb.w * 0.2), a = aspect();
      return fit([r.x - half, r.y - half * a, r.x + half, r.y + half * a], 0, 0, 18);
    }
    return worldBox();
  }
  function countryBox(c) {
    // Fill the map with the country (main landmass + adjacent big islands), stretched to keep every wine-region pin
    // in view (Tasmania, New Zealand’s North Island…). Small margin; only tiny countries are capped.
    const b = boxById[c.id] ? [...boxById[c.id]] : [Infinity, Infinity, -Infinity, -Infinity];
    // Regions far offshore (Madeira) would shrink the mainland to a sliver: leave them out of the framing.
    // They stay in the region list, and clicking one zooms to it.
    const reach = Math.max(b[2] - b[0], b[3] - b[1]) * 0.5;
    const near = c.regions.filter((r) => !isFinite(b[0]) ||
      (r.x > b[0] - reach && r.x < b[2] + reach && r.y > b[1] - reach && r.y < b[3] + reach));
    const xs = near.map((r) => r.x), ys = near.map((r) => r.y);
    const box = [Math.min(b[0], ...xs), Math.min(b[1], ...ys), Math.max(b[2], ...xs), Math.max(b[3], ...ys)];
    return fit(box, 0.05, 0.8, 18);
  }

  // ---- pins
  let pinEls = [];
  function drawPins() {
    gPins.textContent = "";
    pinEls = [];
    let list, mode;
    if (S.grape) { list = regionsByGrape[S.grape]; mode = "pin"; }
    else if (S.country) { list = S.country.regions; mode = "pin"; }
    else { list = A.countries.flatMap((c) => c.regions); mode = "dot"; }
    for (const r of list) {
      const g = document.createElementNS(NS, "g");
      const on = regionOn(r);
      g.setAttribute("class", `pin ${mode}${on ? "" : " off"}${S.region === r ? " sel" : ""}`);
      if (mode === "dot" && !on) continue;
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", r.x); c.setAttribute("cy", r.y);
      g.appendChild(c);
      let hit = null;
      if (mode === "pin") {
        hit = document.createElementNS(NS, "circle");
        hit.setAttribute("class", "hit"); hit.setAttribute("cx", r.x); hit.setAttribute("cy", r.y);
        g.appendChild(hit);
        const lh = document.createElementNS(NS, "rect");   // click area covering the whole label
        lh.setAttribute("class", "hit"); lh.setAttribute("visibility", "hidden");
        g.appendChild(lh);
        const t = document.createElementNS(NS, "text");
        t.textContent = S.grape ? `${r.name}` : r.name;
        g.appendChild(t);
        g.addEventListener("click", (e) => { e.stopPropagation(); if (!moved) go({ region: r }); });
        g.addEventListener("pointerenter", () => showTip(`<b>${esc(r.name)}</b><small>${esc(r.country.name)} · ${r.wines.length} wine${r.wines.length > 1 ? "s" : ""} · ${esc(r.climate)}</small>`));
        g.addEventListener("pointerleave", hideTip);
      }
      gPins.appendChild(g);
      pinEls.push({ g, r, c, hit, lh: g.querySelector("rect"), t: g.querySelector("text") });
    }
    // selected pin on top
    const sel = pinEls.find((p) => p.r === S.region);
    if (sel) gPins.appendChild(sel.g);
    sizePins();
  }
  function unitsPerPx() { const w = svg.getBoundingClientRect().width || 1; return vb.w / w; }
  function sizePins() {
    const u = unitsPerPx();
    for (const p of pinEls) {
      const dot = p.g.classList.contains("dot");
      const r = dot ? 2.2 : p.g.classList.contains("sel") ? 8 : 6;
      p.c.setAttribute("r", r * u);
      p.c.setAttribute("stroke-width", (dot ? 0.8 : 2) * u);
      if (p.hit) p.hit.setAttribute("r", 15 * u);
      if (p.t) { p.t.setAttribute("font-size", 12.5 * u); p.t.setAttribute("stroke-width", 3.5 * u); }
    }
  }
  function hideLabels() {
    for (const p of pinEls) if (p.t) { p.t.setAttribute("visibility", "hidden"); p.lh.setAttribute("visibility", "hidden"); }
  }
  // Greedy label placement in screen pixels: try right, left, above, below; skip a label that fits nowhere.
  function placeLabels() {
    const u = unitsPerPx(), placed = [];
    const pins = pinEls.filter((p) => p.t);
    pins.forEach((p) => placed.push({ x0: (p.r.x - vb.x) / u - 8, y0: (p.r.y - vb.y) / u - 8, x1: (p.r.x - vb.x) / u + 8, y1: (p.r.y - vb.y) / u + 8 }));
    const order = [...pins].sort((a, b) => (b.r === S.region) - (a.r === S.region) || (regionOn(b.r) - regionOn(a.r)));
    const W = svg.getBoundingClientRect().width, H = svg.getBoundingClientRect().height;
    for (const p of order) {
      const px = (p.r.x - vb.x) / u, py = (p.r.y - vb.y) / u;
      const tw = p.t.textContent.length * 7.1 + 4, th = 15;
      const opts = [[px + 11, py - th / 2, "start"], [px - 11 - tw, py - th / 2, "end"], [px - tw / 2, py - 12 - th, "middle"], [px - tw / 2, py + 12, "middle"]];
      let ok = null;
      for (const [x, y, anchor] of opts) {
        const b = { x0: x, y0: y, x1: x + tw, y1: y + th };
        if (b.x0 < 2 || b.y0 < 2 || b.x1 > W - 46 || b.y1 > H - 2) continue;
        if (placed.some((q) => b.x0 < q.x1 && b.x1 > q.x0 && b.y0 < q.y1 && b.y1 > q.y0)) continue;
        ok = { b, anchor, x, y };
        break;
      }
      if (!ok) { p.t.setAttribute("visibility", "hidden"); p.lh.setAttribute("visibility", "hidden"); continue; }
      placed.push(ok.b);
      const ax = ok.anchor === "start" ? ok.x : ok.anchor === "end" ? ok.x + ok.b.x1 - ok.b.x0 : ok.x + (ok.b.x1 - ok.b.x0) / 2;
      p.t.setAttribute("x", vb.x + ax * u);
      p.t.setAttribute("y", vb.y + (ok.y + th - 3.5) * u);
      p.t.setAttribute("text-anchor", ok.anchor);
      p.t.setAttribute("visibility", "visible");
      p.lh.setAttribute("x", vb.x + (ok.b.x0 - 3) * u); p.lh.setAttribute("y", vb.y + (ok.b.y0 - 2) * u);
      p.lh.setAttribute("width", (ok.b.x1 - ok.b.x0 + 6) * u); p.lh.setAttribute("height", (ok.b.y1 - ok.b.y0 + 4) * u);
      p.lh.setAttribute("visibility", "visible");
    }
  }

  // ---- tooltip
  let lastPt = { x: 0, y: 0 };
  wrap.addEventListener("pointermove", (e) => {
    const r = wrap.getBoundingClientRect();
    lastPt = { x: e.clientX - r.left, y: e.clientY - r.top };
    if (!tip.hidden) positionTip();
  });
  function positionTip() {
    const w = wrap.clientWidth;
    tip.style.left = Math.max(90, Math.min(w - 90, lastPt.x)) + "px";
    tip.style.top = Math.max(50, lastPt.y) + "px";
  }
  function showTip(html) { if (dragging) return; tip.innerHTML = html; tip.hidden = false; positionTip(); }
  function hideTip() { tip.hidden = true; }
  gLand.addEventListener("pointerover", (e) => {
    const id = e.target.dataset && e.target.dataset.id;
    if (!id) return;
    const c = countryById[id], name = (M.countries.find((x) => x.id === id) || {}).n;
    if (c) {
      const n = c.regions.filter(regionOn).length;
      showTip(`<b>${esc(c.name)}</b><small>${S.type && !countryOn(c) ? `No ${esc(A.types[S.type].label.toLowerCase())} wines in the atlas` : `${n} region${n > 1 ? "s" : ""} · click to explore`}</small>`);
    } else showTip(`<b>${esc(name || "")}</b><small>Not in the atlas yet</small>`);
  });
  gLand.addEventListener("pointerout", hideTip);
  svg.addEventListener("pointerleave", hideTip);

  // ---- pan / zoom by hand
  let dragging = false, moved = false, start = null;
  svg.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    dragging = true; moved = false;
    start = { x: e.clientX, y: e.clientY, vb: { ...vb }, id: e.pointerId };
    // No pointer capture yet: capturing on press would retarget the click to the <svg>,
    // so a click on a country or pin would look like a click on the ocean.
  });
  svg.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - start.x, dy = e.clientY - start.y;
    if (!moved && Math.hypot(dx, dy) < 5) return;
    if (!moved) {
      moved = true; svg.classList.add("dragging"); hideTip(); hideLabels(); cancelAnimationFrame(anim); clearTimeout(animDone);
      try { svg.setPointerCapture(start.id); } catch (_) { /* pointer already gone */ }
    }
    const u = start.vb.w / svg.getBoundingClientRect().width;
    setVB({ ...start.vb, x: start.vb.x - dx * u, y: start.vb.y - dy * u });
  });
  const endDrag = (e) => {
    if (!dragging) return;
    dragging = false; svg.classList.remove("dragging");
    try { svg.releasePointerCapture(e.pointerId); } catch (_) { /* already released */ }
    if (moved) placeLabels();
    setTimeout(() => { moved = false; }, 0);
  };
  svg.addEventListener("pointerup", endDrag);
  svg.addEventListener("pointercancel", endDrag);
  function zoomAt(f, cx, cy) {
    const r = svg.getBoundingClientRect();
    const px = cx === undefined ? r.width / 2 : cx, py = cy === undefined ? r.height / 2 : cy;
    const u = vb.w / r.width, mx = vb.x + px * u, my = vb.y + py * u;
    const w = Math.max(25, Math.min(M.w * 1.2, vb.w * f)), h = w * (vb.h / vb.w);
    return { x: mx - (mx - vb.x) * (w / vb.w), y: my - (my - vb.y) * (h / vb.h), w, h };
  }
  let wheelTimer = null;
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = svg.getBoundingClientRect();
    cancelAnimationFrame(anim); clearTimeout(animDone); hideLabels();
    setVB(zoomAt(Math.exp(e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top));
    clearTimeout(wheelTimer); wheelTimer = setTimeout(placeLabels, 150);
  }, { passive: false });
  document.getElementById("zin").onclick = () => animateTo(zoomAt(0.6), 300);
  document.getElementById("zout").onclick = () => animateTo(zoomAt(1 / 0.6), 300);
  document.getElementById("zfit").onclick = () => animateTo(targetBox(), 450);

  // ---- clicks on the map
  svg.addEventListener("click", (e) => {
    if (moved) return;
    const id = e.target.dataset && e.target.dataset.id;
    const c = id && countryById[id];
    if (c && countryOn(c)) { if (S.country !== c || S.region || S.grape) go({ country: c }); }
    else if (S.country || S.grape) up();   // ocean or a country outside the atlas: step back out
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && document.activeElement !== qEl) up();
  });
  document.getElementById("back").onclick = up;

  // ---- type filter
  const typesEl = document.getElementById("types");
  function renderTypes() {
    typesEl.innerHTML = `<button class="type-chip" type="button" data-t="" aria-pressed="${!S.type}">All wines</button>` +
      TYPE_ORDER.map((t) => `<button class="type-chip" type="button" data-t="${t}" aria-pressed="${S.type === t}">${tdot(t)}${esc(A.types[t].label)}</button>`).join("");
  }
  typesEl.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const t = b.dataset.t || null;
    location.hash = href({ country: S.country, region: S.region, wine: S.wine && matchesType(S.wine, t) ? S.wine : null, grape: S.grape, type: t === S.type ? null : t });
  });
  const matchesType = (w, t) => !t || w.type === t;

  // ---- breadcrumb
  function renderCrumbs() {
    const parts = [];
    const link = (o, label) => `<a href="${href(o)}">${esc(label)}</a>`;
    const cur = (label) => `<span class="cur" aria-current="page">${esc(label)}</span>`;
    const atTop = !S.country && !S.grape;
    parts.push(atTop ? cur("World") : link({}, "World"));
    if (S.grape) parts.push(cur("Grape: " + grapeName(S.grape)));
    if (S.country) parts.push(S.region ? link({ country: S.country }, S.country.name) : cur(S.country.name));
    if (S.region) parts.push(S.wine ? link({ region: S.region }, S.region.name) : cur(S.region.name));
    if (S.wine) parts.push(cur(S.wine.name));
    document.getElementById("crumbs").innerHTML = parts.join('<span class="sep" aria-hidden="true">&rsaquo;</span>');
    document.getElementById("back").hidden = atTop;
  }

  // ---- panel views
  const panel = document.getElementById("panel");
  const grapeChips = (gs) => `<div class="chips">${gs.map((g) => `<a class="chip-link" href="${href({ grape: g })}">${esc(grapeName(g))}</a>`).join("")}</div>`;
  const typeDots = (ts) => `<span class="dots">${ts.map(tdot).join("")}</span>`;
  const filterNote = () => S.type ? `<p class="kicker" style="margin-top:12px">Showing ${esc(A.types[S.type].label.toLowerCase())} wines only · <a href="${href({ country: S.country, region: S.region, grape: S.grape, type: null })}">show all</a></p>` : "";

  function worldPanel() {
    const cs = A.countries.filter(countryOn).sort((a, b) => a.name.localeCompare(b.name));
    let typeBlock = "";
    if (S.type) {
      const rs = A.countries.flatMap((c) => c.regions).filter(regionOn);
      typeBlock = `<h3>Where ${esc(A.types[S.type].label.toLowerCase())} wine comes from</h3>
        <p style="margin:0 0 10px">${esc(A.types[S.type].desc)}</p>
        <ul class="list">${rs.map((r) => {
          const ws = r.wines.filter(matches);
          return `<li><a class="item" href="${href({ region: r })}"><span class="t">${esc(r.name)}<small>${esc(r.country.name)}</small></span><span class="s">${ws.map((w) => esc(w.name)).join(" · ")}</span></a></li>`;
        }).join("")}</ul>`;
    }
    return `<p class="kicker">Start here</p><h2>Explore the world of wine</h2>
      <p>Wine is shaped by place: climate, soil and local tradition decide which grapes grow and how they are made. Pick a highlighted country on the map (or below), then a region and a wine.</p>
      <div class="stats"><div><b>${A.countries.length}</b><span>countries</span></div><div><b>${nRegions}</b><span>regions</span></div><div><b>${nWines}</b><span>wines</span></div></div>
      <p style="margin:10px 0 0"><button type="button" class="gl-link" data-term="body" style="margin:0;font-size:14px">New to tasting? Read the glossary of body, acidity, tannin and sweetness &darr;</button></p>
      ${typeBlock}
      ${S.type ? "" : `<h3>The seven kinds of wine</h3><div class="types-101">${TYPE_ORDER.map((t) => `<button type="button" data-type="${t}">${tdot(t)}<b>${esc(A.types[t].label)}</b><span>${esc(A.types[t].desc)}</span></button>`).join("")}</div>`}
      <h3>Countries</h3>
      <ul class="list">${cs.map((c) => `<li><a class="item" href="${href({ country: c })}"><span class="t">${esc(c.name)}<small>${c.regions.filter(regionOn).length} region${c.regions.filter(regionOn).length > 1 ? "s" : ""}</small></span><span class="s">${typeDots(c.types)} ${esc(c.regions.map((r) => r.name).slice(0, 4).join(", "))}${c.regions.length > 4 ? "…" : ""}</span></a></li>`).join("")}</ul>
      <h3>Browse by grape</h3>
      <p class="kicker" style="text-transform:none;letter-spacing:0">Red</p>${grapeChips(usedGrapes.filter((g) => A.grapes[g].color === "red").sort((a, b) => grapeName(a).localeCompare(grapeName(b))))}
      <p class="kicker" style="text-transform:none;letter-spacing:0;margin-top:10px">White</p>${grapeChips(usedGrapes.filter((g) => A.grapes[g].color === "white").sort((a, b) => grapeName(a).localeCompare(grapeName(b))))}`;
  }

  function countryPanel(c) {
    return `<p class="kicker">Country</p><h2>${esc(c.name)}</h2><p>${esc(c.blurb)}</p>${filterNote()}
      <h3>Regions</h3>
      <ul class="list">${c.regions.map((r) => {
        const on = regionOn(r);
        return `<li><a class="item${on ? "" : " off"}" href="${href({ region: r })}"><span class="t">${esc(r.name)}<small>${esc(r.climate)}</small></span>
          <span class="s">${typeDots(r.types)} ${esc(r.grapeList.slice(0, 4).map(grapeName).join(", "))}</span></a></li>`;
      }).join("")}</ul>`;
  }

  function regionPanel(r) {
    const ws = r.wines;
    return `<p class="kicker">${esc(r.country.name)} · Region</p><h2>${esc(r.name)}</h2>
      <div class="badges"><span class="badge">${esc(r.climate)} climate</span>${r.types.map((t) => `<span class="badge">${tlabel(t)}</span>`).join("")}</div>
      <p>${esc(r.blurb)}</p>${filterNote()}
      <h3>Wines to know</h3>
      <ul class="list">${ws.map((w) => `<li><a class="item${matches(w) ? "" : " off"}" href="${href({ wine: w })}"><span class="t">${esc(w.name)}<small>${tlabel(w.type)}</small></span><span class="s">${esc(w.notes.slice(0, 4).join(", "))}</span></a></li>`).join("")}</ul>
      <h3>Key grapes</h3>${grapeChips(r.grapeList)}`;
  }

  function serveTemp(w) {
    const [body, , tannin, sweet] = w.style;
    let c;
    if (w.type === "sparkling") c = [6, 8];
    else if (w.type === "rose") c = [8, 10];
    else if (w.type === "sweet") c = [6, 10];
    else if (w.type === "orange") c = [12, 14];
    else if (w.type === "fortified") c = sweet <= 1 ? [7, 10] : tannin >= 4 ? [16, 18] : [12, 14];
    else if (w.type === "white") c = body <= 2 ? [7, 10] : body === 3 ? [10, 12] : [11, 13];
    else c = body <= 2 ? [12, 14] : body === 3 ? [14, 16] : [16, 18];
    const f = (x) => Math.round(x * 9 / 5 + 32);
    return `${c[0]}–${c[1]}°C (${f(c[0])}–${f(c[1])}°F)`;
  }
  const LEVEL = ["", "Low", "Medium-low", "Medium", "Medium-high", "High"];
  const SWEET = ["", "Dry", "Off-dry", "Medium-sweet", "Sweet", "Very sweet"];
  const TERM_TIP = {
    Body: "How heavy and full the wine feels in your mouth",
    Acidity: "How tart, crisp and mouth-watering it is",
    Tannin: "The drying, grippy feeling on your gums (mostly reds)",
    Sweetness: "How much sugar is left in the wine",
  };
  const term = (label) => `<button type="button" class="gl-term" data-term="${label.toLowerCase()}" title="${TERM_TIP[label]}. Click for more.">${label}</button>`;
  const glLink = `<button type="button" class="gl-link" data-term="body">What do these mean?</button>`;
  function meter(label, v, words) {
    return `<span>${term(label)}</span><span class="meter" role="img" aria-label="${label}: ${words[v]}">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= v ? "on" : ""}"></i>`).join("")}</span><span class="lv">${words[v]}</span>`;
  }
  function winePanel(w) {
    const r = w.region, prev = r.wines[w.i - 1], next = r.wines[w.i + 1];
    const hasTannin = ["red", "orange", "fortified"].includes(w.type) && w.style[2] > 1;
    return `<p class="kicker">${esc(r.name)}, ${esc(r.country.name)}</p><h2>${esc(w.name)}</h2>
      <div class="badges"><span class="badge">${tlabel(w.type)}</span><span class="badge">${esc(w.label)}</span></div>
      <p>${esc(w.tasting)}</p>
      <h3>Tasting notes</h3><div class="chips">${w.notes.map((n) => `<span class="aroma">${esc(n)}</span>`).join("")}</div>
      <h3>Style ${glLink}</h3>
      <div class="meters">${meter("Body", w.style[0], LEVEL)}${meter("Acidity", w.style[1], LEVEL)}${hasTannin ? meter("Tannin", w.style[2], LEVEL) : ""}${meter("Sweetness", w.style[3], SWEET)}</div>
      <h3>Grapes</h3>${grapeChips(w.grapes)}
      <h3>Serving</h3>
      <dl class="facts"><dt>Food</dt><dd>${esc(w.pairing)}</dd><dt>Serve at</dt><dd>${serveTemp(w)}</dd>${w.age ? `<dt>Aging</dt><dd>${esc(w.age)}</dd>` : ""}${w.note ? `<dt>Tip</dt><dd>${esc(w.note)}</dd>` : ""}</dl>
      <div class="pager"><span>${prev ? `<a href="${href({ wine: prev })}">&larr; ${esc(prev.name)}</a>` : ""}</span><span>${next ? `<a href="${href({ wine: next })}">${esc(next.name)} &rarr;</a>` : ""}</span></div>
      <p class="src">Style scores are typical for the wine on a 1-5 scale; producers and vintages vary.</p>`;
  }

  function grapePanel(g) {
    const info = A.grapes[g] || {};
    const rs = regionsByGrape[g];
    return `<p class="kicker">Grape · ${info.color === "red" ? "red" : "white"} variety</p><h2>${esc(grapeName(g))}</h2>
      ${info.origin ? `<div class="badges"><span class="badge">Origin: ${esc(info.origin)}</span></div>` : ""}
      ${info.desc ? `<p>${esc(info.desc)}</p>` : ""}
      ${info.notes ? `<h3>Typical aromas</h3><div class="chips">${info.notes.split(/\s*,\s*/).map((n) => `<span class="aroma">${esc(n)}</span>`).join("")}</div>` : ""}
      ${filterNote()}
      <h3>Where it grows (${rs.length} region${rs.length > 1 ? "s" : ""} in the atlas)</h3>
      <ul class="list">${rs.map((r) => {
        const ws = r.wines.filter((w) => w.grapes.includes(g));
        return `<li><a class="item${ws.some(matches) ? "" : " off"}" href="${href({ wine: ws[0] })}"><span class="t">${esc(r.name)}<small>${esc(r.country.name)}</small></span><span class="s">${ws.map((w) => esc(w.name)).join(" · ")}</span></a></li>`;
      }).join("")}</ul>`;
  }

  panel.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-type]");
    if (b) location.hash = href({ type: b.dataset.type });
  });

  // ---- search
  const qEl = document.getElementById("q"), resEl = document.getElementById("results");
  const index = [];
  A.countries.forEach((c) => {
    index.push({ label: c.name, kind: "Country", o: { country: c } });
    c.regions.forEach((r) => {
      index.push({ label: r.name, kind: c.name, o: { region: r } });
      r.wines.forEach((w) => index.push({ label: w.name, kind: `${A.types[w.type].label} · ${r.name}`, o: { wine: w } }));
    });
  });
  usedGrapes.forEach((g) => index.push({ label: grapeName(g), kind: "Grape", o: { grape: g } }));
  index.forEach((x) => (x.key = fold(x.label)));
  let hits = [], hi = 0;
  function runSearch() {
    const q = fold(qEl.value.trim());
    if (!q) { resEl.hidden = true; return; }
    hits = index.filter((x) => x.key.includes(q)).sort((a, b) => a.key.indexOf(q) - b.key.indexOf(q) || a.label.length - b.label.length).slice(0, 8);
    hi = 0;
    resEl.innerHTML = hits.length ? hits.map((x, i) => `<li><a href="${href({ ...x.o, type: null })}" class="${i === hi ? "on" : ""}">${esc(x.label)}<small>${esc(x.kind)}</small></a></li>`).join("")
      : `<li><a aria-disabled="true">No matches<small></small></a></li>`;
    resEl.hidden = false;
  }
  qEl.addEventListener("input", runSearch);
  qEl.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      hi = (hi + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % Math.max(1, hits.length);
      [...resEl.querySelectorAll("a")].forEach((a, i) => a.classList.toggle("on", i === hi));
    } else if (e.key === "Enter" && hits[hi]) { location.hash = href({ ...hits[hi].o, type: null }); closeSearch(); }
    else if (e.key === "Escape") closeSearch();
  });
  resEl.addEventListener("click", (e) => { if (e.target.closest("a[href]")) closeSearch(); });
  document.addEventListener("click", (e) => { if (!e.target.closest(".search")) resEl.hidden = true; });
  function closeSearch() { resEl.hidden = true; qEl.value = ""; qEl.blur(); }

  // ---- tasting guide under the map (region and wine views)
  const guideEl = document.getElementById("guide");
  function renderGuide() {
    const r = S.region;
    if (!r) { guideEl.hidden = true; guideEl.innerHTML = ""; return; }
    const ws = r.wines, n = ws.length;
    const counts = TYPE_ORDER.map((t) => [t, ws.filter((w) => w.type === t).length]).filter(([, k]) => k);
    const mix = counts.map(([t, k]) => `<span style="width:${(k / n) * 100}%;background:var(--t-${t})" title="${esc(A.types[t].label)}: ${k}"></span>`).join("");
    const legend = counts.map(([t, k]) => `<span class="tlabel">${tdot(t)}<b>${k}</b> ${esc(A.types[t].label.toLowerCase())}</span>`).join("");
    const aromas = [...new Set(ws.flatMap((w) => w.notes.slice(0, 2)))].slice(0, 9);
    const mini = (label, v, words) => `<span>${term(label)}</span><span class="meter" role="img" aria-label="${label}: ${words[v]}">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= v ? "on" : ""}"></i>`).join("")}</span>`;
    guideEl.innerHTML = `
      <div class="card-head"><div><p class="kicker">Tasting guide · ${esc(r.country.name)}</p><h2 id="guide-h">${esc(r.name)}</h2></div>
        <span class="muted" style="font-size:13px">${n} wine${n > 1 ? "s" : ""} · ${esc(r.climate)} climate</span></div>
      <div class="mix" aria-hidden="true">${mix}</div>
      <div class="mix-legend">${legend}</div>
      <p class="guide-sum"><strong>What to expect:</strong> ${esc(aromas.join(", "))}.</p>
      <p class="kicker" style="text-transform:none;letter-spacing:0;margin:6px 0 0">Style bars run from 1 (low) to 5 (high).${glLink}</p>
      <div class="wine-grid">${ws.map((w) => {
        const tannin = ["red", "orange", "fortified"].includes(w.type) && w.style[2] > 1;
        return `<article class="wcard${S.wine === w ? " sel" : ""}${matches(w) ? "" : " off"}">
          <span class="tlabel">${tdot(w.type)}${esc(A.types[w.type].label)}</span>
          <h4>${esc(w.name)}</h4>
          <span class="lbl">${esc(w.label)}</span>
          <p>${esc(w.tasting)}</p>
          <div class="chips">${w.notes.map((x) => `<span class="aroma">${esc(x)}</span>`).join("")}</div>
          <div class="mini">${mini("Body", w.style[0], LEVEL)}${mini("Acidity", w.style[1], LEVEL)}${tannin ? mini("Tannin", w.style[2], LEVEL) : ""}${mini("Sweetness", w.style[3], SWEET)}</div>
          <a class="more" href="${href({ wine: w })}">Full profile &rarr;</a>
        </article>`;
      }).join("")}</div>`;
    guideEl.hidden = false;
  }

  // ---- glossary: term buttons jump to the definition; example links resolve to atlas wines
  function showTerm(name) {
    const el = document.getElementById("gl-" + name);
    if (!el) return;
    el.scrollIntoView({ block: "start" });   // instant: smooth scrolling can stall where animation frames are throttled
    el.classList.add("flash");
    setTimeout(() => el.classList.remove("flash"), 1600);
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".gl-term, .gl-link");
    if (b) { e.preventDefault(); showTerm(b.dataset.term); return; }
    const ex = e.target.closest("a.gl-ex[href]");
    if (ex) setTimeout(() => document.querySelector(".toolbar").scrollIntoView({ block: "start" }), 60);
  });
  document.querySelectorAll("a.gl-ex").forEach((a) => {
    const [cs, rs, ws] = a.dataset.wine.split("/");
    const c = countryBySlug[cs], r = c && c.regions.find((x) => x.slug === rs), w = r && r.wines.find((x) => x.slug === ws);
    if (w) a.setAttribute("href", "#/" + a.dataset.wine);
    else { a.removeAttribute("href"); console.warn("Glossary example not found:", a.dataset.wine); }
  });

  // ---- render everything for the current state
  let first = true;
  function render() {
    const prev = S;
    S = parseHash();
    renderTypes();
    renderCrumbs();
    for (const c of A.countries) {
      const p = pathById[c.id];
      if (!p) continue;
      p.classList.toggle("sel", S.country === c);
      p.classList.toggle("off", !countryOn(c));
    }
    svg.classList.toggle("focus", !!S.country);
    document.getElementById("hint").hidden = !!(S.country || S.grape);
    drawPins();
    renderGuide();
    panel.innerHTML = S.grape ? grapePanel(S.grape) : S.wine ? winePanel(S.wine) : S.region ? regionPanel(S.region) : S.country ? countryPanel(S.country) : worldPanel();
    const viewChanged = first || prev.country !== S.country || prev.region !== S.region || prev.grape !== S.grape;
    if (first) { setVB(targetBox()); placeLabels(); first = false; }
    else if (viewChanged) animateTo(targetBox());
    else placeLabels();
    document.title = (S.wine ? S.wine.name : S.region ? S.region.name : S.country ? S.country.name : S.grape ? grapeName(S.grape) : "World Wine Atlas") + (S.country || S.grape ? " | World Wine Atlas" : " | Hayden Kuhn");
  }
  window.addEventListener("hashchange", render);
  let rz = null;
  window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { setVB(targetBox()); placeLabels(); }, 120); });
  render();
})();
