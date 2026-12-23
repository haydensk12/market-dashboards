/* Finance Technicals Flashcards: pick industries, flip cards, self-grade. Progress lives in localStorage only. */
(function () {
  "use strict";
  MD.initThemeToggle();
  document.getElementById("yr").textContent = new Date().getFullYear();

  const INDUSTRIES = ["Fixed-Income", "Investment Banking", "Private Banking", "General Financial Analyst", "Credit", "Mortgages", "Equities"];
  const CARDS = (window.TECH_CARDS || []).filter(c => c && c.id && c.q && c.a);
  const BY_ID = new Map(CARDS.map(c => [c.id, c]));
  const KEY = "tech-flash-v1";
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

  // ------------------------------------------------------------ storage
  function load() {
    try {
      const s = JSON.parse(localStorage.getItem(KEY)) || {};
      return { rounds: s.rounds || 0, done: s.done || 0, correct: s.correct || 0, bestStreak: s.bestStreak || 0,
        bestPct: s.bestPct || 0, seen: s.seen || {}, missed: (s.missed || []).filter(id => BY_ID.has(id)),
        sel: Array.isArray(s.sel) ? s.sel : null, len: s.len == null ? 20 : s.len };
    } catch (e) { return { rounds: 0, done: 0, correct: 0, bestStreak: 0, bestPct: 0, seen: {}, missed: [], sel: null, len: 20 }; }
  }
  let rec = load();
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(rec)); } catch (e) { /* private mode */ } };

  // ------------------------------------------------------------ setup
  const counts = {};
  INDUSTRIES.forEach(i => { counts[i] = { basic: 0, technical: 0 }; });
  CARDS.forEach(c => { if (counts[c.industry]) counts[c.industry][c.level === "technical" ? "technical" : "basic"]++; });
  const available = INDUSTRIES.filter(i => counts[i].basic + counts[i].technical > 0);
  let selected = new Set((rec.sel || available).filter(i => available.includes(i)));
  if (!selected.size) selected = new Set(available);
  let roundLen = rec.len;

  function renderInds() {
    $("inds").innerHTML = available.map(i => {
      const on = selected.has(i), n = counts[i].basic + counts[i].technical;
      return `<button type="button" class="ind" data-i="${esc(i)}" aria-pressed="${on}"><span class="lbl"><span class="box">${on ? "&#10003;" : ""}</span>${esc(i)}</span><span class="n">${n} cards</span></button>`;
    }).join("");
    const pool = poolFor(selected);
    const nb = pool.filter(c => c.level !== "technical").length, nt = pool.length - nb;
    const per = roundLen ? Math.min(roundLen, 2 * Math.min(nb, nt)) : pool.length;
    $("mix-note").textContent = selected.size
      ? `${selected.size} ${selected.size === 1 ? "industry" : "industries"}, ${pool.length} cards available. ` +
        (roundLen ? `This round: ${per} cards, half concept and half in-depth, spread evenly across your industries. Cards you have seen least come first.`
                  : `This round: all ${pool.length} cards (${nb} concept, ${nt} in-depth), shuffled.`)
      : "Pick at least one industry.";
    $("start").disabled = !selected.size;
    $("review").hidden = !rec.missed.length;
    $("review").textContent = `Review missed cards (${rec.missed.length})`;
    document.querySelectorAll("#len button").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.n === roundLen)));
  }
  $("inds").addEventListener("click", e => {
    const b = e.target.closest(".ind"); if (!b) return;
    const i = b.dataset.i; selected.has(i) ? selected.delete(i) : selected.add(i);
    rec.sel = [...selected]; save(); renderInds();
  });
  $("all").onclick = () => { selected = new Set(available); rec.sel = [...selected]; save(); renderInds(); };
  $("none").onclick = () => { selected = new Set(); rec.sel = []; save(); renderInds(); };
  $("len").addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    roundLen = +b.dataset.n; rec.len = roundLen; save(); renderInds();
  });

  function renderRecord() {
    const acc = rec.done ? Math.round(100 * rec.correct / rec.done) + "%" : "–";
    const seenN = Object.keys(rec.seen).filter(id => BY_ID.has(id)).length;
    const tiles = [
      [rec.rounds, "Rounds played"], [acc, "Overall accuracy"], [rec.bestStreak, "Best streak"],
      [rec.bestPct ? rec.bestPct + "%" : "–", "Best round (10+ cards)"], [`${seenN} / ${CARDS.length}`, "Cards seen"], [rec.missed.length, "In your missed pile"],
    ];
    $("record").innerHTML = tiles.map(([v, l]) => `<div class="stat"><div class="v">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join("");
  }
  $("reset").onclick = () => {
    if (!confirm("Reset your scores, streaks and missed pile in this browser?")) return;
    rec = { rounds: 0, done: 0, correct: 0, bestStreak: 0, bestPct: 0, seen: {}, missed: [], sel: rec.sel, len: rec.len };
    save(); renderRecord(); renderInds();
  };

  // ------------------------------------------------------------ deck building
  const poolFor = set => CARDS.filter(c => set.has(c.industry));
  function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
  // least-seen first, random within ties
  const freshFirst = list => shuffle(list.slice()).sort((x, y) => (rec.seen[x.id] || 0) - (rec.seen[y.id] || 0));

  function pickLevel(level, want, inds) {
    const pools = inds.map(i => freshFirst(CARDS.filter(c => c.industry === i && (c.level === "technical") === (level === "technical"))));
    const out = [];
    while (out.length < want && pools.some(p => p.length)) {
      for (const p of pools) { if (out.length >= want) break; if (p.length) out.push(p.shift()); }
    }
    return out;
  }
  function buildDeck() {
    const inds = available.filter(i => selected.has(i));
    if (!roundLen) return shuffle(poolFor(selected));
    const pool = poolFor(selected);
    const nb = pool.filter(c => c.level !== "technical").length, nt = pool.length - nb;
    const half = Math.min(Math.floor(roundLen / 2), nb, nt);
    // odd leftovers (only when one level runs short) are not filled, to keep the 50/50 split exact.
    // In-depth cards go first to the industries that got the fewest concept cards, so totals stay even.
    const basic = pickLevel("basic", half, shuffle(inds.slice()));
    const got = i => basic.filter(c => c.industry === i).length;
    const order = shuffle(inds.slice()).sort((a, b) => got(a) - got(b));
    return shuffle(basic.concat(pickLevel("technical", half, order)));
  }

  // ------------------------------------------------------------ play
  let deck = [], pos = 0, score = 0, streak = 0, roundBest = 0, results = [], reviewMode = false, flipped = false;
  const show = which => ["setup", "play", "done"].forEach(s => { $(s).hidden = s !== which; });

  function start(cards, review) {
    if (!cards.length) return;
    deck = cards; pos = 0; score = 0; streak = 0; roundBest = 0; results = []; reviewMode = !!review;
    show("play"); renderCard(); window.scrollTo({ top: $("play").offsetTop - 12, behavior: "smooth" });
  }
  $("start").onclick = () => start(buildDeck(), false);
  $("review").onclick = () => start(shuffle(rec.missed.map(id => BY_ID.get(id)).filter(Boolean)), true);

  function fmtAnswer(text) {
    const blocks = String(text).replace(/\r/g, "").split(/\n\s*\n/);
    return blocks.map(b => {
      const lines = b.split("\n").map(l => l.trim()).filter(Boolean);
      const bullets = lines.filter(l => /^[-•]\s+/.test(l));
      if (bullets.length && bullets.length === lines.length) return `<ul>${lines.map(l => `<li>${esc(l.replace(/^[-•]\s+/, ""))}</li>`).join("")}</ul>`;
      if (bullets.length) {
        const lead = lines.filter(l => !/^[-•]\s+/.test(l));
        return `<p>${esc(lead.join(" "))}</p><ul>${bullets.map(l => `<li>${esc(l.replace(/^[-•]\s+/, ""))}</li>`).join("")}</ul>`;
      }
      return `<p>${esc(lines.join(" "))}</p>`;
    }).join("");
  }
  function safeUrl(u) { return /^https?:\/\//i.test(u || "") ? u : ""; }

  function renderCard() {
    const c = deck[pos]; flipped = false;
    $("h-pos").textContent = pos + 1; $("h-tot").textContent = deck.length;
    $("h-score").textContent = `${score} / ${pos}`; $("h-streak").textContent = streak;
    $("bar").style.width = (100 * pos / deck.length) + "%";
    const lvl = c.level === "technical" ? "technical" : "basic";
    $("c-tags").innerHTML = [
      `<span class="tag lvl-${lvl}">${lvl === "technical" ? "In-depth" : "Concept"}</span>`,
      c.math ? `<span class="tag">Math</span>` : "",
      `<span class="tag">${esc(c.industry)}</span>`,
      c.topic ? `<span class="tag">${esc(c.topic)}</span>` : "",
      reviewMode ? `<span class="tag">Review</span>` : "",
    ].join("");
    $("c-q").textContent = c.q;
    const firms = (c.firms || []).filter(Boolean);
    $("c-firms").textContent = firms.length ? `Reported at: ${firms.join(", ")}` : "";
    $("c-firms").hidden = !firms.length;
    $("c-ans").hidden = true; $("act-q").hidden = false; $("act-a").hidden = true;
    $("reveal").focus({ preventScroll: true });
  }
  function reveal() {
    if (flipped) return;
    const c = deck[pos]; flipped = true;
    const url = safeUrl(c.source && c.source.url);
    const src = c.source && c.source.name ? (url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(c.source.name)}</a>` : esc(c.source.name)) : "";
    $("c-ans").innerHTML = fmtAnswer(c.a) +
      (c.steps ? `<p class="steps-h">Worked solution</p><div class="steps">${esc(c.steps)}</div>` : "") +
      `<div class="meta">${c.note ? esc(c.note) + " " : ""}${src ? "Source: " + src : ""}</div>`;
    $("c-ans").hidden = false; $("act-q").hidden = true; $("act-a").hidden = false;
    $("got").focus({ preventScroll: true });
  }
  function grade(ok) {
    if (!flipped) return;
    const c = deck[pos];
    results.push({ c, ok });
    rec.seen[c.id] = (rec.seen[c.id] || 0) + 1;
    rec.done++;
    const inPile = rec.missed.indexOf(c.id);
    if (ok) { score++; streak++; rec.correct++; if (inPile >= 0) rec.missed.splice(inPile, 1); }
    else { streak = 0; if (inPile < 0) rec.missed.push(c.id); }
    roundBest = Math.max(roundBest, streak);
    let newBest = false;
    if (streak > rec.bestStreak) { rec.bestStreak = streak; newBest = true; }
    save();
    pos++;
    if (pos >= deck.length) return finish();
    renderCard();
    if (newBest && streak >= 3) $("h-streak").innerHTML = `${streak} <span class="new-best">new best</span>`;
  }
  $("reveal").onclick = reveal;
  $("got").onclick = () => grade(true);
  $("miss").onclick = () => grade(false);
  $("quit").onclick = () => { if (results.length) finish(); else { show("setup"); renderInds(); renderRecord(); } };

  document.addEventListener("keydown", e => {
    if ($("play").hidden || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.closest && e.target.closest("input, textarea, select")) return;
    const k = e.key.toLowerCase();
    if (!flipped && (k === " " || k === "enter")) { e.preventDefault(); reveal(); }
    else if (flipped && (k === "g" || k === "arrowright" || k === "1")) { e.preventDefault(); grade(true); }
    else if (flipped && (k === "m" || k === "arrowleft" || k === "2")) { e.preventDefault(); grade(false); }
  });

  // ------------------------------------------------------------ results
  function finish() {
    const n = results.length, ok = results.filter(r => r.ok).length, pct = n ? Math.round(100 * ok / n) : 0;
    rec.rounds++;
    let bestNote = "";
    if (!reviewMode && n >= 10 && pct > rec.bestPct) { rec.bestPct = pct; bestNote = " New personal best!"; }
    save();
    $("d-title").innerHTML = `${reviewMode ? "Review" : "Round"} complete: ${ok} of ${n} (${pct}%)${bestNote ? `<span class="new-best">${bestNote}</span>` : ""}`;
    const part = lvl => { const r = results.filter(x => (x.c.level === "technical") === (lvl === "technical")); return r.length ? `${r.filter(x => x.ok).length} / ${r.length}` : "–"; };
    $("d-stats").innerHTML = [[`${pct}%`, "Score"], [part("basic"), "Concept questions"], [part("technical"), "In-depth questions"], [roundBest, "Longest streak this round"]]
      .map(([v, l]) => `<div class="stat"><div class="v">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join("");
    const inds = INDUSTRIES.filter(i => results.some(r => r.c.industry === i));
    $("d-table").innerHTML = `<thead><tr><th>Industry</th><th class="num">Concept</th><th class="num">In-depth</th><th class="num">Total</th></tr></thead><tbody>` +
      inds.map(i => {
        const r = results.filter(x => x.c.industry === i);
        const f = lvl => { const s = r.filter(x => (x.c.level === "technical") === (lvl === "technical")); return s.length ? `${s.filter(x => x.ok).length}/${s.length}` : "–"; };
        return `<tr><td>${esc(i)}</td><td class="num">${f("basic")}</td><td class="num">${f("technical")}</td><td class="num">${r.filter(x => x.ok).length}/${r.length}</td></tr>`;
      }).join("") + "</tbody>";
    const missed = results.filter(r => !r.ok);
    $("d-missed").innerHTML = missed.length
      ? `<h2 style="margin-top:18px">Missed this round</h2><ol class="missed-list">${missed.map(r => `<li>${esc(r.c.q)} <span class="muted">(${esc(r.c.industry)})</span></li>`).join("")}</ol>`
      : `<p style="margin-top:14px">No misses this round.</p>`;
    $("redo").hidden = !missed.length;
    $("redo").onclick = () => start(shuffle(missed.map(r => r.c)), true);
    $("bar").style.width = "100%";
    show("done");
    window.scrollTo({ top: $("done").offsetTop - 12, behavior: "smooth" });
  }
  $("again").onclick = () => start(buildDeck(), false);
  $("back").onclick = () => { show("setup"); renderInds(); renderRecord(); };

  // ------------------------------------------------------------ sources
  // grouped by source name; each link labeled by its page slug
  const groups = new Map(), urls = new Set();
  CARDS.forEach(c => {
    const u = safeUrl(c.source && c.source.url); if (!u || urls.has(u)) return; urls.add(u);
    const name = (c.source.name || "").split(/[,:(]| - /)[0].trim() || new URL(u).hostname;
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push(u);
  });
  const pageLabel = u => {
    try {
      const p = new URL(u).pathname.replace(/\/+$/, "").split("/").pop() || new URL(u).hostname;
      return decodeURIComponent(p).replace(/\.(html?|pdf|htm)$/i, "").replace(/[-_]+/g, " ").replace(/\b\d{6,}\b/g, "").replace(/\s+(en\s+)?\d+$/, "").trim() || "page";
    } catch (e) { return "page"; }
  };
  const sorted = [...groups].sort((a, b) => a[0].localeCompare(b[0]));
  $("src-n").textContent = urls.size;
  $("src-list").innerHTML = sorted.map(([n, list]) => list.length === 1
    ? `<li><a href="${esc(list[0])}" target="_blank" rel="noopener">${esc(n)}</a></li>`
    : `<li>${esc(n)}: ${list.map(u => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(pageLabel(u))}</a>`).join(" &middot; ")}</li>`).join("");

  renderInds(); renderRecord();
})();
