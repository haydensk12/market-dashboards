/* World Coffee Atlas: map, drill-down (world > country > region > coffee), variety and brew views, roast filter, search.
   Data: window.WORLD_MAP (world-map.js) and window.COFFEE_ATLAS (coffee-varieties.js + the origin files).
   Location lives in the URL hash, e.g. #/ethiopia/yirgacheffe/yirgacheffe-washed?roast=light, #/variety/geisha
   or #/brew/espresso, so the back button, shared links and the breadcrumb all work the same way.
   The map engine is shared in design with the Wine Atlas (wine-atlas.js). */
(function () {
  "use strict";
  const C = window.COFFEE_ATLAS, M = window.WORLD_MAP, esc = MD.esc;
  MD.initThemeToggle();
  document.getElementById("yr").textContent = new Date().getFullYear();

  const NS = "http://www.w3.org/2000/svg";
  const ROASTS = ["light", "medium", "dark"];
  const BREWS = Object.keys(C.brews);
  const slugify = (s) => s.replace(/đ/gi, "d").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const fold = (s) => s.replace(/đ/gi, "d").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const rdot = (t) => `<span class="tdot" style="background:var(--r-${t})" aria-hidden="true"></span>`;
  const rlabel = (t) => `<span class="tlabel">${rdot(t)}${esc(C.roasts[t].label)}</span>`;
  const varName = (v) => (C.varieties[v] ? C.varieties[v].name : v.replace(/-/g, " ").replace(/\b\w/g, (m) => m.toUpperCase()));
  const procName = (p) => (C.processes[p] ? C.processes[p].label : p);

  // ---- projection (Natural Earth I, same constants as the generated map)
  function proj(lon, lat) {
    const lam = lon * Math.PI / 180, phi = lat * Math.PI / 180, p2 = phi * phi, p4 = p2 * p2;
    const x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)));
    const y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)));
    return [M.ox + x * M.k, M.oy - y * M.k];
  }

  // ---- index the data
  const countryById = {}, countryBySlug = {}, regionsByVariety = {}, regionsByBrew = {};
  let nRegions = 0, nCoffees = 0;
  for (const c of C.countries) {
    countryById[c.id] = c; countryBySlug[c.slug] = c;
    for (const r of c.regions) {
      nRegions++;
      r.country = c;
      [r.x, r.y] = proj(r.lon, r.lat);
      r.coffees.forEach((k, i) => { nCoffees++; k.region = r; k.slug = slugify(k.name); k.i = i; });
    }
  }
  const findCoffee = (path) => {
    const [cs, rs, ks] = path.split("/");
    const c = countryBySlug[cs], r = c && c.regions.find((x) => x.slug === rs);
    return r && r.coffees.find((x) => x.slug === ks);
  };
  // Brew picks: resolve to coffees, and make sure each picked coffee lists that brew.
  for (const b of BREWS) {
    const br = C.brews[b];
    br.slug = b;
    br.pickList = br.picks.map(([path, why]) => {
      const k = findCoffee(path);
      if (!k) { console.warn("Brew pick not found:", b, path); return null; }
      if (!k.brews.includes(b)) k.brews.push(b);
      return { k, why };
    }).filter(Boolean);
  }
  for (const c of C.countries) {
    for (const r of c.regions) {
      r.roasts = ROASTS.filter((t) => r.coffees.some((k) => k.best.includes(t)));
      const tally = ROASTS.map((t) => r.coffees.filter((k) => k.best[0] === t).length);
      r.main = ROASTS[tally.indexOf(Math.max(...tally))];
      r.varList = [...new Set(r.coffees.flatMap((k) => k.varieties))];
      r.brewList = BREWS.filter((b) => r.coffees.some((k) => k.brews.includes(b)));
      r.varList.forEach((v) => (regionsByVariety[v] = regionsByVariety[v] || []).push(r));
      r.brewList.forEach((b) => (regionsByBrew[b] = regionsByBrew[b] || []).push(r));
    }
    c.roasts = ROASTS.filter((t) => c.regions.some((r) => r.roasts.includes(t)));
  }
  const usedVarieties = Object.keys(C.varieties).filter((v) => regionsByVariety[v]);
  const allRegions = C.countries.flatMap((c) => c.regions);

  // ---- state from the URL hash
  let S = {};
  function parseHash() {
    const raw = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
    const [path, query] = raw.split("?");
    const parts = path.split("/").filter(Boolean);
    const roast = new URLSearchParams(query || "").get("roast");
    const s = { roast: C.roasts[roast] ? roast : null };
    if (parts[0] === "variety" && regionsByVariety[parts[1]]) { s.variety = parts[1]; return s; }
    if (parts[0] === "brew" && C.brews[parts[1]]) { s.brew = parts[1]; return s; }
    const c = countryBySlug[parts[0]];
    if (!c) return s;
    s.country = c;
    const r = c.regions.find((x) => x.slug === parts[1]);
    if (!r) return s;
    s.region = r;
    const k = r.coffees.find((x) => x.slug === parts[2]);
    if (k) s.coffee = k;
    return s;
  }
  function href(o) {
    const roast = o.roast !== undefined ? o.roast : S.roast;
    let p = "#/";
    if (o.variety) p += "variety/" + o.variety;
    else if (o.brew) p += "brew/" + o.brew;
    else if (o.coffee) p += `${o.coffee.region.country.slug}/${o.coffee.region.slug}/${o.coffee.slug}`;
    else if (o.region) p += `${o.region.country.slug}/${o.region.slug}`;
    else if (o.country) p += o.country.slug;
    return p + (roast ? "?roast=" + roast : "");
  }
  const go = (o) => { location.hash = href(o); };
  function up() {
    if (S.coffee) go({ region: S.region });
    else if (S.region) go({ country: S.country });
    else if (S.country || S.variety || S.brew) go({});
  }
  const matches = (k) => !S.roast || k.best.includes(S.roast);
  const regionOn = (r) => !S.roast || r.roasts.includes(S.roast);
  const countryOn = (c) => !S.roast || c.roasts.includes(S.roast);
  const listRegions = () => S.variety ? regionsByVariety[S.variety] : S.brew ? regionsByBrew[S.brew] : null;

  // ---- build the map
  const svg = document.getElementById("map"), wrap = document.getElementById("map-wrap"), tip = document.getElementById("tip");
  const gLand = document.createElementNS(NS, "g"), gPins = document.createElementNS(NS, "g");
  svg.append(gLand, gPins);
  const pathById = {};
  for (const c of M.countries) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", c.d);
    p.setAttribute("class", "c" + (countryById[c.id] ? " origin" : ""));
    p.dataset.id = c.id;
    gLand.appendChild(p);
    pathById[c.id] = p;
  }
  const boxById = Object.fromEntries(M.countries.map((c) => [c.id, c.frame || c.box]));   // landmass + adjacent islands
  document.getElementById("legend").innerHTML = `<b class="lg-k" style="font-weight:400">Pin color: best roast</b> ${ROASTS.map((t) => `<span>${rdot(t)}${esc(C.roasts[t].short)}</span>`).join("")}`;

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
  // The coffee belt sits between the tropics, so the world view crops the far north and south.
  function worldBox() { return fit([M.w * 0.02, proj(0, 36)[1], M.w * 0.98, proj(0, -34)[1]], 0, 0, 0); }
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
    const rs = listRegions();
    if (rs) {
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
    // Fill the map with the country (main landmass + adjacent big islands), stretched to keep its region pins in view.
    const b = boxById[c.id] ? [...boxById[c.id]] : [Infinity, Infinity, -Infinity, -Infinity];
    // Regions far offshore would shrink the mainland to a sliver: leave them out of the framing...
    const reach = Math.max(b[2] - b[0], b[3] - b[1]) * 0.5;
    const near = c.regions.filter((r) => !isFinite(b[0]) ||
      (r.x > b[0] - reach && r.x < b[2] + reach && r.y > b[1] - reach && r.y < b[3] + reach));
    // ...unless every region is offshore (the US grows coffee only in Hawaii): then frame the regions alone.
    if (!near.length) {
      const xs = c.regions.map((r) => r.x), ys = c.regions.map((r) => r.y);
      return fit([Math.min(...xs) - 5, Math.min(...ys) - 3, Math.max(...xs) + 5, Math.max(...ys) + 3], 0, 0, 18);
    }
    const xs = near.map((r) => r.x), ys = near.map((r) => r.y);
    const m = Math.max(b[2] - b[0], b[3] - b[1]) * 0.08;   // keep pins (and their labels) off the map's edges
    const box = [Math.min(b[0], ...xs.map((x) => x - m)), Math.min(b[1], ...ys), Math.max(b[2], ...xs.map((x) => x + m)), Math.max(b[3], ...ys.map((y) => y + m / 2))];
    box[1] -= (box[3] - box[1]) * 0.12 + 1;   // headroom so the roast legend strip does not cover northern pins
    return fit(box, 0.06, 0.8, 18);
  }

  // ---- pins (colored by the roast the region's beans are best at)
  let pinEls = [];
  function drawPins() {
    gPins.textContent = "";
    pinEls = [];
    let list, mode;
    if (listRegions()) { list = listRegions(); mode = "pin"; }
    else if (S.country) { list = S.country.regions; mode = "pin"; }
    else { list = allRegions; mode = "dot"; }
    for (const r of list) {
      const g = document.createElementNS(NS, "g");
      const on = regionOn(r);
      g.setAttribute("class", `pin ${mode}${on ? "" : " off"}${S.region === r ? " sel" : ""}`);
      if (mode === "dot" && !on) continue;
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", r.x); c.setAttribute("cy", r.y);
      c.style.fill = on ? `var(--r-${S.roast || r.main})` : "var(--axis)";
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
        t.textContent = r.name;
        g.appendChild(t);
        g.addEventListener("click", (e) => { e.stopPropagation(); if (!moved) go({ region: r }); });
        g.addEventListener("pointerenter", () => showTip(`<b>${esc(r.name)}</b><small>${esc(r.country.name)} · ${r.coffees.length} coffee${r.coffees.length > 1 ? "s" : ""} · ${esc(r.altitude)}</small>`));
        g.addEventListener("pointerleave", hideTip);
      }
      gPins.appendChild(g);
      pinEls.push({ g, r, c, hit, lh: g.querySelector("rect"), t: g.querySelector("text") });
    }
    const sel = pinEls.find((p) => p.r === S.region);
    if (sel) gPins.appendChild(sel.g);
    sizePins();
  }
  function unitsPerPx() { const w = svg.getBoundingClientRect().width || 1; return vb.w / w; }
  function sizePins() {
    const u = unitsPerPx();
    for (const p of pinEls) {
      const dot = p.g.classList.contains("dot"), sel = p.g.classList.contains("sel");
      const r = dot ? 3 : sel ? 8 : 6.5;
      p.c.setAttribute("r", r * u);
      p.c.setAttribute("stroke-width", (dot ? 1 : sel ? 3 : 2) * u);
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
        if (b.x0 < 2 || b.y0 < 34 || b.x1 > W - 46 || b.y1 > H - 2) continue;   // 34: clear of the legend strip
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
      showTip(`<b>${esc(c.name)}</b><small>${S.roast && !countryOn(c) ? `No beans in the atlas best at a ${esc(C.roasts[S.roast].short.toLowerCase())} roast` : `${n} region${n > 1 ? "s" : ""} · click to explore`}</small>`);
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
    // No pointer capture yet: capturing on press would retarget the click to the <svg>.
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
    const w = Math.max(12, Math.min(M.w * 1.2, vb.w * f)), h = w * (vb.h / vb.w);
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
    if (c && countryOn(c)) { if (S.country !== c || S.region || S.variety || S.brew) go({ country: c }); }
    else if (S.country || S.variety || S.brew) up();   // ocean or a country outside the atlas: step back out
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && document.activeElement !== qEl) up();
  });
  document.getElementById("back").onclick = up;

  // ---- roast filter
  const typesEl = document.getElementById("types");
  function renderTypes() {
    typesEl.innerHTML = `<button class="type-chip" type="button" data-t="" aria-pressed="${!S.roast}">All roasts</button>` +
      ROASTS.map((t) => `<button class="type-chip" type="button" data-t="${t}" aria-pressed="${S.roast === t}">${rdot(t)}${esc(C.roasts[t].label)}</button>`).join("");
  }
  typesEl.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const t = b.dataset.t || null;
    location.hash = href({ country: S.country, region: S.region, coffee: S.coffee && (!t || S.coffee.best.includes(t)) ? S.coffee : null,
      variety: S.variety, brew: S.brew, roast: t === S.roast ? null : t });
  });

  // ---- breadcrumb
  function renderCrumbs() {
    const parts = [];
    const link = (o, label) => `<a href="${href(o)}">${esc(label)}</a>`;
    const cur = (label) => `<span class="cur" aria-current="page">${esc(label)}</span>`;
    const atTop = !S.country && !S.variety && !S.brew;
    parts.push(atTop ? cur("World") : link({}, "World"));
    if (S.variety) parts.push(cur("Variety: " + varName(S.variety)));
    if (S.brew) parts.push(cur("Brew: " + C.brews[S.brew].name));
    if (S.country) parts.push(S.region ? link({ country: S.country }, S.country.name) : cur(S.country.name));
    if (S.region) parts.push(S.coffee ? link({ region: S.region }, S.region.name) : cur(S.region.name));
    if (S.coffee) parts.push(cur(S.coffee.name));
    document.getElementById("crumbs").innerHTML = parts.join('<span class="sep" aria-hidden="true">&rsaquo;</span>');
    document.getElementById("back").hidden = atTop;
  }

  // ---- shared bits for the panels
  const panel = document.getElementById("panel");
  const varChips = (vs) => `<div class="chips">${vs.map((v) => `<a class="chip-link" href="${href({ variety: v })}">${esc(varName(v))}</a>`).join("")}</div>`;
  const brewChips = (bs) => `<div class="chips brew-chips">${bs.map((b) => `<a class="chip-link" href="${href({ brew: b })}">${esc(C.brews[b].name)}</a>`).join("")}</div>`;
  const roastDots = (ts) => `<span class="dots">${ts.map(rdot).join("")}</span>`;
  const filterNote = () => S.roast ? `<p class="kicker" style="margin-top:12px">Showing beans best at a ${esc(C.roasts[S.roast].short.toLowerCase())} roast · <a href="${href({ country: S.country, region: S.region, variety: S.variety, brew: S.brew, roast: null })}">show all</a></p>` : "";
  const LEVEL = ["", "Low", "Medium-low", "Medium", "Medium-high", "High"];
  const TERM_TIP = {
    Body: "How heavy and thick it feels in your mouth",
    Acidity: "How bright, lively and juicy it tastes",
    Sweetness: "How naturally sweet it tastes",
  };
  const term = (label) => `<button type="button" class="gl-term" data-term="${label.toLowerCase()}" title="${TERM_TIP[label]}. Click for more.">${label}</button>`;
  const glLink = `<button type="button" class="gl-link" data-term="body">What do these mean?</button>`;
  const bar = (v) => [1, 2, 3, 4, 5].map((i) => `<i class="${i <= v ? "on" : ""}"></i>`).join("");
  const meter = (label, v) => `<span>${term(label)}</span><span class="meter" role="img" aria-label="${label}: ${LEVEL[v]}">${bar(v)}</span><span class="lv">${LEVEL[v]}</span>`;
  const mini = (label, v) => `<span>${term(label)}</span><span class="meter" role="img" aria-label="${label}: ${LEVEL[v]}">${bar(v)}</span>`;
  const bestText = (k) => k.best.map((t) => C.roasts[t].short).join(" or ").toLowerCase();

  function worldPanel() {
    const cs = C.countries.filter(countryOn).sort((a, b) => a.name.localeCompare(b.name));
    let roastBlock = "";
    if (S.roast) {
      const R = C.roasts[S.roast];
      roastBlock = `<h3>Beans that shine at a ${esc(R.short.toLowerCase())} roast</h3>
        <p style="margin:0 0 10px">${esc(R.desc)} ${esc(R.tip)}</p>
        <ul class="list">${allRegions.filter(regionOn).map((r) => {
          const ks = r.coffees.filter(matches);
          return `<li><a class="item" href="${href({ region: r })}"><span class="t">${esc(r.name)}<small>${esc(r.country.name)}</small></span><span class="s">${ks.map((k) => esc(k.name)).join(" · ")}</span></a></li>`;
        }).join("")}</ul>`;
    }
    return `<p class="kicker">Start here</p><h2>Explore the world of coffee</h2>
      <p>Coffee is the seed of a cherry that grows in the tropics, mostly between 1,000 and 2,300 m. Altitude, climate, variety and how the fruit is processed shape the flavor before the roaster ever touches it. Pick a highlighted country on the map (or below), then a region and a coffee.</p>
      <div class="stats"><div><b>${C.countries.length}</b><span>countries</span></div><div><b>${nRegions}</b><span>regions</span></div><div><b>${nCoffees}</b><span>coffees</span></div></div>
      <p style="margin:10px 0 0"><button type="button" class="gl-link" data-term="body" style="margin:0;font-size:14px">New to tasting? Read the glossary of body, acidity and sweetness &darr;</button></p>
      ${roastBlock}
      ${S.roast ? "" : `<h3>Three roast levels</h3><div class="types-101">${ROASTS.map((t) => `<button type="button" data-roast="${t}">${rdot(t)}<b>${esc(C.roasts[t].label)}</b><span>${esc(C.roasts[t].desc)}</span></button>`).join("")}</div>
        <p style="margin:8px 0 0;font-size:14px"><a href="#roast-guide" data-jump="roast-guide">Read the full roast guide &darr;</a></p>`}
      <h3>Find beans for your brewer</h3>
      ${brewChips(BREWS)}
      <p style="margin:8px 0 0;font-size:14px"><a href="#brew-guide" data-jump="brew-guide">Compare every brew method &darr;</a></p>
      <h3>Origins</h3>
      <ul class="list">${cs.map((c) => { const n = c.regions.filter(regionOn).length; return `<li><a class="item" href="${href({ country: c })}"><span class="t">${esc(c.name)}<small>${n} region${n > 1 ? "s" : ""}</small></span><span class="s">${roastDots(c.roasts)} ${esc(c.regions.map((r) => r.name).slice(0, 4).join(", "))}</span></a></li>`; }).join("")}</ul>
      <h3>Browse by variety</h3>
      <p class="kicker" style="text-transform:none;letter-spacing:0">Arabica</p>${varChips(usedVarieties.filter((v) => C.varieties[v].species !== "Robusta").sort((a, b) => varName(a).localeCompare(varName(b))))}
      <p class="kicker" style="text-transform:none;letter-spacing:0;margin-top:10px">Robusta</p>${varChips(usedVarieties.filter((v) => C.varieties[v].species === "Robusta"))}
      <h3>How beans are processed</h3>
      <ul class="list">${Object.keys(C.processes).map((p) => `<li class="item" style="cursor:default"><span class="t">${esc(C.processes[p].label)}</span><span class="s">${esc(C.processes[p].desc)}</span></li>`).join("")}</ul>`;
  }

  function countryPanel(c) {
    return `<p class="kicker">Origin</p><h2>${esc(c.name)}</h2><p>${esc(c.blurb)}</p>${filterNote()}
      <h3>Growing regions</h3>
      <ul class="list">${c.regions.map((r) => {
        const on = regionOn(r);
        return `<li><a class="item${on ? "" : " off"}" href="${href({ region: r })}"><span class="t">${esc(r.name)}<small>${esc(r.altitude)}</small></span>
          <span class="s">${roastDots(r.roasts)} ${esc([...new Set(r.coffees.flatMap((k) => k.notes.slice(0, 2)))].slice(0, 4).join(", "))}</span></a></li>`;
      }).join("")}</ul>`;
  }

  function regionPanel(r) {
    return `<p class="kicker">${esc(r.country.name)} · Region</p><h2>${esc(r.name)}</h2>
      <div class="badges"><span class="badge">Altitude ${esc(r.altitude)}</span><span class="badge">Harvest ${esc(r.harvest)}</span></div>
      <div class="badges">${r.roasts.map((t) => `<span class="badge">${rlabel(t)}</span>`).join("")}</div>
      <p>${esc(r.blurb)}</p>${filterNote()}
      <h3>Coffees to know</h3>
      <ul class="list">${r.coffees.map((k) => `<li><a class="item${matches(k) ? "" : " off"}" href="${href({ coffee: k })}"><span class="t">${esc(k.name)}<small>${roastDots(k.best)} best ${esc(bestText(k))}</small></span><span class="s">${esc(procName(k.process))} · ${esc(k.notes.slice(0, 4).join(", "))}</span></a></li>`).join("")}</ul>
      <h3>Brew it with</h3>${brewChips(r.brewList)}
      <h3>Varieties</h3>${varChips(r.varList)}`;
  }

  const roastRows = (k) => `<div class="roast-rows">${ROASTS.map((t) => `<div class="roast-row${k.best.includes(t) ? " best" : ""}">${rlabel(t)}<span>${esc(k.roast[t])}${k.best.includes(t) ? "<em>Best roast for this bean</em>" : ""}</span></div>`).join("")}</div>`;
  function coffeePanel(k) {
    const r = k.region, prev = r.coffees[k.i - 1], next = r.coffees[k.i + 1];
    return `<p class="kicker">${esc(r.name)}, ${esc(r.country.name)}</p><h2>${esc(k.name)}</h2>
      <div class="badges">${k.best.map((t) => `<span class="badge">${rlabel(t)}</span>`).join("")}<span class="badge">${esc(procName(k.process))}</span><span class="badge">${esc(r.altitude)}</span></div>
      <p>${esc(k.tasting)}</p>
      <h3>Flavor notes</h3><div class="chips">${k.notes.map((n) => `<span class="aroma">${esc(n)}</span>`).join("")}</div>
      <h3>Profile at its best roast ${glLink}</h3>
      <div class="meters">${meter("Body", k.style[0])}${meter("Acidity", k.style[1])}${meter("Sweetness", k.style[2])}</div>
      <h3>How roast changes it</h3>${roastRows(k)}
      <h3>Best ways to brew it</h3>${brewChips(k.brews)}
      <h3>Varieties</h3>${varChips(k.varieties)}
      <h3>Processing</h3><p style="margin:0">${esc(C.processes[k.process] ? C.processes[k.process].desc : "")}</p>
      <dl class="facts" style="margin-top:14px"><dt>Harvest</dt><dd>${esc(r.harvest)}</dd>${k.note ? `<dt>Tip</dt><dd>${esc(k.note)}</dd>` : ""}</dl>
      <div class="pager"><span>${prev ? `<a href="${href({ coffee: prev })}">&larr; ${esc(prev.name)}</a>` : ""}</span><span>${next ? `<a href="${href({ coffee: next })}">${esc(next.name)} &rarr;</a>` : ""}</span></div>
      <p class="src">Scores are typical for the coffee on a 1-5 scale; farms, harvests and roasters vary.</p>`;
  }

  function varietyPanel(v) {
    const info = C.varieties[v] || {};
    const rs = regionsByVariety[v];
    return `<p class="kicker">Variety · ${esc(info.species || "Coffee")}</p><h2>${esc(varName(v))}</h2>
      ${info.origin ? `<div class="badges"><span class="badge">Origin: ${esc(info.origin)}</span></div>` : ""}
      ${info.desc ? `<p>${esc(info.desc)}</p>` : ""}
      ${info.notes ? `<h3>Typical flavors</h3><div class="chips">${info.notes.split(/\s*,\s*/).map((n) => `<span class="aroma">${esc(n)}</span>`).join("")}</div>` : ""}
      ${filterNote()}
      <h3>Where it grows (${rs.length} region${rs.length > 1 ? "s" : ""} in the atlas)</h3>
      <ul class="list">${rs.map((r) => {
        const ks = r.coffees.filter((k) => k.varieties.includes(v));
        return `<li><a class="item${ks.some(matches) ? "" : " off"}" href="${href({ coffee: ks[0] })}"><span class="t">${esc(r.name)}<small>${esc(r.country.name)}</small></span><span class="s">${ks.map((k) => esc(k.name)).join(" · ")}</span></a></li>`;
      }).join("")}</ul>`;
  }

  const specs = (b) => `<dl class="specs"><dt>Grind</dt><dd>${esc(b.grind)}</dd><dt>Ratio</dt><dd>${esc(b.ratio)}</dd><dt>Water</dt><dd>${esc(b.temp)}</dd><dt>Time</dt><dd>${esc(b.time)}</dd></dl>`;
  function brewPanel(key) {
    const b = C.brews[key], rs = regionsByBrew[key];
    const picked = new Set(b.pickList.map((p) => p.k));
    const others = rs.flatMap((r) => r.coffees.filter((k) => k.brews.includes(key) && !picked.has(k)));
    return `<p class="kicker">Brew method</p><h2>${esc(b.name)}</h2>
      <div class="badges">${b.roast.map((t) => `<span class="badge">${rlabel(t)}</span>`).join("")}</div>
      <p>${esc(b.what)}</p>
      ${specs(b)}
      <h3>Why these beans</h3><p style="margin:0">${esc(b.why)}</p>
      ${filterNote()}
      <h3>Best origins</h3>
      <ul class="list">${b.pickList.map(({ k, why }) => `<li><a class="item${matches(k) ? "" : " off"}" href="${href({ coffee: k })}"><span class="t">${esc(k.name)}<small>${esc(k.region.country.name)}</small></span><span class="s">${esc(why)}</span></a></li>`).join("")}</ul>
      ${others.length ? `<h3>Also good</h3><ul class="list">${others.map((k) => `<li><a class="item${matches(k) ? "" : " off"}" href="${href({ coffee: k })}"><span class="t">${esc(k.name)}<small>${esc(k.region.country.name)}</small></span><span class="s">${roastDots(k.best)} ${esc(k.notes.slice(0, 3).join(", "))}</span></a></li>`).join("")}</ul>` : ""}
      <p style="margin:14px 0 0;font-size:14px"><a href="#brew-${key}" data-jump="brew-${key}">See all brew methods side by side &darr;</a></p>`;
  }

  panel.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-roast]");
    if (b) location.hash = href({ roast: b.dataset.roast });
  });
  // In-page jumps (roast guide, brew guide) without touching the hash, which holds the map location.
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-jump], .nav a[href^='#'], .page-head a[href^='#']");
    if (!a) return;
    const id = a.dataset.jump || a.getAttribute("href").slice(1);
    const el = document.getElementById(id);
    if (!el) return;
    e.preventDefault();
    el.scrollIntoView({ block: "start" });
    if (el.classList.contains("brew-card")) flash(el);
  });
  const flash = (el) => { el.classList.add("flash"); setTimeout(() => el.classList.remove("flash"), 1600); };
  const toMap = () => setTimeout(() => document.querySelector(".toolbar").scrollIntoView({ block: "start" }), 60);

  // ---- search
  const qEl = document.getElementById("q"), resEl = document.getElementById("results");
  const index = [];
  C.countries.forEach((c) => {
    index.push({ label: c.name, kind: "Origin", o: { country: c } });
    c.regions.forEach((r) => {
      index.push({ label: r.name, kind: c.name, o: { region: r } });
      r.coffees.forEach((k) => index.push({ label: k.name, kind: `${C.roasts[k.best[0]].short} · ${r.name}`, o: { coffee: k } }));
    });
  });
  usedVarieties.forEach((v) => index.push({ label: varName(v), kind: "Variety", o: { variety: v } }));
  BREWS.forEach((b) => index.push({ label: C.brews[b].name, kind: "Brew method", o: { brew: b } }));
  index.forEach((x) => (x.key = fold(x.label)));
  let hits = [], hi = 0;
  function runSearch() {
    const q = fold(qEl.value.trim());
    if (!q) { resEl.hidden = true; return; }
    hits = index.filter((x) => x.key.includes(q)).sort((a, b) => a.key.indexOf(q) - b.key.indexOf(q) || a.label.length - b.label.length).slice(0, 8);
    hi = 0;
    resEl.innerHTML = hits.length ? hits.map((x, i) => `<li><a href="${href({ ...x.o, roast: null })}" class="${i === hi ? "on" : ""}">${esc(x.label)}<small>${esc(x.kind)}</small></a></li>`).join("")
      : `<li><a aria-disabled="true">No matches<small></small></a></li>`;
    resEl.hidden = false;
  }
  qEl.addEventListener("input", runSearch);
  qEl.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      hi = (hi + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % Math.max(1, hits.length);
      [...resEl.querySelectorAll("a")].forEach((a, i) => a.classList.toggle("on", i === hi));
    } else if (e.key === "Enter" && hits[hi]) { location.hash = href({ ...hits[hi].o, roast: null }); closeSearch(); }
    else if (e.key === "Escape") closeSearch();
  });
  resEl.addEventListener("click", (e) => { if (e.target.closest("a[href]")) closeSearch(); });
  document.addEventListener("click", (e) => { if (!e.target.closest(".search")) resEl.hidden = true; });
  function closeSearch() { resEl.hidden = true; qEl.value = ""; qEl.blur(); }

  // ---- cupping guide under the map (region and coffee views)
  const guideEl = document.getElementById("guide");
  function renderGuide() {
    const r = S.region;
    if (!r) { guideEl.hidden = true; guideEl.innerHTML = ""; return; }
    const ks = r.coffees, n = ks.length;
    const counts = ROASTS.map((t) => [t, ks.filter((k) => k.best.includes(t)).length]).filter(([, x]) => x);
    const total = counts.reduce((s, [, x]) => s + x, 0);
    const mix = counts.map(([t, x]) => `<span style="width:${(x / total) * 100}%;background:var(--r-${t})" title="${esc(C.roasts[t].label)}: ${x}"></span>`).join("");
    const legend = counts.map(([t, x]) => `<span class="tlabel">${rdot(t)}<b>${x}</b> best at ${esc(C.roasts[t].short.toLowerCase())}</span>`).join("");
    const notes = [...new Set(ks.flatMap((k) => k.notes.slice(0, 3)))].slice(0, 9);
    guideEl.innerHTML = `
      <div class="card-head"><div><p class="kicker">Cupping guide · ${esc(r.country.name)}</p><h2 id="guide-h">${esc(r.name)}</h2></div>
        <span class="muted" style="font-size:13px">${n} coffee${n > 1 ? "s" : ""} · ${esc(r.altitude)} · harvest ${esc(r.harvest)}</span></div>
      <div class="mix" aria-hidden="true">${mix}</div>
      <div class="mix-legend">${legend}</div>
      <p class="guide-sum"><strong>What to expect:</strong> ${esc(notes.join(", "))}.</p>
      <p class="kicker" style="text-transform:none;letter-spacing:0;margin:6px 0 0">Bars run from 1 (low) to 5 (high), at each bean's best roast.${glLink}</p>
      <div class="coffee-grid wine-grid">${ks.map((k) => `<article class="wcard ccard${S.coffee === k ? " sel" : ""}${matches(k) ? "" : " off"}">
          <div class="roasts">${k.best.map(rlabel).join("")}</div>
          <h4>${esc(k.name)}</h4>
          <span class="proc">${esc(procName(k.process))} · ${esc(k.varieties.map(varName).join(", "))}</span>
          <p>${esc(k.tasting)}</p>
          <div class="chips">${k.notes.map((x) => `<span class="aroma">${esc(x)}</span>`).join("")}</div>
          <div class="mini">${mini("Body", k.style[0])}${mini("Acidity", k.style[1])}${mini("Sweetness", k.style[2])}</div>
          <span class="proc">Brew: ${k.brews.map((b) => `<a href="${href({ brew: b })}">${esc(C.brews[b].name)}</a>`).join(", ")}</span>
          <a class="more" href="${href({ coffee: k })}">Full profile &amp; roast notes &rarr;</a>
        </article>`).join("")}</div>`;
    guideEl.hidden = false;
  }

  // ---- roast guide (built once from the data)
  (function renderRoastGuide() {
    const pick = (t) => {   // up to six coffees best at this roast, one per country
      const seen = new Set(), out = [];
      for (const r of allRegions) for (const k of r.coffees) {
        if (k.best[0] === t && !seen.has(r.country) && out.length < 6) { seen.add(r.country); out.push(k); }
      }
      return out;
    };
    document.getElementById("roast-grid").innerHTML = ROASTS.map((t) => {
      const R = C.roasts[t], ex = pick(t);
      return `<article class="roast-card" id="roast-${t}">
        <div class="swatch" style="background:var(--r-${t})"></div>
        <div class="body">
          <span class="tlabel">${rdot(t)}<b>${esc(R.label)}</b></span>
          <p>${esc(R.desc)}</p>
          <dl><dt>When it stops</dt><dd>${esc(R.temp)}</dd><dt>Looks</dt><dd>${esc(R.looks)}</dd><dt>Tastes</dt><dd>${esc(R.taste)}</dd>
            <dt>Choose it for</dt><dd>${esc(R.tip)}</dd>
            <dt>Best brews</dt><dd>${R.brews.map((b) => `<a href="${href({ brew: b, roast: null })}" class="to-map">${esc(C.brews[b].name)}</a>`).join(", ")}</dd>
            <dt>Beans to try</dt><dd>${ex.map((k) => `<a href="${href({ coffee: k, roast: null })}" class="to-map">${esc(k.name)}</a>`).join(", ")}</dd></dl>
          <div class="btn-row"><a class="map-btn to-map" href="${href({ roast: t })}">Show ${esc(R.short.toLowerCase())}-roast origins on the map</a></div>
        </div></article>`;
    }).join("");
    const rows = [["Acidity", [5, 3, 1]], ["Body", [2, 3, 5]], ["Sweetness", [3, 5, 2]], ["Bitterness", [1, 3, 5]], ["Origin flavor", [5, 3, 1]]];
    document.getElementById("trade").innerHTML = `<span></span>${ROASTS.map((t) => `<span class="h">${rlabel(t)}</span>`).join("")}` +
      rows.map(([label, vs]) => `<b>${label}</b>${vs.map((v) => `<span class="meter" role="img" aria-label="${label}: ${LEVEL[v]}">${bar(v)}</span>`).join("")}`).join("");
  })();

  // ---- brew guide (built once from the data)
  (function renderBrewGuide() {
    document.getElementById("brew-grid").innerHTML = BREWS.map((key) => {
      const b = C.brews[key];
      return `<article class="brew-card" id="brew-${key}">
        <h3>${esc(b.name)}</h3>
        <p class="what">${esc(b.what)}</p>
        <div class="roasts"><span class="muted">Best roast:</span> ${b.roast.map(rlabel).join("")}</div>
        ${specs(b)}
        <p class="why"><strong>Why:</strong> ${esc(b.why)}</p>
        <div><p class="kicker" style="margin-bottom:6px">Where to find the best beans</p>
        <ol>${b.pickList.map(({ k, why }) => `<li><a href="${href({ coffee: k, roast: null })}" class="to-map">${esc(k.name)}</a> <span class="muted">(${esc(k.region.country.name)})</span><small>${esc(why)}</small></li>`).join("")}</ol></div>
        <a class="map-btn to-map" href="${href({ brew: key, roast: null })}">Show ${esc(b.name.toLowerCase())} origins on the map</a>
      </article>`;
    }).join("");
  })();
  document.addEventListener("click", (e) => { if (e.target.closest("a.to-map, a.gl-ex[href]")) toMap(); });

  // ---- glossary: term buttons jump to the definition; example links resolve to atlas coffees
  document.getElementById("gl-proc-list").innerHTML = Object.keys(C.processes).map((p) => `<strong>${esc(C.processes[p].label)}:</strong> ${esc(C.processes[p].desc)}`).join("<br>");
  function showTerm(name) {
    const el = document.getElementById("gl-" + name);
    if (!el) return;
    el.scrollIntoView({ block: "start" });   // instant: smooth scrolling can stall where animation frames are throttled
    flash(el);
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".gl-term, .gl-link");
    if (b) { e.preventDefault(); showTerm(b.dataset.term); }
  });
  document.querySelectorAll("a.gl-ex").forEach((a) => {
    if (findCoffee(a.dataset.coffee)) a.setAttribute("href", "#/" + a.dataset.coffee);
    else { a.removeAttribute("href"); console.warn("Glossary example not found:", a.dataset.coffee); }
  });

  // ---- render everything for the current state
  let first = true;
  function render() {
    const prev = S;
    S = parseHash();
    renderTypes();
    renderCrumbs();
    for (const c of C.countries) {
      const p = pathById[c.id];
      if (!p) continue;
      p.classList.toggle("sel", S.country === c);
      p.classList.toggle("off", !countryOn(c));
    }
    svg.classList.toggle("focus", !!S.country);
    document.getElementById("hint").hidden = !!(S.country || S.variety || S.brew);
    drawPins();
    renderGuide();
    document.querySelectorAll(".brew-card").forEach((el) => el.classList.toggle("sel", el.id === "brew-" + S.brew));
    panel.innerHTML = S.variety ? varietyPanel(S.variety) : S.brew ? brewPanel(S.brew) : S.coffee ? coffeePanel(S.coffee) : S.region ? regionPanel(S.region) : S.country ? countryPanel(S.country) : worldPanel();
    const viewChanged = first || prev.country !== S.country || prev.region !== S.region || prev.variety !== S.variety || prev.brew !== S.brew;
    if (first) { setVB(targetBox()); placeLabels(); first = false; }
    else if (viewChanged) animateTo(targetBox());
    else placeLabels();
    const name = S.coffee ? S.coffee.name : S.region ? S.region.name : S.country ? S.country.name : S.variety ? varName(S.variety) : S.brew ? C.brews[S.brew].name : null;
    document.title = name ? `${name} | World Coffee Atlas` : "World Coffee Atlas | Hayden Kuhn";
  }
  window.addEventListener("hashchange", render);
  let rz = null;
  window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { setVB(targetBox()); placeLabels(); }, 120); });
  render();
})();
